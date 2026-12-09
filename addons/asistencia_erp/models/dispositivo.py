import logging
import time

from odoo import _, api, fields, models
from odoo.exceptions import UserError

_logger = logging.getLogger(__name__)

try:
    from zk import ZK  # librería pyzk: protocolo TCP/UDP de relojes ZKTeco
except ImportError:  # pragma: no cover
    ZK = None


def _tz_get(self):
    import pytz
    return [(tz, tz) for tz in sorted(pytz.all_timezones)]


class AsistenciaDispositivo(models.Model):
    """Reloj biométrico ZKTeco conectado por TCP/IP (puerto 4370)."""

    _name = "asistencia.dispositivo"
    _description = "Reloj biométrico"

    name = fields.Char("Nombre", required=True, default="Reloj ZKTeco F19")
    active = fields.Boolean(default=True)
    ip = fields.Char("Dirección IP", required=True, default="192.168.1.201")
    puerto = fields.Integer("Puerto", default=4370)
    comm_key = fields.Integer("Clave de comunicación", default=0,
                              help="Menú Comm. > Seguridad del reloj (0 por defecto)")
    timeout = fields.Integer("Tiempo de espera (s)", default=8)
    forzar_udp = fields.Boolean("Forzar UDP", default=False,
                                help="Marcar solo si el reloj no responde por TCP")
    tz = fields.Selection(_tz_get, "Zona horaria del reloj",
                          default="America/Tegucigalpa", required=True)
    sincronizacion_auto = fields.Boolean("Sincronización automática", default=True,
                                         help="Incluido en la tarea programada")
    estado = fields.Selection([("sin_probar", "Sin probar"),
                               ("conectado", "Conectado"),
                               ("error", "Error")], default="sin_probar", readonly=True)
    numero_serie = fields.Char("Número de serie", help="Se llena con 'Probar conexión'. "
                               "Es la credencial con la que el reloj se identifica por ADMS.")
    adms_activo = fields.Boolean("Recibir por ADMS (push)", default=False,
                                 help="Acepta marcas enviadas por el reloj en tiempo real "
                                      "a /iclock/cdata")
    adms_ultimo_contacto = fields.Datetime("Último contacto ADMS", readonly=True)
    adms_ip_origen = fields.Char("IP de origen ADMS", readonly=True)
    firmware = fields.Char(readonly=True)
    modelo = fields.Char(readonly=True)
    ultima_sincronizacion = fields.Datetime(readonly=True)
    ultimo_mensaje = fields.Char(readonly=True)
    log_ids = fields.One2many("asistencia.sync.log", "dispositivo_id", "Historial")
    marca_count = fields.Integer(compute="_compute_marca_count")

    def _compute_marca_count(self):
        datos = self.env["asistencia.marca"]._read_group(
            [("dispositivo_id", "in", self.ids)], ["dispositivo_id"], ["__count"])
        conteo = {disp.id: n for disp, n in datos}
        for rec in self:
            rec.marca_count = conteo.get(rec.id, 0)

    # ------------------------------------------------------------------ conexión
    def _conectar(self):
        self.ensure_one()
        if ZK is None:
            raise UserError(_("La librería pyzk no está instalada en el servidor."))
        zk = ZK(self.ip, port=self.puerto, timeout=self.timeout,
                password=self.comm_key, force_udp=self.forzar_udp, ommit_ping=True)
        return zk.connect()

    def _notificar(self, titulo, mensaje, tipo="success"):
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {"title": titulo, "message": mensaje, "type": tipo,
                       "sticky": tipo != "success",
                       "next": {"type": "ir.actions.client", "tag": "soft_reload"}},
        }

    def action_probar_conexion(self):
        self.ensure_one()
        conn = None
        try:
            conn = self._conectar()
            usuarios = len(conn.get_users())
            self.write({
                "estado": "conectado",
                "numero_serie": conn.get_serialnumber(),
                "firmware": conn.get_firmware_version(),
                "modelo": conn.get_device_name(),
                "ultimo_mensaje": _("Conexión OK. %s usuarios en el reloj.") % usuarios,
            })
            return self._notificar(_("Conexión exitosa"), self.ultimo_mensaje)
        except Exception as e:  # noqa: BLE001 - se muestra al usuario
            self.write({"estado": "error", "ultimo_mensaje": str(e)[:250]})
            return self._notificar(_("No se pudo conectar"), str(e), "danger")
        finally:
            if conn:
                conn.disconnect()

    def action_sincronizar(self):
        self.ensure_one()
        log = self._sincronizar()
        if log.resultado == "ok":
            return self._notificar(
                _("Sincronización completa"),
                _("%(n)s marcas nuevas de %(t)s leídas en %(s).1f s.",
                  n=log.marcas_nuevas, t=log.marcas_leidas, s=log.duracion))
        return self._notificar(_("Error de sincronización"), log.mensaje, "danger")

    def _sincronizar(self):
        """Descarga el registro de marcas del reloj y lo guarda (sin duplicados)."""
        self.ensure_one()
        inicio = time.time()
        conn = None
        vals = {"dispositivo_id": self.id}
        try:
            conn = self._conectar()
            conn.disable_device()  # bloquea el teclado mientras se lee
            try:
                registros = conn.get_attendance()
            finally:
                conn.enable_device()
            datos = [(str(a.user_id), a.timestamp, a.punch, a.status) for a in registros]
            nuevas = self.env["asistencia.marca"]._registrar_marcas(
                datos, self.tz, dispositivo=self, origen="reloj")
            vals.update(resultado="ok", marcas_leidas=len(datos), marcas_nuevas=nuevas,
                        mensaje=_("OK"))
            self.write({"estado": "conectado",
                        "ultima_sincronizacion": fields.Datetime.now(),
                        "ultimo_mensaje": _("%s marcas nuevas") % nuevas})
        except Exception as e:  # noqa: BLE001
            _logger.warning("Sincronización fallida con %s: %s", self.ip, e)
            vals.update(resultado="error", mensaje=str(e)[:250])
            self.write({"estado": "error", "ultimo_mensaje": str(e)[:250]})
        finally:
            if conn:
                conn.disconnect()
        vals["duracion"] = time.time() - inicio
        return self.env["asistencia.sync.log"].sudo().create(vals)

    def action_importar_usuarios(self):
        """Crea/enlaza empleados a partir de los usuarios registrados en el reloj."""
        self.ensure_one()
        conn = None
        try:
            conn = self._conectar()
            usuarios = conn.get_users()
        except Exception as e:  # noqa: BLE001
            return self._notificar(_("No se pudo conectar"), str(e), "danger")
        finally:
            if conn:
                conn.disconnect()
        Empleado = self.env["hr.employee"]
        creados = 0
        for u in usuarios:
            if Empleado.search_count([("zk_user_id", "=", str(u.user_id))]):
                continue
            Empleado.create({"name": u.name or _("Usuario %s") % u.user_id,
                             "zk_user_id": str(u.user_id)})
            creados += 1
        self.env["asistencia.marca"]._enlazar_empleados()
        return self._notificar(_("Usuarios importados"),
                               _("%(c)s empleados nuevos de %(t)s usuarios en el reloj.",
                                 c=creados, t=len(usuarios)))

    def action_ver_marcas(self):
        self.ensure_one()
        action = self.env["ir.actions.act_window"]._for_xml_id(
            "asistencia_erp.action_asistencia_marca")
        action["domain"] = [("dispositivo_id", "=", self.id)]
        return action

    @api.model
    def _cron_sincronizar(self):
        for disp in self.search([("sincronizacion_auto", "=", True)]):
            disp._sincronizar()
            self.env.cr.commit()  # cada reloj se guarda de forma independiente


class AsistenciaSyncLog(models.Model):
    """Bitácora de auditoría de cada sincronización (control COSO / KPI)."""

    _name = "asistencia.sync.log"
    _description = "Historial de sincronización"
    _order = "create_date desc"

    dispositivo_id = fields.Many2one("asistencia.dispositivo", required=True,
                                     ondelete="cascade")
    canal = fields.Selection([("pull", "Lectura TCP (puerto 4370)"), ("adms", "ADMS (push)")],
                             default="pull", required=True)
    resultado = fields.Selection([("ok", "Exitosa"), ("error", "Error")], required=True)
    marcas_leidas = fields.Integer()
    marcas_nuevas = fields.Integer()
    duracion = fields.Float("Duración (s)", digits=(6, 2))
    mensaje = fields.Char()
    create_uid = fields.Many2one("res.users", "Ejecutado por", readonly=True)
