from datetime import datetime

import pytz

from odoo import _, api, fields, models
from odoo.exceptions import UserError


class AsistenciaMarca(models.Model):
    """Marca cruda del reloj. Inmutable: es la evidencia auditable."""

    _name = "asistencia.marca"
    _description = "Marca de asistencia"
    _order = "fecha_hora desc"
    _rec_name = "fecha_hora"

    zk_user_id = fields.Char("ID en reloj", required=True, index=True, readonly=True)
    employee_id = fields.Many2one("hr.employee", "Empleado", index=True, readonly=True)
    fecha_hora = fields.Datetime("Fecha y hora", required=True, index=True, readonly=True)
    fecha_local = fields.Date("Día", required=True, index=True, readonly=True,
                              help="Fecha según la zona horaria del reloj")
    dispositivo_id = fields.Many2one("asistencia.dispositivo", "Reloj", readonly=True,
                                     ondelete="restrict")
    origen = fields.Selection([("reloj", "Reloj (lectura TCP)"), ("adms", "Reloj (ADMS push)"),
                               ("archivo", "Archivo USB/CSV")],
                              required=True, readonly=True)
    punch = fields.Integer("Tipo de marca", readonly=True,
                           help="0 entrada, 1 salida, 4 extra entrada... (según reloj)")
    status = fields.Integer("Método", readonly=True)

    _sql_constraints = [
        ("marca_uniq", "unique(zk_user_id, fecha_hora)",
         "La marca ya fue registrada."),
    ]

    def write(self, vals):
        if set(vals) - {"employee_id"}:
            raise UserError(_("Las marcas del reloj no se pueden modificar (control de auditoría)."))
        return super().write(vals)

    def unlink(self):
        raise UserError(_("Las marcas del reloj no se pueden eliminar (control de auditoría)."))

    @api.model
    def _registrar_marcas(self, registros, tz_name, dispositivo=None, origen="reloj"):
        """registros: lista de (zk_user_id, datetime local sin tz, punch, status).
        Convierte a UTC, descarta duplicados y enlaza al empleado. Devuelve # nuevas."""
        if not registros:
            return 0
        tz = pytz.timezone(tz_name or "America/Tegucigalpa")
        empleados = {
            e.zk_user_id: e.id for e in self.env["hr.employee"].sudo().with_context(
                active_test=False).search([("zk_user_id", "!=", False)])
        }
        filas = {}
        for user_id, local_dt, punch, status in registros:
            utc_dt = tz.localize(local_dt).astimezone(pytz.utc).replace(tzinfo=None)
            filas[(str(user_id), utc_dt)] = (local_dt.date(), punch, status)
        fechas = [k[1] for k in filas]
        existentes = self.sudo().search_read(
            [("fecha_hora", ">=", min(fechas)), ("fecha_hora", "<=", max(fechas))],
            ["zk_user_id", "fecha_hora"])
        ya = {(r["zk_user_id"], r["fecha_hora"]) for r in existentes}
        vals = []
        for (user_id, utc_dt), (fecha_local, punch, status) in filas.items():
            if (user_id, utc_dt) in ya:
                continue
            vals.append({
                "zk_user_id": user_id,
                "employee_id": empleados.get(user_id),
                "fecha_hora": utc_dt,
                "fecha_local": fecha_local,
                "dispositivo_id": dispositivo.id if dispositivo else False,
                "origen": origen,
                "punch": punch or 0,
                "status": status or 0,
            })
        self.sudo().create(vals)
        return len(vals)

    @api.model
    def _enlazar_empleados(self):
        """Asigna empleado a marcas que llegaron antes de registrar el ID en el empleado."""
        sueltas = self.sudo().search([("employee_id", "=", False)])
        if not sueltas:
            return 0
        empleados = {e.zk_user_id: e.id for e in self.env["hr.employee"].sudo().search(
            [("zk_user_id", "in", list(set(sueltas.mapped("zk_user_id"))))])}
        n = 0
        for marca in sueltas:
            if marca.zk_user_id in empleados:
                marca.employee_id = empleados[marca.zk_user_id]
                n += 1
        return n

    @api.model
    def parsear_archivo(self, contenido):
        """Lee el archivo 'attlog' que exporta el reloj por USB (o un CSV equivalente).
        Formato por línea: ID <tab|,> AAAA-MM-DD HH:MM:SS [<tab> status <tab> punch ...]"""
        registros, errores = [], []
        for n, linea in enumerate(contenido.splitlines(), 1):
            linea = linea.strip()
            if not linea or linea.lower().startswith(("id", "user")):
                continue
            partes = [p.strip() for p in linea.replace(",", "\t").replace(";", "\t").split("\t")]
            try:
                fecha = datetime.strptime(partes[1][:19], "%Y-%m-%d %H:%M:%S")
                status = int(partes[2]) if len(partes) > 2 and partes[2].isdigit() else 0
                punch = int(partes[3]) if len(partes) > 3 and partes[3].isdigit() else 0
                registros.append((partes[0], fecha, punch, status))
            except (IndexError, ValueError):
                errores.append(n)
        return registros, errores
