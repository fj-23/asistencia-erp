"""Genera los diagramas del informe (AS-IS, TO-BE y arquitectura) como PNG.

Uso: python3 informe/herramientas/diagramas.py   (desde la carpeta del proyecto)
"""
import os

from PIL import Image, ImageDraw, ImageFont

OUT = "informe/diagramas"
os.makedirs(OUT, exist_ok=True)
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
INK, MUTED = (20, 33, 61), (74, 85, 104)
PAIN, PAIN_B = (252, 236, 226), (214, 130, 90)
GAIN, GAIN_B = (230, 238, 253), (70, 110, 210)
GREY, GREY_B = (238, 240, 244), (160, 168, 182)
NAVY = (20, 33, 61)


def font(size, bold=False):
    return ImageFont.truetype(FB if bold else F, size)


def wrap(d, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        test = (cur + " " + w).strip()
        if d.textlength(test, font=f) <= width:
            cur = test
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def caja(d, x, y, w, h, titulo, texto, fill, borde, tcolor=INK, bcolor=MUTED, num=None):
    d.rounded_rectangle((x, y, x + w, y + h), 18, fill=fill, outline=borde, width=3)
    ty = y + 18
    if num:
        d.text((x + 20, ty), num, font=font(22, True), fill=borde)
        ty += 32
    for ln in wrap(d, titulo, font(28, True), w - 40):
        d.text((x + 20, ty), ln, font=font(28, True), fill=tcolor)
        ty += 36
    ty += 6
    for ln in wrap(d, texto, font(21), w - 40):
        d.text((x + 20, ty), ln, font=font(21), fill=bcolor)
        ty += 29


def flecha(d, x1, y1, x2, y2, color=MUTED, w=5):
    d.line((x1, y1, x2, y2), fill=color, width=w)
    if x2 > x1:
        d.polygon([(x2, y2), (x2 - 18, y2 - 11), (x2 - 18, y2 + 11)], fill=color)
    elif y2 > y1:
        d.polygon([(x2, y2), (x2 - 11, y2 - 18), (x2 + 11, y2 - 18)], fill=color)


def flujo(nombre, titulo, pasos, fill, borde, pie):
    W, H = 2000, 540
    im = Image.new("RGB", (W, H), (251, 251, 248))
    d = ImageDraw.Draw(im)
    d.text((40, 30), titulo, font=font(34, True), fill=INK)
    n = len(pasos)
    gap, bw = 60, (W - 80 - 60 * (n - 1)) // n
    for i, (t, txt, actor) in enumerate(pasos):
        x = 40 + i * (bw + gap)
        d.text((x + 4, 105), actor, font=font(20, True), fill=borde)
        caja(d, x, 140, bw, 240, t, txt, fill, borde, num=f"{i + 1:02d}")
        if i < n - 1:
            flecha(d, x + bw + 6, 260, x + bw + gap - 6, 260)
    for j, ln in enumerate(pie):
        d.text((40, 415 + j * 36), ln, font=font(23), fill=MUTED)
    im.save(f"{OUT}/{nombre}.png")


flujo("asis", "Proceso actual (AS-IS): cinco pasos, cuatro manuales", [
    ("Marca", "El empleado pone la huella en el reloj ZKTeco F19.", "EMPLEADO"),
    ("Descarga", "Al cierre, el analista baja las marcas por USB o software del fabricante.", "ANALISTA"),
    ("Excel", "Copia, ordena y empareja entradas y salidas a criterio.", "ANALISTA"),
    ("Cálculo manual", "Tardanzas, horas extra y ausencias con fórmulas propias.", "ANALISTA"),
    ("Digitación", "Traslada los totales al sistema de pago.", "ANALISTA"),
], PAIN, PAIN_B, [
    "Problemas: ~6 h por quincena · errores de copia y de fórmula · archivos editables sin registro de cambios",
    "· la información solo existe al cierre · el proceso depende de una persona.",
])

flujo("tobe", "Proceso propuesto (TO-BE): la marca entra sola al ERP", [
    ("Marca", "El empleado pone la huella, igual que hoy.", "EMPLEADO"),
    ("Envío automático", "El reloj envía la marca a Odoo por ADMS en ~1,6 s. Respaldo: lectura cada 5 min.", "SISTEMA"),
    ("Calcular", "Un clic aplica la política de jornada al período completo.", "ANALISTA RR. HH."),
    ("Revisar", "Detalle diario, incidencias y reportes; solo se atienden excepciones.", "ANALISTA RR. HH."),
    ("Aprobar", "El administrador aprueba y el período queda bloqueado.", "ADMINISTRADOR"),
], GAIN, GAIN_B, [
    "Mejoras: 0 transferencias manuales · reglas iguales para todos · marcas no editables · historial de cambios",
    "· tardanzas y ausencias visibles el mismo día · segregación entre quien calcula y quien aprueba.",
])

# Arquitectura
W, H = 2000, 1180
im = Image.new("RGB", (W, H), (251, 251, 248))
d = ImageDraw.Draw(im)
d.text((40, 30), "Arquitectura de AsistenciaERP", font=font(34, True), fill=INK)
caja(d, 40, 120, 420, 300, "Reloj ZKTeco F19/ID",
     "Firmware 6.60 · huella, tarjeta o PIN · red local 192.168.40.0/24 · memoria interna de marcas",
     (252, 236, 226), PAIN_B)
caja(d, 40, 500, 420, 200, "Memoria USB",
     "Archivo attlog.dat (contingencia sin red)", GREY, GREY_B)
# servidor
d.rounded_rectangle((640, 110, 1960, 1000), 24, fill=(243, 245, 249), outline=GREY_B, width=3)
d.text((670, 130), "Servidor (prototipo: Docker en equipo local · producción: VPS en la nube)",
       font=font(24, True), fill=MUTED)
caja(d, 680, 190, 600, 250, "Receptor ADMS /iclock/*",
     "Controlador HTTP en Odoo. Valida el número de serie, recibe ATTLOG y OPERLOG, responde latidos.",
     GAIN, GAIN_B)
caja(d, 680, 470, 600, 200, "Sincronizador TCP (pyzk)",
     "Tarea programada cada 5 min y botón Sincronizar. Puerto 4370.", GAIN, GAIN_B)
caja(d, 680, 700, 600, 160, "Asistente de importación",
     "Carga del archivo attlog.dat o CSV.", GAIN, GAIN_B)
caja(d, 1340, 190, 580, 470, "Módulo asistencia_erp (Odoo 17)",
     "Registro único de marcas con deduplicación y zona horaria · política de jornada · pre-nómina "
     "Calcular → Aprobar · roles Analista / Administrador · reportes · integración con hr.attendance "
     "y hr.employee · API XML-RPC.", (226, 231, 240), NAVY)
caja(d, 1340, 700, 580, 160, "PostgreSQL 16",
     "Base de datos · respaldo diario en producción.", GREY, GREY_B)
flecha(d, 460, 230, 680, 290, PAIN_B)
d.text((470, 150), "ADMS (HTTP push)", font=font(20, True), fill=PAIN_B)
flecha(d, 680, 560, 460, 330, GAIN_B)
d.polygon([(460, 330), (482, 334), (470, 352)], fill=GAIN_B)
d.text((470, 470), "TCP 4370 (pull)", font=font(20, True), fill=GAIN_B)
flecha(d, 460, 600, 680, 770, GREY_B)
for y in (315, 570, 780):
    flecha(d, 1280, y, 1340, y if y < 660 else 760, NAVY, 4)
flecha(d, 1630, 660, 1630, 700, NAVY, 4)
d.rounded_rectangle((640, 1040, 1960, 1140), 18, fill=(255, 255, 255), outline=GREY_B, width=2)
d.text((670, 1060), "Usuarios por navegador web: Analista de RR. HH. (calcula) · Administrador (configura y aprueba)",
       font=font(23), fill=INK)
d.text((670, 1095), "Gerencia: reportes de costo e incidencias", font=font(23), fill=MUTED)
im.save(f"{OUT}/arquitectura.png")
print("diagramas listos")
