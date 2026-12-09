"""Genera marcas simuladas en el formato 'attlog.dat' que exporta un reloj ZKTeco.

Escenario: 6 empleados, 1ª quincena de diciembre 2026 (01 al 15), jornada 08:00-17:00.
Cada empleado tiene un perfil de comportamiento para que aparezcan todos los casos:
puntual, tardanzas, horas extra, ausencias y marcas olvidadas.
"""
import random
import sys
from datetime import date, datetime, timedelta

random.seed(2026)  # resultados reproducibles

PERFILES = {
    # id: (prob_tarde, prob_extra, prob_ausente, prob_olvido)
    "101": (0.05, 0.10, 0.00, 0.00),  # puntual
    "102": (0.45, 0.05, 0.05, 0.00),  # llega tarde seguido
    "103": (0.10, 0.60, 0.00, 0.00),  # hace muchas horas extra
    "104": (0.10, 0.10, 0.25, 0.00),  # ausentismo alto
    "105": (0.15, 0.20, 0.05, 0.15),  # olvida marcar la salida
    "106": (0.10, 0.30, 0.05, 0.05),  # promedio
}

inicio, fin = date(2026, 12, 1), date(2026, 12, 15)
lineas = []
d = inicio
while d <= fin:
    laboral = d.weekday() < 5
    for uid, (p_tarde, p_extra, p_aus, p_olv) in PERFILES.items():
        if not laboral:
            if uid == "103" and d.weekday() == 5:  # trabaja sábado medio día
                e = datetime(d.year, d.month, d.day, 8, random.randint(0, 10))
                lineas += [(uid, e), (uid, e.replace(hour=12, minute=random.randint(0, 30)))]
            continue
        if random.random() < p_aus:
            continue
        minuto = random.randint(12, 45) if random.random() < p_tarde else random.randint(-15, 8)
        entrada = datetime(d.year, d.month, d.day, 8, 0) + timedelta(minutes=minuto)
        extra = random.randint(60, 150) if random.random() < p_extra else random.randint(0, 15)
        salida = datetime(d.year, d.month, d.day, 17, 0) + timedelta(minutes=extra)
        lineas.append((uid, entrada))
        if random.random() >= p_olv:
            lineas.append((uid, salida))
    d += timedelta(days=1)

lineas.sort(key=lambda x: x[1])
salida_txt = "\n".join(f"{uid:>9}\t{ts:%Y-%m-%d %H:%M:%S}\t1\t0\t1\t0" for uid, ts in lineas)
destino = sys.argv[1] if len(sys.argv) > 1 else "attlog_simulado.dat"
with open(destino, "w") as f:
    f.write(salida_txt + "\n")
print(f"{len(lineas)} marcas escritas en {destino}")
