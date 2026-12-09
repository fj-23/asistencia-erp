"""Receptor ADMS / PUSH SDK de ZKTeco ("iclock").

El reloj, configurado en Menú > Comm. > Cloud Server (ADMS), envía cada marca por HTTP
en el momento en que ocurre (modelo push, equivalente a un webhook):

  GET  /iclock/cdata?SN=...&options=all   -> el reloj se presenta; respondemos su configuración
  POST /iclock/cdata?SN=...&table=ATTLOG  -> marcas nuevas (una por línea)
  POST /iclock/cdata?SN=...&table=OPERLOG -> operaciones (alta de usuarios, etc.)
  GET  /iclock/getrequest?SN=...          -> latido: ¿hay comandos para mí? -> "OK"
  POST /iclock/devicecmd?SN=...           -> resultado de comandos -> "OK"

Seguridad: solo se aceptan datos de relojes cuyo número de serie esté registrado en Odoo
y que tengan habilitada la opción "Recibir por ADMS".
"""
import logging
import time
from datetime import datetime

from odoo import fields, http
from odoo.http import request

_logger = logging.getLogger(__name__)


def _texto(cuerpo, status=200):
    return request.make_response(cuerpo, headers=[("Content-Type", "text/plain")],
                                 status=status)


class AdmsController(http.Controller):

    def _dispositivo(self):
        sn = (request.params.get("SN") or "").strip()
        disp = request.env["asistencia.dispositivo"].sudo().search(
            [("numero_serie", "=", sn), ("adms_activo", "=", True)], limit=1)
        if not disp:
            _logger.warning("ADMS: reloj no autorizado SN=%s desde %s", sn,
                            request.httprequest.remote_addr)
        else:
            disp.write({"adms_ultimo_contacto": fields.Datetime.now(),
                        "adms_ip_origen": request.httprequest.remote_addr})
        return disp

    @http.route(["/iclock/cdata", "/iclock/cdata.aspx"], type="http", auth="none",
                methods=["GET", "POST"], csrf=False, save_session=False)
    def cdata(self, **kw):
        disp = self._dispositivo()
        if not disp:
            return _texto("UNKNOWN DEVICE", 403)

        if request.httprequest.method == "GET":
            # Saludo inicial: le indicamos al reloj qué enviar y cada cuánto.
            return _texto("\n".join([
                f"GET OPTION FROM: {disp.numero_serie}",
                "ATTLOGStamp=None",     # None = enviar todo el historial (se deduplica)
                "OPERLOGStamp=9999",
                "ATTPHOTOStamp=None",
                "ErrorDelay=30",
                "Delay=10",             # segundos entre latidos
                "TransTimes=00:00;14:05",
                "TransInterval=1",
                "TransFlag=TransData AttLog OpLog EnrollUser",
                "TimeZone=-6",
                "Realtime=1",           # enviar cada marca al instante
                "Encrypt=None",
            ]) + "\n")

        tabla = (request.params.get("table") or "").upper()
        cuerpo = request.httprequest.get_data(as_text=True) or ""
        if not cuerpo and request.httprequest.form:
            # Algunos firmwares envían Content-Type de formulario: se reconstruye el texto.
            cuerpo = "\n".join(k + (f"={v}" if v else "")
                               for k, v in request.httprequest.form.items(multi=True))
        if tabla == "ATTLOG":
            inicio = time.time()
            registros = []
            for linea in cuerpo.splitlines():
                p = linea.strip().split("\t")
                if len(p) < 2:
                    continue
                try:
                    ts = datetime.strptime(p[1].strip()[:19], "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                punch = int(p[2]) if len(p) > 2 and p[2].strip().isdigit() else 0
                status = int(p[3]) if len(p) > 3 and p[3].strip().isdigit() else 0
                registros.append((p[0].strip(), ts, punch, status))
            nuevas = request.env["asistencia.marca"].sudo()._registrar_marcas(
                registros, disp.tz, dispositivo=disp, origen="adms")
            request.env["asistencia.sync.log"].sudo().create({
                "dispositivo_id": disp.id, "canal": "adms", "resultado": "ok",
                "marcas_leidas": len(registros), "marcas_nuevas": nuevas,
                "duracion": time.time() - inicio, "mensaje": "Push ADMS"})
            disp.write({"estado": "conectado", "ultima_sincronizacion": fields.Datetime.now(),
                        "ultimo_mensaje": f"ADMS: {nuevas} marcas nuevas"})
            return _texto(f"OK: {len(registros)}")

        if tabla == "OPERLOG":
            # Altas de usuario en el reloj -> se crean como empleados en Odoo.
            Empleado = request.env["hr.employee"].sudo()
            for linea in cuerpo.splitlines():
                if not linea.startswith("USER "):
                    continue
                datos = dict(kv.split("=", 1) for kv in linea[5:].split("\t") if "=" in kv)
                pin = datos.get("PIN", "").strip()
                if pin and not Empleado.search_count([("zk_user_id", "=", pin)]):
                    Empleado.create({"name": datos.get("Name") or f"Usuario {pin}",
                                     "zk_user_id": pin,
                                     "company_id": request.env.ref("base.main_company").id})
            request.env["asistencia.marca"].sudo()._enlazar_empleados()
            return _texto("OK")

        return _texto("OK")

    @http.route(["/iclock/getrequest", "/iclock/getrequest.aspx"], type="http",
                auth="none", methods=["GET"], csrf=False, save_session=False)
    def getrequest(self, **kw):
        return _texto("OK" if self._dispositivo() else "UNKNOWN DEVICE")

    @http.route(["/iclock/devicecmd", "/iclock/devicecmd.aspx"], type="http",
                auth="none", methods=["POST"], csrf=False, save_session=False)
    def devicecmd(self, **kw):
        return _texto("OK")
