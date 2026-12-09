import base64

from odoo import _, fields, models
from odoo.exceptions import UserError


class AsistenciaImportarWizard(models.TransientModel):
    """Plan B / contingencia: carga el archivo de marcas descargado por USB."""

    _name = "asistencia.importar.wizard"
    _description = "Importar marcas desde archivo"

    archivo = fields.Binary("Archivo (attlog .dat / .csv / .txt)", required=True)
    nombre_archivo = fields.Char()
    dispositivo_id = fields.Many2one("asistencia.dispositivo", "Reloj de origen")
    tz = fields.Selection(lambda self: self.env["asistencia.politica"]._tz_get(),
                          "Zona horaria", default="America/Tegucigalpa", required=True)

    def action_importar(self):
        self.ensure_one()
        crudo = base64.b64decode(self.archivo)
        try:
            texto = crudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto = crudo.decode("latin-1")
        Marca = self.env["asistencia.marca"]
        registros, errores = Marca.parsear_archivo(texto)
        if not registros:
            raise UserError(_("No se encontraron marcas válidas en el archivo."))
        nuevas = Marca._registrar_marcas(registros, self.tz,
                                         dispositivo=self.dispositivo_id, origen="archivo")
        mensaje = _("%(n)s marcas nuevas de %(t)s leídas.", n=nuevas, t=len(registros))
        if errores:
            mensaje += _(" Líneas con error: %s") % ", ".join(map(str, errores[:20]))
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": _("Importación completa"), "message": mensaje,
                       "type": "warning" if errores else "success", "sticky": False,
                       "next": {"type": "ir.actions.act_window_close"}},
        }
