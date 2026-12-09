from odoo import _, api, fields, models
from odoo.exceptions import UserError, ValidationError

# Campos que solo cambian con una instrucción documentada de RR. HH.
CAMPOS_PARAMETRO = {
    "hora_entrada", "hora_salida", "tolerancia_min", "horas_jornada", "almuerzo_horas",
    "factor_extra", "hora_nivel2", "factor_extra_nivel2", "hora_nivel3", "factor_extra_nivel3",
    "factor_descanso", "factor_feriado", "feriado_pagado", "tz",
    "dia_lun", "dia_mar", "dia_mie", "dia_jue", "dia_vie", "dia_sab", "dia_dom",
}


class AsistenciaPolitica(models.Model):
    """Reglas de negocio de la jornada laboral (horario, tolerancia, extras, feriados).

    Solo el Administrador las modifica, y cada cambio exige la referencia de la
    instrucción de RR. HH. que lo autoriza; el historial queda en el chatter.
    """

    _name = "asistencia.politica"
    _description = "Política de asistencia"
    _inherit = ["mail.thread"]

    name = fields.Char("Nombre", required=True, default="Jornada diurna", tracking=True)
    active = fields.Boolean(default=True)
    # Horario
    hora_entrada = fields.Float("Hora de entrada", default=8.0, tracking=True,
                                help="Formato 24 h. 8.5 = 08:30")
    hora_salida = fields.Float("Hora de salida", default=17.0, tracking=True)
    tolerancia_min = fields.Integer("Tolerancia (min)", default=10, tracking=True,
                                    help="Minutos de gracia antes de contar llegada tardía")
    horas_jornada = fields.Float("Horas de jornada", default=8.0, tracking=True)
    almuerzo_horas = fields.Float("Descanso de almuerzo (h)", default=1.0, tracking=True,
                                  help="Se descuenta si el empleado estuvo más de 5 h")
    tz = fields.Selection("_tz_get", "Zona horaria", default="America/Tegucigalpa",
                          required=True, tracking=True)
    # Niveles de hora extra por franja horaria
    factor_extra = fields.Float(
        "Nivel 1: factor extra diurna", default=1.25, tracking=True,
        help="Horas extra trabajadas antes de la hora de inicio del nivel 2. "
             "1.25 = recargo del 25 % (jornada diurna, Código del Trabajo de Honduras, art. 330)")
    hora_nivel2 = fields.Float("Nivel 2 desde", default=19.0, tracking=True,
                               help="Hora en que empieza la franja mixta (19:00 por defecto)")
    factor_extra_nivel2 = fields.Float(
        "Nivel 2: factor extra mixta", default=1.50, tracking=True,
        help="1.50 = recargo del 50 % (jornada mixta, art. 330)")
    hora_nivel3 = fields.Float("Nivel 3 desde", default=22.0, tracking=True,
                               help="Hora en que empieza la franja nocturna")
    factor_extra_nivel3 = fields.Float(
        "Nivel 3: factor extra nocturna", default=1.75, tracking=True,
        help="1.75 = recargo del 75 % (jornada nocturna, art. 330)")
    # Días de descanso y feriados
    factor_descanso = fields.Float(
        "Factor día de descanso", default=2.0, tracking=True,
        help="Se aplica a todas las horas trabajadas en un día no laboral (p. ej. sábado o "
             "domingo). 2.0 = pago doble")
    factor_feriado = fields.Float(
        "Factor feriado trabajado", default=2.0, tracking=True,
        help="Se aplica a todas las horas trabajadas en un feriado. 2.0 = pago doble")
    feriado_pagado = fields.Boolean(
        "Feriado no trabajado se paga", default=True, tracking=True,
        help="Si está marcado, un feriado en día laboral sin marcas se paga como jornada "
             "normal y no cuenta como ausencia")
    dia_lun = fields.Boolean("Lunes", default=True, tracking=True)
    dia_mar = fields.Boolean("Martes", default=True, tracking=True)
    dia_mie = fields.Boolean("Miércoles", default=True, tracking=True)
    dia_jue = fields.Boolean("Jueves", default=True, tracking=True)
    dia_vie = fields.Boolean("Viernes", default=True, tracking=True)
    dia_sab = fields.Boolean("Sábado", default=False, tracking=True)
    dia_dom = fields.Boolean("Domingo", default=False, tracking=True)
    # Gobierno del cambio
    instruccion_rrhh = fields.Char(
        "Instrucción de RR. HH.", tracking=True,
        help="Referencia del memorando, correo o ticket con el que RR. HH. solicitó el cambio")
    autorizado_por_id = fields.Many2one(
        "res.users", "Autorizado por (RR. HH.)", tracking=True,
        domain=lambda self: [("groups_id", "in", self.env.ref(
            "asistencia_erp.group_asistencia_rrhh").id)])

    @api.model
    def _tz_get(self):
        import pytz
        return [(tz, tz) for tz in sorted(pytz.all_timezones)]

    @api.constrains("hora_entrada", "hora_salida", "horas_jornada", "factor_extra",
                    "hora_nivel2", "hora_nivel3", "factor_extra_nivel2",
                    "factor_extra_nivel3", "factor_descanso", "factor_feriado")
    def _check_valores(self):
        for rec in self:
            if not (0 <= rec.hora_entrada < rec.hora_salida <= 24):
                raise ValidationError(_("La hora de entrada debe ser menor a la de salida."))
            if rec.horas_jornada <= 0:
                raise ValidationError(_("Las horas de jornada deben ser mayores a 0."))
            if min(rec.factor_extra, rec.factor_extra_nivel2, rec.factor_extra_nivel3,
                   rec.factor_descanso, rec.factor_feriado) < 1:
                raise ValidationError(_("Los factores de pago deben ser mayores o iguales a 1."))
            if not (rec.hora_nivel2 <= rec.hora_nivel3 <= 24):
                raise ValidationError(_("El nivel 2 debe empezar antes que el nivel 3."))

    def write(self, vals):
        cambia_parametros = CAMPOS_PARAMETRO & set(vals)
        if cambia_parametros and not self.env.su:
            if not vals.get("instruccion_rrhh") or not (
                    vals.get("autorizado_por_id") or self.autorizado_por_id):
                raise UserError(_(
                    "Para cambiar parámetros de la política indique una nueva referencia en "
                    "«Instrucción de RR. HH.» y quién lo autorizó. Así queda trazado qué "
                    "instrucción originó cada cambio."))
        return super().write(vals)

    def es_dia_laboral(self, fecha):
        self.ensure_one()
        dias = [self.dia_lun, self.dia_mar, self.dia_mie, self.dia_jue,
                self.dia_vie, self.dia_sab, self.dia_dom]
        return dias[fecha.weekday()]

    def factores_extra(self):
        """Franjas de hora extra: [(desde_hora, hasta_hora, factor, nivel)]."""
        self.ensure_one()
        return [(0.0, self.hora_nivel2, self.factor_extra, 1),
                (self.hora_nivel2, self.hora_nivel3, self.factor_extra_nivel2, 2),
                (self.hora_nivel3, 48.0, self.factor_extra_nivel3, 3)]


class AsistenciaFeriado(models.Model):
    """Días feriados nacionales o de la empresa."""

    _name = "asistencia.feriado"
    _description = "Feriado"
    _inherit = ["mail.thread"]
    _order = "fecha"

    name = fields.Char("Feriado", required=True, tracking=True)
    fecha = fields.Date(required=True, tracking=True)
    company_id = fields.Many2one("res.company", default=lambda self: self.env.company)

    _sql_constraints = [("fecha_unica", "unique(fecha, company_id)",
                         "Ya existe un feriado en esa fecha.")]
