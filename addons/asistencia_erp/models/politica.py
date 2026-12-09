from odoo import api, fields, models
from odoo.exceptions import ValidationError


class AsistenciaPolitica(models.Model):
    """Reglas de negocio de la jornada laboral (horario, tolerancia, extras)."""

    _name = "asistencia.politica"
    _description = "Política de asistencia"

    name = fields.Char("Nombre", required=True, default="Jornada diurna")
    active = fields.Boolean(default=True)
    hora_entrada = fields.Float("Hora de entrada", default=8.0,
                                help="Formato 24 h. 8.5 = 08:30")
    hora_salida = fields.Float("Hora de salida", default=17.0)
    tolerancia_min = fields.Integer("Tolerancia (min)", default=10,
                                    help="Minutos de gracia antes de contar llegada tardía")
    horas_jornada = fields.Float("Horas de jornada", default=8.0)
    almuerzo_horas = fields.Float("Descanso de almuerzo (h)", default=1.0,
                                  help="Se descuenta si el empleado estuvo más de 5 h")
    factor_extra = fields.Float("Factor hora extra", default=1.25,
                                help="1.25 = recargo de 25 % (jornada diurna, "
                                     "Código del Trabajo de Honduras, art. 330)")
    tz = fields.Selection("_tz_get", "Zona horaria", default="America/Tegucigalpa",
                          required=True)
    dia_lun = fields.Boolean("Lunes", default=True)
    dia_mar = fields.Boolean("Martes", default=True)
    dia_mie = fields.Boolean("Miércoles", default=True)
    dia_jue = fields.Boolean("Jueves", default=True)
    dia_vie = fields.Boolean("Viernes", default=True)
    dia_sab = fields.Boolean("Sábado", default=False)
    dia_dom = fields.Boolean("Domingo", default=False)

    @api.model
    def _tz_get(self):
        import pytz
        return [(tz, tz) for tz in sorted(pytz.all_timezones)]

    @api.constrains("hora_entrada", "hora_salida", "horas_jornada", "factor_extra")
    def _check_valores(self):
        for rec in self:
            if not (0 <= rec.hora_entrada < rec.hora_salida <= 24):
                raise ValidationError("La hora de entrada debe ser menor a la de salida.")
            if rec.horas_jornada <= 0 or rec.factor_extra < 1:
                raise ValidationError("Jornada > 0 y factor de hora extra >= 1.")

    def es_dia_laboral(self, fecha):
        self.ensure_one()
        dias = [self.dia_lun, self.dia_mar, self.dia_mie, self.dia_jue,
                self.dia_vie, self.dia_sab, self.dia_dom]
        return dias[fecha.weekday()]
