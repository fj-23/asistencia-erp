"""Carga datos de demostración en Odoo vía API externa XML-RPC.

Uso (dentro del contenedor):  python3 /mnt/scripts/cargar_demo.py
Crea: departamento, 6 empleados ficticios, reloj F19, usuario de prueba para el docente,
importa marcas simuladas y calcula la pre-nómina de la 1ª quincena de diciembre 2026.
"""
import base64
import xmlrpc.client

URL, DB, USER, PWD = "http://localhost:8069", "asistencia", "admin", "admin"

common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
uid = common.authenticate(DB, USER, PWD, {})
m = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object", allow_none=True)


def call(model, method, *args, **kw):
    return m.execute_kw(DB, uid, PWD, model, method, list(args), kw)


def buscar_o_crear(model, dominio, vals):
    ids = call(model, "search", dominio, limit=1)
    return ids[0] if ids else call(model, "create", vals)


dep = buscar_o_crear("hr.department", [("name", "=", "Operaciones")], {"name": "Operaciones"})
EMPLEADOS = [
    ("101", "Ana Martínez", "Supervisora", 95.0),
    ("102", "Carlos Mejía", "Bodeguero", 62.5),
    ("103", "Lucía Paz", "Técnica de mantenimiento", 75.0),
    ("104", "Jorge Rivera", "Auxiliar de despacho", 58.0),
    ("105", "María Fernanda López", "Recepcionista", 60.0),
    ("106", "Daniel Ortiz", "Motorista", 64.0),
]
for zk_id, nombre, puesto, salario in EMPLEADOS:
    buscar_o_crear("hr.employee", [("zk_user_id", "=", zk_id)], {
        "name": nombre, "job_title": puesto, "department_id": dep,
        "zk_user_id": zk_id, "salario_hora": salario})

reloj = buscar_o_crear("asistencia.dispositivo", [("name", "=", "Reloj ZKTeco F19 - Recepción")],
                       {"name": "Reloj ZKTeco F19 - Recepción", "ip": "192.168.1.201"})

with open("/mnt/scripts/attlog_simulado.dat", "rb") as f:
    wiz = call("asistencia.importar.wizard", "create", {
        "archivo": base64.b64encode(f.read()).decode(), "nombre_archivo": "attlog.dat",
        "dispositivo_id": reloj})
res = call("asistencia.importar.wizard", "action_importar", [wiz])
print("Importación:", res["params"]["message"])

periodo = buscar_o_crear("asistencia.prenomina", [("name", "=", "1ª quincena diciembre 2026")], {
    "name": "1ª quincena diciembre 2026", "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-15"})
call("asistencia.prenomina", "action_calcular", [periodo])
p = call("asistencia.prenomina", "read", [periodo],
         ["total_pagar", "total_tardanzas", "total_ausencias", "total_horas_extra"])[0]
print("Pre-nómina:", p)

# Usuario de prueba para la revisión del docente (rol Analista de RRHH)
grupo = call("ir.model.data", "check_object_reference", "asistencia_erp",
             "group_asistencia_usuario")[1]
grupo_emp = call("ir.model.data", "check_object_reference", "base", "group_user")[1]
if not call("res.users", "search", [("login", "=", "rrhh.demo")]):
    call("res.users", "create", {"name": "Analista RRHH (demo)", "login": "rrhh.demo",
                                 "password": "Demo2026!",
                                 "groups_id": [(6, 0, [grupo, grupo_emp])]})
print("Usuario de prueba: rrhh.demo / Demo2026!")
