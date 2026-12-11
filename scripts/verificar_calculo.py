"""Verificación independiente: recalcula la pre-nómina desde el archivo attlog con las
mismas reglas (niveles de hora extra por franja, día de descanso x2) y la compara con lo que calculó Odoo (vía XML-RPC). Evidencia de pruebas."""
import xmlrpc.client
from collections import defaultdict
from datetime import date, datetime, timedelta

SAL = {"101": 95.0, "102": 62.5, "103": 75.0, "104": 58.0, "105": 60.0, "106": 64.0}
marcas = defaultdict(list)
for l in open("/mnt/scripts/attlog_simulado.dat"):
    uid, ts = l.split("\t")[:2]
    t = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
    marcas[(uid.strip(), t.date())].append(t)

esperado = {}
for uid in SAL:
    r = dict(tarde=0, aus=0, inc=0, hn=0.0, he=0.0, eq=0.0)
    d = date(2026, 12, 1)
    while d <= date(2026, 12, 12):
        lab = d.weekday() < 5
        ms = sorted(marcas.get((uid, d), []))
        if not ms:
            r["aus"] += lab
        elif len(ms) == 1:
            r["inc"] += 1
        else:
            h = (ms[-1] - ms[0]).total_seconds() / 3600
            h = round(h - 1 if h > 5 else h, 2)
            if not lab:
                r["he"] += h
                r["eq"] += h * 2.0          # día de descanso: pago doble
            else:
                llegada = ms[0].hour + ms[0].minute / 60
                r["tarde"] += llegada > 8 + 10 / 60
                r["hn"] += min(h, 8)
                ext = round(max(h - 8, 0), 2)
                r["he"] += ext
                # las horas extra son las últimas: se reparten por franja horaria
                fin = ms[-1].hour + ms[-1].minute / 60 + ms[-1].second / 3600
                ini = fin - ext
                for desde, hasta, f in ((0, 19, 1.25), (19, 22, 1.50), (22, 48, 1.75)):
                    r["eq"] += max(0, min(fin, hasta) - max(ini, desde)) * f
        d += timedelta(days=1)
    r["total"] = round(r["hn"] * SAL[uid], 2) + round(r["eq"] * SAL[uid], 2)
    esperado[uid] = r

c = xmlrpc.client.ServerProxy("http://localhost:8069/xmlrpc/2/common")
uid_ = c.authenticate("asistencia", "admin", "admin", {})
o = xmlrpc.client.ServerProxy("http://localhost:8069/xmlrpc/2/object")
lineas = o.execute_kw("asistencia", uid_, "admin", "asistencia.prenomina.linea", "search_read",
                      [[("prenomina_id.name", "=", "1ª quincena diciembre 2026")]],
                      {"fields": ["employee_id", "tardanzas", "ausencias", "incompletas",
                                  "horas_normales", "horas_extra", "total"]})
emps = {e["id"]: e["zk_user_id"] for e in o.execute_kw(
    "asistencia", uid_, "admin", "hr.employee", "search_read", [[]], {"fields": ["zk_user_id"]})}
print(f"{'Empleado':<22}{'Tard':>5}{'Aus':>5}{'Inc':>5}{'H.norm':>8}{'H.ext':>7}{'Total L':>11}  Verificación")
ok_total = True
for l in lineas:
    e = esperado[emps[l["employee_id"][0]]]
    ok = (l["tardanzas"] == e["tarde"] and l["ausencias"] == e["aus"] and l["incompletas"] == e["inc"]
          and abs(l["horas_normales"] - e["hn"]) < 0.02 and abs(l["horas_extra"] - e["he"]) < 0.02
          and abs(l["total"] - e["total"]) < 0.05)
    ok_total &= ok
    print(f"{l['employee_id'][1][:21]:<22}{l['tardanzas']:>5}{l['ausencias']:>5}{l['incompletas']:>5}"
          f"{l['horas_normales']:>8.2f}{l['horas_extra']:>7.2f}{l['total']:>11,.2f}  "
          f"{'OK' if ok else 'DIFERENCIA: esperado ' + str(e)}")
print("\nRESULTADO:", "Todos los cálculos coinciden" if ok_total else "HAY DIFERENCIAS")
