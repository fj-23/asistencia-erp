{
    "name": "AsistenciaERP - Tiempo y Pre-nómina",
    "summary": "Integra relojes biométricos ZKTeco con Odoo y calcula horas, "
               "tardanzas, horas extra, ausencias y pre-nómina",
    "version": "17.0.1.0.0",
    "category": "Human Resources/Attendances",
    "author": "Francisco Josué Torres García",
    "license": "LGPL-3",
    "depends": ["hr", "hr_attendance"],
    "data": [
        "security/asistencia_security.xml",
        "security/ir.model.access.csv",
        "data/asistencia_data.xml",
        "views/dispositivo_views.xml",
        "views/marca_views.xml",
        "views/politica_views.xml",
        "views/prenomina_views.xml",
        "views/hr_employee_views.xml",
        "wizard/importar_marcas_views.xml",
        "views/menus.xml",
    ],
    "application": True,
    "installable": True,
}
