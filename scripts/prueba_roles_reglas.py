"""Pruebas de roles (Administrador, RR. HH., Asistente) y de reglas de feriado.
Se ejecuta dentro del contenedor de Odoo:  python3 /mnt/scripts/prueba_roles_reglas.py"""
import xmlrpc.client

URL, DB = "http://localhost:8069", "asistencia"
common = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/common")
obj = xmlrpc.client.ServerProxy(f"{URL}/xmlrpc/2/object")


def sesion(login, pwd):
    uid = common.authenticate(DB, login, pwd, {})
    return lambda m, f, *a, **k: obj.execute_kw(DB, uid, pwd, m, f, list(a), k)


admin = sesion("admin", "admin")
jefa = sesion("jefa.rrhh", "Demo2026!")
asis = sesion("asistente.rrhh", "Demo2026!")
resultados = []


def prueba(n, desc, fn, debe_fallar):
    try:
        fn()
        ok, obtenido = not debe_fallar, "Permitido"
    except xmlrpc.client.Fault as e:
        ok = debe_fallar
        obtenido = "Bloqueado: " + e.faultString.strip().splitlines()[-1][:90]
    resultados.append(ok)
    print(f"{n:<4}{'OK ' if ok else 'FALLA'}  {desc:<62} -> {obtenido}")


pol = admin("asistencia.politica", "search", [], limit=1)
per = admin("asistencia.prenomina", "search", [("name", "=", "1ª quincena diciembre 2026")])
jefa_id = admin("res.users", "search", [("login", "=", "jefa.rrhh")])[0]

print("Roles\n-----")
prueba("R1", "Asistente calcula la pre-nómina",
       lambda: asis("asistencia.prenomina", "action_calcular", per), False)
prueba("R2", "Asistente intenta aprobar la pre-nómina",
       lambda: asis("asistencia.prenomina", "action_aprobar", per), True)
prueba("R3", "Asistente intenta cambiar el factor de hora extra",
       lambda: asis("asistencia.politica", "write", pol, {"factor_extra": 1.5,
                    "instruccion_rrhh": "X", "autorizado_por_id": jefa_id}), True)
prueba("R4", "RR. HH. consulta la política vigente",
       lambda: jefa("asistencia.politica", "read", pol, ["factor_extra"]), False)
prueba("R5", "RR. HH. intenta cambiar la política directamente",
       lambda: jefa("asistencia.politica", "write", pol, {"factor_extra": 1.5,
                    "instruccion_rrhh": "X", "autorizado_por_id": jefa_id}), True)
prueba("R6", "RR. HH. intenta crear un feriado",
       lambda: jefa("asistencia.feriado", "create", {"name": "X", "fecha": "2026-12-31"}), True)
prueba("R7", "Admin cambia la política SIN instrucción de RR. HH.",
       lambda: admin("asistencia.politica", "write", pol, {"tolerancia_min": 15}), True)
prueba("R8", "Admin cambia la política CON instrucción de RR. HH.",
       lambda: admin("asistencia.politica", "write", pol, {
           "tolerancia_min": 10, "instruccion_rrhh": "Memo RRHH-2026-014 (prueba)",
           "autorizado_por_id": jefa_id}), False)
prueba("R9", "RR. HH. aprueba la pre-nómina",
       lambda: jefa("asistencia.prenomina", "action_aprobar", per), False)
prueba("R10", "Asistente intenta reabrir la pre-nómina aprobada",
       lambda: asis("asistencia.prenomina", "action_borrador", per), True)
prueba("R11", "RR. HH. reabre la pre-nómina",
       lambda: jefa("asistencia.prenomina", "action_borrador", per), False)

print("\nFeriados (período temporal, se elimina al final)\n------------------------------------------------")
fer = admin("asistencia.feriado", "create", {"name": "Feriado de prueba", "fecha": "2026-12-08"})
tmp = admin("asistencia.prenomina", "create", {"name": "PRUEBA feriado", "fecha_inicio": "2026-12-08",
                                               "fecha_fin": "2026-12-08"})
emps = admin("hr.employee", "search", [("zk_user_id", "in", [str(i) for i in range(101, 107)])])
admin("asistencia.prenomina", "write", [tmp], {"employee_ids": [(6, 0, emps)]})
admin("asistencia.prenomina", "action_calcular", [tmp])
dias = admin("asistencia.dia", "search_read", [("prenomina_id", "=", tmp)],
             fields=["employee_id", "estado", "horas_trabajadas", "horas_feriado", "horas_normales"])
for d in dias:
    print(f"     {d['employee_id'][1]:<22} {d['estado']:<18} trabajadas {d['horas_trabajadas']:>5}"
          f"  en feriado {d['horas_feriado']:>5}  normales pagadas {d['horas_normales']:>4}")
aus = sum(1 for d in dias if d["estado"] == "ausente")
trab = all(d["estado"] in ("feriado", "feriado_trabajado", "incompleta") for d in dias)
resultados.append(aus == 0 and trab)
print(f"F1  {'OK ' if aus == 0 and trab else 'FALLA'}  Feriado: nadie queda ausente y lo trabajado va con factor feriado")
admin("asistencia.prenomina", "unlink", [tmp])
admin("asistencia.feriado", "unlink", [fer])

admin("asistencia.prenomina", "action_calcular", per)  # deja el período demo en "Calculado"
print(f"\nRESULTADO: {sum(resultados)} de {len(resultados)} pruebas correctas")
