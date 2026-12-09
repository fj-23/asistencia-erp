from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    zk_user_id = fields.Char("ID en reloj biométrico", index=True, copy=False,
                             help="Número de usuario con el que el empleado "
                                  "marca en el reloj ZKTeco")
    salario_hora = fields.Float("Salario por hora (L)",
                                groups="asistencia_erp.group_asistencia_usuario")
    politica_id = fields.Many2one("asistencia.politica", "Política de asistencia")

    _sql_constraints = [
        ("zk_user_id_uniq", "unique(zk_user_id, company_id)",
         "Ya existe un empleado con ese ID de reloj."),
    ]
