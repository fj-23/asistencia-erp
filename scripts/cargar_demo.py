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
    "name": "1ª quincena diciembre 2026", "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-12"})
# El escenario simulado incluye solo a los 6 empleados ficticios (IDs 101-106), no a los
# usuarios reales que el reloj F19 haya enviado.
demo_emps = call("hr.employee", "search", [("zk_user_id", "in", [str(i) for i in range(101, 107)])])
call("asistencia.prenomina", "write", [periodo], {"employee_ids": [(6, 0, demo_emps)]})
call("asistencia.prenomina", "action_calcular", [periodo])
p = call("asistencia.prenomina", "read", [periodo],
         ["total_pagar", "total_tardanzas", "total_ausencias", "total_horas_extra"])[0]
print("Pre-nómina:", p)

# Usuarios de demostración, uno por rol (contraseña Demo2026!):
#   jefa.rrhh      -> RR. HH. (jefatura): calcula, aprueba y reabre; consulta reglas
#   asistente.rrhh -> Asistente de RR. HH.: importa marcas y calcula
#   rrhh.demo      -> Asistente de RR. HH. (usuario de prueba para el docente)
#   admin          -> Administrador: único que configura relojes, políticas y feriados
grupo_emp = call("ir.model.data", "check_object_reference", "base", "group_user")[1]
USUARIOS = [("jefa.rrhh", "Jefa de RR. HH. (demo)", "group_asistencia_rrhh"),
            ("asistente.rrhh", "Asistente de RR. HH. (demo)", "group_asistencia_usuario"),
            ("rrhh.demo", "Usuario de prueba RR. HH. (demo)", "group_asistencia_usuario")]
for login, nombre, xmlid in USUARIOS:
    grupo = call("ir.model.data", "check_object_reference", "asistencia_erp", xmlid)[1]
    vals = {"name": nombre, "groups_id": [(6, 0, [grupo, grupo_emp])], "tz": "America/Tegucigalpa",
            "email": f"{login}@demo.invalid"}
    ids = call("res.users", "search", [("login", "=", login)])
    if ids:
        call("res.users", "write", ids, vals)
    else:
        call("res.users", "create", dict(vals, login=login, password="Demo2026!", lang="es_419"))
    print(f"Usuario {login} / Demo2026!  ({nombre})")
