from collections import defaultdict
from datetime import timedelta

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError

ESTADOS_DIA = [
    ("normal", "Puntual"),
    ("tarde", "Llegada tardía"),
    ("incompleta", "Marca incompleta"),
    ("ausente", "Ausencia"),
    ("descanso", "Trabajó en día de descanso"),
]


class AsistenciaPrenomina(models.Model):
    """Período de pago: convierte marcas en horas, tardanzas, extras y montos."""

    _name = "asistencia.prenomina"
    _description = "Pre-nómina por período"
    _inherit = ["mail.thread"]
    _order = "fecha_inicio desc"

    name = fields.Char("Período", required=True, tracking=True)
    fecha_inicio = fields.Date("Desde", required=True, tracking=True)
    fecha_fin = fields.Date("Hasta", required=True, tracking=True)
    politica_id = fields.Many2one(
        "asistencia.politica", "Política por defecto", required=True,
        default=lambda self: self.env["asistencia.politica"].search([], limit=1))
    tz = fields.Selection(related="politica_id.tz", readonly=True)
    employee_ids = fields.Many2many("hr.employee", string="Empleados",
                                    help="Vacío = todos los empleados con ID de reloj")
    estado = fields.Selection([("borrador", "Borrador"), ("calculado", "Calculado"),
                               ("aprobado", "Aprobado")],
                              default="borrador", tracking=True, readonly=True)
    linea_ids = fields.One2many("asistencia.prenomina.linea", "prenomina_id", "Resumen")
    dia_ids = fields.One2many("asistencia.dia", "prenomina_id", "Detalle diario")
    total_pagar = fields.Float("Total a pagar (L)", compute="_compute_totales", store=True)
    total_horas_extra = fields.Float(compute="_compute_totales", store=True)
    total_tardanzas = fields.Integer(compute="_compute_totales", store=True)
    total_ausencias = fields.Integer(compute="_compute_totales", store=True)
    fecha_calculo = fields.Datetime(readonly=True)
    duracion_calculo = fields.Float("Duración del cálculo (s)", readonly=True,
                                    digits=(6, 2))

    @api.depends("linea_ids.total", "linea_ids.horas_extra",
                 "linea_ids.tardanzas", "linea_ids.ausencias")
    def _compute_totales(self):
        for rec in self:
            rec.total_pagar = sum(rec.linea_ids.mapped("total"))
            rec.total_horas_extra = sum(rec.linea_ids.mapped("horas_extra"))
            rec.total_tardanzas = sum(rec.linea_ids.mapped("tardanzas"))
            rec.total_ausencias = sum(rec.linea_ids.mapped("ausencias"))

    @api.constrains("fecha_inicio", "fecha_fin")
    def _check_fechas(self):
        for rec in self:
            if rec.fecha_fin < rec.fecha_inicio:
                raise UserError(_("La fecha final debe ser posterior a la inicial."))

    # ----------------------------------------------------------------- acciones
    def action_calcular(self):
        import time
        for rec in self:
            if rec.estado == "aprobado":
                raise UserError(_("Un período aprobado no se puede recalcular."))
            t0 = time.time()
            rec._calcular()
            rec.write({"estado": "calculado", "fecha_calculo": fields.Datetime.now(),
                       "duracion_calculo": time.time() - t0})
        return True

    def action_aprobar(self):
        for rec in self:
            if rec.estado != "calculado":
                raise UserError(_("Primero calcule el período."))
            rec.estado = "aprobado"
            rec.message_post(body=_("Pre-nómina aprobada por %s. Total: L %s")
                             % (self.env.user.name, f"{rec.total_pagar:,.2f}"))

    def action_borrador(self):
        self.write({"estado": "borrador"})

    def unlink(self):
        if any(r.estado == "aprobado" for r in self):
            raise UserError(_("No se puede eliminar un período aprobado."))
        return super().unlink()

    # ------------------------------------------------------------------ cálculo
    def _calcular(self):
        self.ensure_one()
        self.dia_ids.unlink()
        self.linea_ids.unlink()
        self.env["asistencia.marca"]._enlazar_empleados()

        empleados = self.employee_ids or self.env["hr.employee"].search(
            [("zk_user_id", "!=", False)])
        marcas = self.env["asistencia.marca"].sudo().search([
            ("employee_id", "in", empleados.ids),
            ("fecha_local", ">=", self.fecha_inicio),
            ("fecha_local", "<=", self.fecha_fin),
        ], order="fecha_hora asc")
        por_dia = defaultdict(list)
        for m in marcas:
            por_dia[(m.employee_id.id, m.fecha_local)].append(m.fecha_hora)

        dias_vals = []
        n_dias = (self.fecha_fin - self.fecha_inicio).days + 1
        for emp in empleados:
            politica = emp.politica_id or self.politica_id
            tz = pytz.timezone(politica.tz or "America/Tegucigalpa")
            for i in range(n_dias):
                fecha = self.fecha_inicio + timedelta(days=i)
                vals = self._evaluar_dia(emp, fecha, por_dia.get((emp.id, fecha), []),
                                         politica, tz)
                if vals:
                    dias_vals.append(vals)
        dias = self.env["asistencia.dia"].create(dias_vals)
        dias._crear_asistencia_odoo()

        lineas = []
        for emp in empleados:
            d = dias.filtered(lambda x: x.employee_id == emp)
            politica = emp.politica_id or self.politica_id
            salario = emp.sudo().salario_hora
            normales = sum(d.mapped("horas_normales"))
            extra = sum(d.mapped("horas_extra"))
            lineas.append({
                "prenomina_id": self.id,
                "employee_id": emp.id,
                "dias_laborados": len(d.filtered(lambda x: x.estado in ("normal", "tarde", "descanso"))),
                "ausencias": len(d.filtered(lambda x: x.estado == "ausente")),
                "incompletas": len(d.filtered(lambda x: x.estado == "incompleta")),
                "tardanzas": len(d.filtered(lambda x: x.estado == "tarde")),
                "minutos_tarde": sum(d.mapped("minutos_tarde")),
                "horas_normales": normales,
                "horas_extra": extra,
                "salario_hora": salario,
                "factor_extra": politica.factor_extra,
            })
        self.env["asistencia.prenomina.linea"].create(lineas)

    def _evaluar_dia(self, emp, fecha, marcas_utc, politica, tz):
        """Aplica las reglas de negocio a las marcas de un empleado en un día."""
        laboral = politica.es_dia_laboral(fecha)
        base = {"prenomina_id": self.id, "employee_id": emp.id, "fecha": fecha,
                "num_marcas": len(marcas_utc)}
        if not marcas_utc:
            return dict(base, estado="ausente") if laboral else None
        entrada, salida = marcas_utc[0], marcas_utc[-1]
        base.update(entrada=entrada)
        if len(marcas_utc) == 1 or (salida - entrada) < timedelta(minutes=5):
            return dict(base, estado="incompleta")

        horas = (salida - entrada).total_seconds() / 3600.0
        if horas > 5:
            horas -= politica.almuerzo_horas
        horas = round(max(horas, 0.0), 2)
        base.update(salida=salida, horas_trabajadas=horas)
        if not laboral:
            return dict(base, estado="descanso", horas_extra=horas)

        loc = pytz.utc.localize(entrada).astimezone(tz)
        hora_llegada = loc.hour + loc.minute / 60.0 + loc.second / 3600.0
        limite = politica.hora_entrada + politica.tolerancia_min / 60.0
        minutos_tarde = 0
        if hora_llegada > limite:
            minutos_tarde = int(round((hora_llegada - politica.hora_entrada) * 60))
        return dict(base,
                    estado="tarde" if minutos_tarde else "normal",
                    minutos_tarde=minutos_tarde,
                    horas_normales=min(horas, politica.horas_jornada),
                    horas_extra=round(max(horas - politica.horas_jornada, 0.0), 2))


class AsistenciaPrenominaLinea(models.Model):
    _name = "asistencia.prenomina.linea"
    _description = "Resumen de pre-nómina por empleado"
    _order = "employee_id"

    prenomina_id = fields.Many2one("asistencia.prenomina", required=True, ondelete="cascade")
    estado = fields.Selection(related="prenomina_id.estado", store=True)
    employee_id = fields.Many2one("hr.employee", "Empleado", required=True)
    department_id = fields.Many2one(related="employee_id.department_id", store=True)
    dias_laborados = fields.Integer("Días laborados")
    ausencias = fields.Integer()
    incompletas = fields.Integer("Marcas incompletas")
    tardanzas = fields.Integer()
    minutos_tarde = fields.Integer("Min. tarde")
    horas_normales = fields.Float("Horas normales", digits=(8, 2))
    horas_extra = fields.Float("Horas extra", digits=(8, 2))
    salario_hora = fields.Float("Salario/hora (L)", digits=(8, 2))
    factor_extra = fields.Float(digits=(4, 2))
    monto_normal = fields.Float("Pago normal (L)", compute="_compute_montos", store=True)
    monto_extra = fields.Float("Pago extra (L)", compute="_compute_montos", store=True)
    total = fields.Float("Total (L)", compute="_compute_montos", store=True)

    @api.depends("horas_normales", "horas_extra", "salario_hora", "factor_extra")
    def _compute_montos(self):
        for l in self:
            l.monto_normal = round(l.horas_normales * l.salario_hora, 2)
            l.monto_extra = round(l.horas_extra * l.salario_hora * l.factor_extra, 2)
            l.total = l.monto_normal + l.monto_extra


class AsistenciaDia(models.Model):
    _name = "asistencia.dia"
    _description = "Detalle diario de asistencia"
    _order = "fecha desc, employee_id"

    prenomina_id = fields.Many2one("asistencia.prenomina", required=True, ondelete="cascade")
    employee_id = fields.Many2one("hr.employee", "Empleado", required=True)
    department_id = fields.Many2one(related="employee_id.department_id", store=True)
    fecha = fields.Date(required=True)
    entrada = fields.Datetime()
    salida = fields.Datetime()
    num_marcas = fields.Integer("# marcas")
    horas_trabajadas = fields.Float(digits=(6, 2))
    horas_normales = fields.Float(digits=(6, 2))
    horas_extra = fields.Float(digits=(6, 2))
    minutos_tarde = fields.Integer("Min. tarde")
    estado = fields.Selection(ESTADOS_DIA, required=True)
    attendance_id = fields.Many2one("hr.attendance", "Asistencia Odoo", ondelete="set null")

    def _crear_asistencia_odoo(self):
        """Refleja los días completos en el módulo nativo de Asistencias de Odoo."""
        Att = self.env["hr.attendance"].sudo()
        for dia in self.filtered(lambda d: d.entrada and d.salida):
            existente = Att.search([("employee_id", "=", dia.employee_id.id),
                                    ("check_in", "=", dia.entrada)], limit=1)
            if existente:
                dia.attendance_id = existente
                continue
            try:
                with self.env.cr.savepoint():
                    dia.attendance_id = Att.create({"employee_id": dia.employee_id.id,
                                                    "check_in": dia.entrada,
                                                    "check_out": dia.salida})
            except Exception:  # noqa: BLE001 - solapamiento con registro manual
                continue
