"""Toma capturas reales del prototipo con un navegador Chromium automatizado (Playwright).

Se ejecuta en el contenedor 'capturas' (ver docker-compose.capturas.yml).
El número de serie del reloj se enmascara en pantalla (no se guarda) antes de capturar.
"""
from playwright.sync_api import sync_playwright

BASE = "http://odoo:8069"
OUT = "/out"


def esperar(page, ms=1800):
    page.wait_for_load_state("networkidle")
    page.wait_for_timeout(ms)


def ir(page, fragmento, selector=".o_action_manager .o_view_controller"):
    page.goto(f"{BASE}/web#{fragmento}")
    page.wait_for_selector(selector, timeout=30000)
    esperar(page)


def foto(page, nombre):
    page.screenshot(path=f"{OUT}/{nombre}.png")
    print("captura", nombre)


def enmascarar_serie(page):
    page.evaluate("""() => {
        document.querySelectorAll('div[name=numero_serie] input, div[name=numero_serie] span')
            .forEach(e => { if (e.tagName === 'INPUT') e.value = 'CQSD2313XXXXX';
                            else e.textContent = 'CQSD2313XXXXX'; });
    }""")


with sync_playwright() as p:
    nav = p.chromium.launch()
    page = nav.new_page(viewport={"width": 1600, "height": 900}, locale="es-HN",
                        timezone_id="America/Tegucigalpa")
    page.goto(f"{BASE}/web/login")
    page.fill("input[name=login]", "admin")
    page.fill("input[name=password]", "admin")
    page.click("button[type=submit]")
    page.wait_for_selector(".o_main_navbar", timeout=60000)
    esperar(page)

    # 01 Menú de aplicaciones
    page.click(".o_navbar_apps_menu button")
    page.wait_for_selector(".o-dropdown--menu .o_app, .o-dropdown--menu a", timeout=15000)
    esperar(page, 800)
    foto(page, "01_menu_aplicaciones")
    page.keyboard.press("Escape")

    # 02 Reloj biométrico (datos reales del F19)
    ir(page, "action=asistencia_erp.action_asistencia_dispositivo&id=1&view_type=form", ".o_form_view")
    enmascarar_serie(page)
    foto(page, "02_reloj_biometrico")

    # 03 Historial de sincronizaciones
    ir(page, "action=asistencia_erp.action_sync_log")
    foto(page, "03_historial_sincronizacion")

    # 04 Marcas (solo las simuladas, para no mostrar datos de personas reales)
    ir(page, "action=asistencia_erp.action_asistencia_marca")
    page.click(".o_searchview_dropdown_toggler, .o_searchview .o_dropdown_toggler", timeout=5000)
    page.click("span.o_menu_item:has-text('Desde archivo'), .o_menu_item:has-text('Desde archivo')")
    esperar(page, 1000)
    page.keyboard.press("Escape")
    page.mouse.click(1500, 850)
    esperar(page, 600)
    foto(page, "04_marcas_inmutables")

    # 05 Política de jornada
    ir(page, "action=asistencia_erp.action_asistencia_politica&id=1&view_type=form", ".o_form_view")
    foto(page, "05_politica_jornada")

    # 06-07 Pre-nómina (resumen y detalle)
    ir(page, "action=asistencia_erp.action_asistencia_prenomina&id=1&view_type=form", ".o_form_view")
    page.add_style_tag(content=".o-mail-Form-chatter{display:none!important}"
                               ".o_form_sheet_bg{max-width:100%!important}")
    esperar(page, 800)
    foto(page, "06_prenomina_resumen")
    page.click("a[role=tab]:has-text('Detalle diario')")
    esperar(page, 1000)
    foto(page, "07_prenomina_detalle_diario")

    # 08 Lista de períodos
    ir(page, "action=asistencia_erp.action_asistencia_prenomina")
    foto(page, "08_periodos_prenomina")

    # 09 Análisis de costo (gráfico)
    ir(page, "action=asistencia_erp.action_linea_analisis")
    foto(page, "09_analisis_costo")

    # 10 Incidencias (tabla dinámica)
    ir(page, "action=asistencia_erp.action_dia_analisis&view_type=pivot")
    foto(page, "10_incidencias_pivot")

    # 11 Incidencias (gráfico)
    ir(page, "action=asistencia_erp.action_dia_analisis&view_type=graph")
    foto(page, "11_incidencias_grafico")

    # 12 Ficha del empleado (pestaña de asistencia)
    ir(page, "action=hr.open_view_employee_list_my&id=2&view_type=form", ".o_form_view")
    page.click("a[role=tab]:has-text('Asistencia y pre-nómina')")
    esperar(page, 800)
    foto(page, "12_empleado_asistencia")

    # 13 Integración con Asistencias nativo de Odoo
    ir(page, "action=hr_attendance.hr_attendance_action&view_type=list")
    foto(page, "13_asistencias_odoo_nativo")

    # 14 Importación USB (contingencia)
    ir(page, "action=asistencia_erp.action_importar_wizard", ".modal-dialog")
    foto(page, "14_importar_usb")

    # 15 Pre-nómina con su historial de auditoría (chatter)
    page.reload()
    ir(page, "action=asistencia_erp.action_asistencia_prenomina&id=1&view_type=form", ".o_form_view")
    foto(page, "15_prenomina_auditoria")

    nav.close()
