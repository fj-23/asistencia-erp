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
    ("feriado", "Feriado (no trabajado)"),
    ("feriado_trabajado", "Trabajó en feriado"),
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

    def _verificar_rrhh(self):
        if not self.env.user.has_group("asistencia_erp.group_asistencia_rrhh"):
            raise UserError(_("Solo la jefatura de RR. HH. puede aprobar o reabrir una pre-nómina."))

    def action_aprobar(self):
        self._verificar_rrhh()
        for rec in self:
            if rec.estado != "calculado":
                raise UserError(_("Primero calcule el período."))
            rec.estado = "aprobado"
            rec.message_post(body=_("Pre-nómina aprobada por %s. Total: L %s")
                             % (self.env.user.name, f"{rec.total_pagar:,.2f}"))
        return True

    def action_borrador(self):
        self._verificar_rrhh()
        self.write({"estado": "borrador"})
        for rec in self:
            rec.message_post(body=_("Pre-nómina reabierta por %s.") % self.env.user.name)
        return True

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

        feriados = set(self.env["asistencia.feriado"].search([
            ("fecha", ">=", self.fecha_inicio), ("fecha", "<=", self.fecha_fin)]).mapped("fecha"))
        dias_vals = []
        n_dias = (self.fecha_fin - self.fecha_inicio).days + 1
        for emp in empleados:
            politica = emp.politica_id or self.politica_id
            tz = pytz.timezone(politica.tz or "America/Tegucigalpa")
            for i in range(n_dias):
                fecha = self.fecha_inicio + timedelta(days=i)
                vals = self._evaluar_dia(emp, fecha, por_dia.get((emp.id, fecha), []),
                                         politica, tz, fecha in feriados)
                if vals:
                    dias_vals.append(vals)
        dias = self.env["asistencia.dia"].create(dias_vals)
        dias._crear_asistencia_odoo()

        lineas = []
        for emp in empleados:
            d = dias.filtered(lambda x: x.employee_id == emp)
            salario = emp.sudo().salario_hora
            lineas.append({
                "prenomina_id": self.id,
                "employee_id": emp.id,
                "dias_laborados": len(d.filtered(lambda x: x.estado in (
                    "normal", "tarde", "descanso", "feriado_trabajado"))),
                "ausencias": len(d.filtered(lambda x: x.estado == "ausente")),
                "incompletas": len(d.filtered(lambda x: x.estado == "incompleta")),
                "tardanzas": len(d.filtered(lambda x: x.estado == "tarde")),
                "minutos_tarde": sum(d.mapped("minutos_tarde")),
                "horas_normales": sum(d.mapped("horas_normales")),
                "horas_extra": sum(d.mapped("horas_extra")),
                "horas_extra_n1": sum(d.mapped("horas_extra_n1")),
                "horas_extra_n2": sum(d.mapped("horas_extra_n2")),
                "horas_extra_n3": sum(d.mapped("horas_extra_n3")),
                "horas_descanso": sum(d.mapped("horas_descanso")),
                "horas_feriado": sum(d.mapped("horas_feriado")),
                "salario_hora": salario,
                "monto_normal": round(sum(d.mapped("horas_normales")) * salario, 2),
                "monto_extra": round(sum(d.mapped("monto_extra")) * salario, 2),
            })
        self.env["asistencia.prenomina.linea"].create(lineas)

    def _evaluar_dia(self, emp, fecha, marcas_utc, politica, tz, es_feriado=False):
        """Aplica las reglas de negocio a las marcas de un empleado en un día.

        ``monto_extra`` del día se guarda en "horas equivalentes" (horas × factor) y se
        multiplica por el salario por hora en el resumen del empleado.
        """
        laboral = politica.es_dia_laboral(fecha)
        base = {"prenomina_id": self.id, "employee_id": emp.id, "fecha": fecha,
                "num_marcas": len(marcas_utc), "es_feriado": es_feriado}
        if not marcas_utc:
            if es_feriado and laboral:
                pagadas = politica.horas_jornada if politica.feriado_pagado else 0.0
                return dict(base, estado="feriado", horas_normales=pagadas)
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
        if es_feriado:
            # Feriado trabajado: todas las horas con el factor de feriado y, si el
            # feriado es pagado y cae en día laboral, además la jornada normal.
            pagadas = politica.horas_jornada if (politica.feriado_pagado and laboral) else 0.0
            return dict(base, estado="feriado_trabajado", horas_normales=pagadas,
                        horas_extra=horas, horas_feriado=horas,
                        monto_extra=round(horas * politica.factor_feriado, 4))
        if not laboral:
            return dict(base, estado="descanso", horas_extra=horas, horas_descanso=horas,
                        monto_extra=round(horas * politica.factor_descanso, 4))

        loc = pytz.utc.localize(entrada).astimezone(tz)
        hora_llegada = loc.hour + loc.minute / 60.0 + loc.second / 3600.0
        limite = politica.hora_entrada + politica.tolerancia_min / 60.0
        minutos_tarde = 0
        if hora_llegada > limite:
            minutos_tarde = int(round((hora_llegada - politica.hora_entrada) * 60))
        extra = round(max(horas - politica.horas_jornada, 0.0), 2)

        # Las horas extra son las últimas del día: se reparten por franja horaria.
        niveles = {1: 0.0, 2: 0.0, 3: 0.0}
        equivalentes = 0.0
        if extra:
            sal_loc = pytz.utc.localize(salida).astimezone(tz)
            fin = (sal_loc.date() - fecha).days * 24 + sal_loc.hour + sal_loc.minute / 60.0 \
                + sal_loc.second / 3600.0
            ini = fin - extra
            for desde, hasta, factor, nivel in politica.factores_extra():
                h = max(0.0, min(fin, hasta) - max(ini, desde))
                niveles[nivel] += h
                equivalentes += h * factor
        return dict(base,
                    estado="tarde" if minutos_tarde else "normal",
                    minutos_tarde=minutos_tarde,
                    horas_normales=min(horas, politica.horas_jornada),
                    horas_extra=extra,
                    horas_extra_n1=round(niveles[1], 2),
                    horas_extra_n2=round(niveles[2], 2),
                    horas_extra_n3=round(niveles[3], 2),
                    monto_extra=round(equivalentes, 4))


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
    horas_extra = fields.Float("Horas con recargo", digits=(8, 2),
                               help="Extra niveles 1-3 + días de descanso + feriados trabajados")
    horas_extra_n1 = fields.Float("Extra N1 (diurna)", digits=(8, 2))
    horas_extra_n2 = fields.Float("Extra N2 (mixta)", digits=(8, 2))
    horas_extra_n3 = fields.Float("Extra N3 (nocturna)", digits=(8, 2))
    horas_descanso = fields.Float("Horas en descanso", digits=(8, 2))
    horas_feriado = fields.Float("Horas en feriado", digits=(8, 2))
    salario_hora = fields.Float("Salario/hora (L)", digits=(8, 2))
    monto_normal = fields.Float("Pago normal (L)", digits=(10, 2))
    monto_extra = fields.Float("Pago con recargo (L)", digits=(10, 2))
    total = fields.Float("Total (L)", compute="_compute_total", store=True)

    @api.depends("monto_normal", "monto_extra")
    def _compute_total(self):
        for l in self:
            l.total = round(l.monto_normal + l.monto_extra, 2)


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
    horas_extra = fields.Float("Horas con recargo", digits=(6, 2))
    horas_extra_n1 = fields.Float("Extra N1", digits=(6, 2))
    horas_extra_n2 = fields.Float("Extra N2", digits=(6, 2))
    horas_extra_n3 = fields.Float("Extra N3", digits=(6, 2))
    horas_descanso = fields.Float("H. descanso", digits=(6, 2))
    horas_feriado = fields.Float("H. feriado", digits=(6, 2))
    monto_extra = fields.Float("Horas equivalentes con recargo", digits=(8, 4),
                               help="Suma de horas × factor; se multiplica por el salario por hora")
    es_feriado = fields.Boolean("Feriado")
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
