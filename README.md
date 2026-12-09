# AsistenciaERP — Módulo automatizado de tiempo y pre-nómina para Odoo

Proyecto final · **709 Fundamentos de Administración de TI** · CEUTEC · 2026 Q4
Autor: Francisco Josué Torres García (61221007)

Integra relojes biométricos **ZKTeco** (probado con un **F19/ID**, firmware 6.60) con
**Odoo 17 Community** y calcula automáticamente horas trabajadas, llegadas tardías,
horas extra, ausencias y el monto de la pre-nómina, sin exportar archivos a mano.

## Problema que resuelve

RR. HH. descargaba las marcas del reloj, las pasaba a Excel y calculaba la planilla a mano:
lento, con errores y sin pista de auditoría. AsistenciaERP lleva las marcas directo al ERP y
aplica las reglas de negocio de forma consistente.

## Funcionalidades

| Área | Qué hace |
|---|---|
| **Integración en tiempo real (ADMS / push)** | El reloj envía cada marca por HTTP a `/iclock/cdata` en el momento en que ocurre. Solo se aceptan relojes registrados por número de serie. |
| **Lectura TCP (pull)** | Respaldo: Odoo consulta el reloj por el puerto 4370 cada 5 minutos (tarea programada) o con el botón *Sincronizar*. |
| **Importación USB** | Contingencia: carga el archivo `attlog.dat` que el reloj exporta a una memoria. |
| **Marcas inmutables** | Las marcas no se pueden editar ni borrar (control de auditoría, COSO). Las tres vías eliminan duplicados. |
| **Reglas de jornada** | Horario, tolerancia, almuerzo, horas de jornada, recargo de horas extra (25 %) y días laborales configurables. |
| **Pre-nómina** | Por período: *Calcular → Aprobar*. Resumen por empleado, detalle diario y montos. Un período aprobado queda bloqueado. |
| **Integración nativa** | Cada día completo se refleja en el módulo estándar *Asistencias* (`hr.attendance`). |
| **Reportes** | Gráficos y tablas dinámicas de costo, incidencias y sincronizaciones. |
| **Roles** | *Asistente de RR. HH.* (consulta y calcula), *RR. HH.* (aprueba y reabre) y *Administrador* (único que configura, siempre con la referencia de una instrucción de RR. HH.). |
| **Reglas de pago** | Tres niveles de hora extra por franja horaria (1,25 / 1,50 / 1,75), día de descanso x2, feriados (calendario de Honduras precargado) x2. Todo configurable. |

## Arquitectura

```
 ┌──────────────┐  ADMS (HTTP push, tiempo real)   ┌───────────────────────────┐
 │ ZKTeco F19   │ ───────────────────────────────▶ │ Odoo 17 + asistencia_erp  │
 │ 192.168.x.x  │ ◀─────────────────────────────── │  (contenedor Docker)      │
 └──────────────┘  TCP 4370 (pull, cada 5 min)     └─────────────┬─────────────┘
        │ USB (attlog.dat, contingencia)                          │
        └──────────────────────────────────────────▶  PostgreSQL 16 (contenedor)
```

## Puesta en marcha

Requisitos: Docker Desktop (o Docker Engine) con Docker Compose.

```bash
docker compose build
docker compose up -d db
docker compose run --rm odoo odoo -d asistencia -i asistencia_erp --without-demo=all --load-language=es_419 --stop-after-init
docker compose up -d odoo
docker compose exec odoo python3 /mnt/scripts/cargar_demo.py     # datos de demostración
```

Abrir **http://localhost:8069**

| Usuario | Contraseña | Rol |
|---|---|---|
| `admin` | `admin` | Administrador |
| `jefa.rrhh` | `Demo2026!` | RR. HH. (jefatura) |
| `asistente.rrhh` | `Demo2026!` | Asistente de RR. HH. |
| `rrhh.demo` | `Demo2026!` | Asistente de RR. HH. (usuario de prueba para revisión) |

> Credenciales solo para el prototipo local. En producción se cambian y se habilita HTTPS.

### Conectar un reloj ZKTeco

1. *AsistenciaERP → Configuración → Relojes biométricos*: IP y puerto (4370) → **Probar conexión**.
2. **Importar usuarios del reloj** y **Sincronizar marcas**.
3. Para tiempo real, marcar **Recibir por ADMS** y en el reloj
   *Menú → Comm. → Config. servidor nube*: dirección = IP del servidor, puerto = 8069.

## Estructura

```
addons/asistencia_erp/
├── controllers/adms.py      receptor ADMS (push)
├── models/                  dispositivo, marca, política, pre-nómina, empleado
├── views/                   pantallas XML (listas, formularios, gráficos, menús)
├── security/                grupos y permisos
├── wizard/                  importación de archivo USB
└── data/                    política por defecto y tarea programada
scripts/                     prueba del reloj, datos simulados, carga demo, verificación
evidencias/                  bitácoras de instalación y resultados de pruebas
BITACORA.md                  registro de decisiones y avances del proyecto
```

## Pruebas

- `scripts/verificar_calculo.py` recalcula la pre-nómina de forma independiente desde el
  archivo de marcas y la compara con Odoo → **6/6 empleados coinciden**
  (`evidencias/prueba_verificacion_calculo.txt`).
- Conexión con el F19 real: 5 usuarios y 87 marcas en 0.3 s, sin duplicados al repetir
  (`evidencias/prueba_f19_conexion_anonimizada.txt`).
- Detalle de todas las pruebas en [BITACORA.md](BITACORA.md).

## Uso de inteligencia artificial

Desarrollado con apoyo de Claude (Anthropic) como asistente de programación y redacción,
conforme a la sección 7.1 de los lineamientos del curso. El autor revisó, probó y es
responsable de todo el contenido.

## Licencia

LGPL-3.0 (igual que Odoo Community).
