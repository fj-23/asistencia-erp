# Bitácora del proyecto AsistenciaERP

> Registro cronológico de decisiones, avances y aprendizajes. Sirve para ponerte al día,
> para preparar la defensa y como **evidencia** para los anexos del informe
> (el PDF pide "documenten mientras construyen").

**Entrega:** miércoles 9 de diciembre de 2026, 23:59 (intentos ilimitados: subir versión segura ~20:00).

---

## Mapa rápido del proyecto

```
Proyecto Fundamentos/
├── BITACORA.md              ← este archivo
├── docker-compose.yml       ← levanta Odoo 17 + PostgreSQL con un solo comando
├── Dockerfile               ← imagen de Odoo + librería pyzk (habla con el reloj)
├── config/odoo.conf         ← configuración del servidor Odoo
├── addons/asistencia_erp/   ← NUESTRO MÓDULO (Python + XML)
├── scripts/
│   ├── prueba_f19.py        ← prueba el reloj SIN Odoo (primer test del hardware)
│   ├── generar_marcas.py    ← crea marcas simuladas (formato real del reloj)
│   └── cargar_demo.py       ← llena Odoo con datos de prueba vía API XML-RPC
├── evidencias/              ← capturas, archivos de prueba, video
└── informe/                 ← informe técnico (borrador)
```

## Glosario (para la defensa)

| Término | Qué significa aquí |
|---|---|
| **Odoo** | ERP de código abierto. Usamos la edición *Community* (gratuita, versión 17). |
| **Módulo / addon** | Paquete que agrega funciones a Odoo. El nuestro es `asistencia_erp`. |
| **Modelo** | Una "tabla" de negocio definida en Python. Odoo crea la tabla en PostgreSQL. |
| **Vista** | Pantalla definida en XML (lista, formulario, gráfico, pivote). |
| **pyzk** | Librería Python que implementa el protocolo propietario de ZKTeco (puerto 4370). |
| **Marca** | Un registro del reloj: "empleado X puso la huella a tal hora". |
| **Pre-nómina** | Cálculo previo a la planilla: horas, extras, tardanzas, ausencias y monto. |
| **Docker** | Corre Odoo y la base de datos en "contenedores" aislados, igual en cualquier PC. |
| **XML-RPC** | API externa de Odoo: permite que otro programa cree/lea datos en Odoo. |
| **Cron** | Tarea programada. La nuestra sincroniza los relojes cada 5 minutos. |

---

## Entradas

### 2026-12-08 · 18:30 — Evaluación de viabilidad y decisión de alcance

**Decisión:** NO pivotar. Se mantiene el proyecto, pero se ajusta el alcance a un MVP.

Por qué es viable:
- El ZKTeco F19 se comunica por TCP/IP en el puerto 4370 con un protocolo que la librería
  `pyzk` ya implementa (leer usuarios, leer marcas, hora del equipo).
- Odoo Community trae los módulos de Empleados y Asistencias; solo hay que agregar la
  integración y las reglas de negocio.

**Tres ajustes respecto a la propuesta original** (se justifican en el informe, sección Diseño):

1. **Odoo local (Docker) en lugar de Odoo en la nube** para el prototipo.
   - Odoo Online gratuito no permite instalar módulos propios.
   - Un servidor en la nube no puede "ver" un reloj que está en la red local de la oficina.
   - En el informe, la arquitectura de *producción* propuesta sí es nube (VPS u Odoo.sh)
     con un agente local o VPN hacia el reloj.
2. **Lectura periódica ("pull") en lugar de webhooks.** El F19 no envía webhooks; Odoo le
   pregunta cada 5 minutos (tarea programada) o al presionar "Sincronizar".
   El efecto para el usuario es el mismo: los datos llegan solos, sin intervención manual.
3. **"Pre-nómina" en lugar de nómina completa.** El módulo oficial de Nómina de Odoo es
   solo de la edición Enterprise (de pago). Nuestro módulo calcula todo lo que la nómina
   necesita (horas normales, extras, tardanzas, ausencias, montos) y lo deja aprobado y
   exportable.

**Plan B (contingencia):** si el reloj no responde por red, el F19 puede descargar el archivo
`attlog.dat` a una USB. El módulo también importa ese archivo. La demo no depende del hardware.

### 2026-12-08 · 18:45 — Entorno: Docker Desktop

- Docker Desktop ya estaba instalado en Windows, pero no arrancaba.
- **Causa encontrada en el log** (`AppData\Local\Docker\log\host\com.docker.backend.exe.log`):
  archivos de conexión (*sockets*) viejos de septiembre que Docker no podía reemplazar
  (`sailor-ingest.sock`, `docker-secrets-engine\engine.sock`).
- **Solución:** cerrar Docker, borrar esos archivos (Docker los vuelve a crear) y reiniciar.
- 💡 Aprendizaje para el informe (riesgos/continuidad): documentar procedimientos de
  recuperación del servidor, no solo del sistema.

### 2026-12-08 · 19:00 — Módulo `asistencia_erp` escrito

**Arquitectura del módulo** (cada modelo es una tabla en PostgreSQL):

| Modelo | Archivo | Para qué sirve |
|---|---|---|
| `asistencia.dispositivo` | `models/dispositivo.py` | Datos del reloj (IP, puerto, clave). Botones **Probar conexión**, **Sincronizar**, **Importar usuarios**. |
| `asistencia.sync.log` | `models/dispositivo.py` | Historial de cada sincronización: cuándo, quién, cuántas marcas, si falló. Es la **pista de auditoría**. |
| `asistencia.marca` | `models/marca.py` | Marca cruda del reloj. **No se puede editar ni borrar** (control COSO: evita alteraciones). |
| `asistencia.politica` | `models/politica.py` | Reglas: horario 08:00–17:00, tolerancia 10 min, jornada 8 h, almuerzo 1 h, recargo extra 25 %, días laborales. |
| `asistencia.prenomina` | `models/prenomina.py` | Período de pago (ej. 1ª quincena). Botones **Calcular → Aprobar**. Una vez aprobado, no se puede recalcular. |
| `asistencia.prenomina.linea` | `models/prenomina.py` | Resumen por empleado: días, ausencias, tardanzas, horas, montos. |
| `asistencia.dia` | `models/prenomina.py` | Detalle diario por empleado con su estado (puntual, tardanza, ausencia...). |
| `hr.employee` (extendido) | `models/hr_employee.py` | Se agregan: ID en el reloj, salario por hora, política. |

**Cómo se calcula un día** (`_evaluar_dia` en `prenomina.py`):
1. Se toman todas las marcas del empleado en ese día; la primera es la **entrada** y la última la **salida**.
2. Sin marcas en un día laboral → **Ausencia**. Una sola marca → **Marca incompleta** (olvidó marcar).
3. Horas trabajadas = salida − entrada − 1 h de almuerzo (si estuvo más de 5 h).
4. Si llegó después de 08:10 (08:00 + 10 min de tolerancia) → **Llegada tardía**; los
   minutos se cuentan desde las 08:00.
5. Horas normales = hasta 8 h; lo que exceda son **horas extra**.
6. En sábado/domingo, todo lo trabajado se paga como extra.
7. Monto = horas normales × salario/hora + horas extra × salario/hora × 1.25.

**Integración con Odoo nativo:** cada día completo crea también un registro en el módulo
estándar *Asistencias* (`hr.attendance`), así el resto del ERP ve los datos.

**Roles (control de acceso):**
- *Analista de RRHH*: consulta marcas, importa archivos, calcula pre-nómina.
- *Administrador*: además configura relojes y políticas, y **aprueba** la planilla.

**Zona horaria:** el reloj guarda hora local (Honduras, UTC−6); Odoo guarda todo en UTC.
El módulo convierte al guardar. Sin esto, todas las tardanzas saldrían corridas 6 horas.

### 2026-12-08 · 19:10 — Datos de prueba

`scripts/generar_marcas.py` genera 124 marcas de la 1ª quincena de diciembre para 6
empleados ficticios, cada uno con un "perfil" para que aparezcan todos los casos:

| ID reloj | Empleado (ficticio) | Perfil |
|---|---|---|
| 101 | Ana Martínez | Puntual |
| 102 | Carlos Mejía | Llega tarde seguido |
| 103 | Lucía Paz | Muchas horas extra, trabaja sábados |
| 104 | Jorge Rivera | Ausentismo alto |
| 105 | María Fernanda López | Olvida marcar la salida |
| 106 | Daniel Ortiz | Promedio |

El archivo tiene **el mismo formato** que el `attlog.dat` real del F19, así se prueba la
importación por USB.

### 2026-12-08 · 19:10 — Docker: integración con WSL

- Para que Docker lea los archivos del proyecto (que viven en Ubuntu/WSL) hay que activar
  *Settings → Resources → WSL Integration → Ubuntu*. Se activó editando
  `AppData\Roaming\Docker\settings-store.json` (respaldo en `settings-store.json.bak-claude`).
- Se creó `scripts/reiniciar_docker.sh`: cierra Docker, limpia los sockets viejos y lo
  vuelve a abrir. **Úsalo siempre que Docker no arranque.**
- Por ahora los comandos usan `docker.exe` (el de Windows). `docker` (el de Linux) pide
  permisos de grupo; se arregla con `sudo usermod -aG docker $USER` y reabrir la terminal.

### 2026-12-08 · 19:15 — ✅ Prototipo funcionando de punta a punta

1. Imagen `asistencia-odoo:17` construida (Odoo 17 + pyzk 0.9).
2. Base de datos `asistencia` creada; módulo instalado **sin errores** en español (es_419).
3. `scripts/cargar_demo.py` (vía **API XML-RPC**, la "interfaz de programación" de la propuesta):
   - 124 marcas importadas desde el archivo simulado (prueba del Plan B / USB).
   - Pre-nómina "1ª quincena diciembre 2026" calculada:
     **10 tardanzas, 5 ausencias, 34.19 h extra, total L 35,912.55**.
   - 61 registros creados en el módulo nativo *Asistencias* de Odoo.

**Pruebas realizadas (evidencia para la sección 7 del informe):**

| # | Prueba | Resultado |
|---|---|---|
| P1 | Instalación del módulo en base limpia | ✅ Sin errores (`evidencias/instalacion.log`) |
| P2 | Importación de archivo attlog (124 marcas) | ✅ 124/124 |
| P3 | Re-importar el mismo archivo no duplica | ✅ (restricción única en BD) |
| P4 | Cálculo verificado contra recálculo independiente | ✅ 6/6 empleados coinciden (`evidencias/prueba_verificacion_calculo.txt`) |
| P5 | Rol Analista no puede crear/configurar relojes | ✅ Acceso denegado |
| P6 | Nadie (ni admin) puede borrar marcas | ✅ Bloqueado (control de auditoría) |
| P7 | Usuario de prueba del docente inicia sesión | ✅ |
| P8 | Conexión real al F19 | ✅ 87 marcas en 0.3 s, sin duplicados al repetir |

**Resultado por empleado** (cada perfil se comportó como se diseñó):

| Empleado | Tardanzas | Ausencias | Incompletas | H. normales | H. extra | Total L |
|---|---|---|---|---|---|---|
| Ana Martínez (puntual) | 1 | 0 | 0 | 87.22 | 4.07 | 8,769.21 |
| Carlos Mejía (tardón) | **8** | 0 | 0 | 85.25 | 2.21 | 5,500.78 |
| Daniel Ortiz (promedio) | 0 | 2 | 1 | 63.77 | 3.01 | 4,322.08 |
| Jorge Rivera (ausentismo) | 0 | **3** | 0 | 63.93 | 2.97 | 3,923.27 |
| Lucía Paz (extras) | 0 | 0 | 0 | 88.00 | **20.27** | 8,500.31 |
| María F. López (olvida salida) | 1 | 0 | **1** | 79.54 | 1.66 | 4,896.90 |

### 2026-12-08 · 19:50 — ✅ F19 real conectado (lectura TCP)

- Reloj en **192.168.40.201**, PC Windows en **192.168.40.163** (Wi-Fi), misma red.
- `scripts/prueba_f19.py` (evidencia: `evidencias/prueba_f19_conexion.txt`):
  **ZKTeco F19/ID, serie CQSD2313XXXXX, firmware Ver 6.60 (Oct 2021)**, 5 usuarios, 87 marcas.
- Desde Odoo (botones del módulo):
  - *Probar conexión* → OK, llenó modelo/serie/firmware.
  - *Importar usuarios del reloj* → 5 empleados creados (IDs 1–5).
  - *Sincronizar* → **87 marcas en 0.3 s**. Segunda sincronización → 0 nuevas (no duplica).
- Nota: las marcas del reloj son de julio–agosto 2026 (uso previo). Los nombres en el reloj
  son iniciales; en el informe se tratan como datos anonimizados.

### 2026-12-08 · 20:10 — ADMS: recepción en tiempo real (push)

**Qué es ADMS:** el firmware del F19 puede *enviar* cada marca por HTTP a un servidor en el
momento en que ocurre (protocolo "PUSH SDK"/"iclock"). Es el equivalente a un **webhook**:
justo lo que decía la propuesta original. Con esto ya **no hay que justificar el cambio a "pull"**:
el sistema tiene los dos canales.

| Canal | Cómo funciona | Cuándo se usa |
|---|---|---|
| **ADMS (push)** | El reloj llama a `http://<servidor>:8069/iclock/cdata` con cada marca | Canal principal, tiempo real |
| **Lectura TCP 4370 (pull)** | Odoo le pide las marcas al reloj cada 5 min (tarea programada) | Respaldo si ADMS falla |
| **Archivo USB** | Se carga `attlog.dat` | Contingencia sin red |

Las tres vías pasan por la misma función `_registrar_marcas`, que **elimina duplicados**;
por eso pueden convivir sin inflar las horas.

**Archivo nuevo:** `addons/asistencia_erp/controllers/adms.py` (rutas `/iclock/cdata`,
`/iclock/getrequest`, `/iclock/devicecmd`).

**Seguridad del receptor:** solo acepta relojes cuyo **número de serie** está registrado en
Odoo y con la casilla *Recibir por ADMS* activa. Cualquier otro recibe `403 UNKNOWN DEVICE`
y queda en el log. Se guarda la IP de origen y la hora del último contacto.

**Pruebas del receptor (simulando al reloj con `curl`):**

| # | Prueba | Resultado |
|---|---|---|
| A1 | Reloj con serie no registrada | ✅ Rechazado (403) |
| A2 | Saludo inicial del reloj | ✅ Responde configuración (Realtime=1, TimeZone=-6) |
| A3 | Envío de 2 marcas | ✅ `OK: 2`, hora local 20:05 → 02:05 UTC correcto |
| A4 | Envío en formato formulario (otros firmwares) | ✅ `OK: 1` (se corrigió un fallo aquí) |
| A5 | Alta de usuario en el reloj → empleado en Odoo | ✅ (se corrigió: faltaba asignar empresa) |
| A6 | Latido `getrequest` | ✅ `OK` |
| A7 | **Reloj real: huella en vivo** | ✅ **En Odoo en 1.6 s** |
| A8 | Reloj real: historial de 87 marcas por ADMS | ✅ 0 duplicados entre canales |

Las marcas y el empleado de prueba se **borraron por SQL** después (eran ficticios; la
restricción de auditoría impide borrarlos desde Odoo, como debe ser).

**Bloqueo encontrado:** el Firewall de Windows solo permite a Docker en redes *Públicas* y la
red Wi-Fi está como *Privada*. Hay que abrir el puerto 8069 (requiere administrador, ver abajo).

💡 Riesgos para la matriz: (1) la IP de la PC es por DHCP y puede cambiar → reservarla en el
router; (2) ADMS viaja por HTTP sin cifrar dentro de la LAN → en producción, HTTPS o VPN.

### 2026-12-08 · 20:40 — Repositorio en GitHub

- **Repositorio público:** https://github.com/fj-23/asistencia-erp (este es el "enlace al
  prototipo" que pide la entrega final, sección 4.3).
- Herramienta `gh` 2.106.1 instalada en `~/.local/bin` y autorizada con la cuenta `fj-23`.
- Historial por etapas (cada commit = una fase del proyecto):
  1. `7be8255` Entorno (Docker, Odoo 17, PostgreSQL, pyzk)
  2. `cf1945a` Módulo: marcas, reglas de jornada y pre-nómina
  3. `07e0756` Pruebas: datos simulados, carga demo y verificación
  4. `451c060` Receptor ADMS en tiempo real
  5. `815d52a` README y bitácora
- **No se publicó** (protección de datos, sección 7.2 del PDF): el PDF del curso, las marcas
  reales del F19 (se subió versión anonimizada) y el número de serie real del reloj, que
  funciona como credencial ADMS.
- Para seguir subiendo cambios: `git add -A && git commit -m "mensaje" && git push`

### 2026-12-08 · 20:30 — Capturas reales y presentación para Gerencia de TI

- **Capturas automáticas:** `scripts/capturas.py` + `docker-compose.capturas.yml` abren Odoo
  en un navegador Chromium (Playwright) y guardan 15 pantallas en `evidencias/capturas/`.
  Repetible en cualquier momento con:
  `docker.exe compose -f docker-compose.yml -f docker-compose.capturas.yml --profile herramientas run --rm capturas`
  - El número de serie del reloj se enmascara en pantalla antes de capturar.
  - Las marcas se filtran a las simuladas (no se muestran personas reales).
  - Lección: Odoo muestra las horas en la zona horaria **del navegador**; el navegador
    automático debe estar en `America/Tegucigalpa` o todo sale corrido 6 h.
- Empresa ficticia para la demo: **Distribuidora Comercial del Valle, S.A.**
- Gráfico "Análisis de pre-nómina" ahora muestra el **total** por empleado.
- **Presentación preliminar (23 diapositivas):** https://claude.ai/artifact/Y3E9gcRur6xa4Yzgjm1Jfs
  Problema, AS-IS, TO-BE, arquitectura, 7 diapositivas de prototipo con capturas, pruebas,
  ventajas, antes/después, FODA, marcos, riesgos, TCO, KPI, hoja de ruta y decisión.
  Los valores `[__]` son línea base y costos por completar.
- **Incidente:** a las 20:09 el reloj dejó de responder (ping y puerto 4370) mientras se
  configuraba el ADMS; el sistema marcó "Error: timed out" y lo registró en el historial.
  A las 20:27 volvió en la misma IP y la sincronización TCP funcionó de nuevo.
- **ADMS real (P11): pendiente.** El reloj no ha contactado a Odoo porque **la regla del
  firewall de Windows para el puerto 8069 no existe**. Ver "Cómo activar ADMS", paso 1.

### 2026-12-08 · 20:35 — ✅ ADMS en tiempo real con el F19 real (P11)

- Josué creó la regla de firewall `AsistenciaERP ADMS 8069` (TCP, perfil Privado).
- 20:31:49 el reloj se presentó solo: protocolo **PUSH 2.4.1**, validado por número de serie.
- Envió su historial: **87 marcas leídas, 0 nuevas** → la deduplicación funciona también
  *entre canales* (las mismas marcas ya habían entrado por TCP).
- Latido `getrequest` cada 2–4 s.
- **Marca en vivo: huella 20:34:59 → guardada en Odoo 20:35:00.593 = 1.6 s.**
  Procesamiento en Odoo: 0.010 s. Empleado asignado automáticamente.
- Evidencia: `evidencias/prueba_adms_tiempo_real.txt`.
- Nota: "IP de origen ADMS" muestra 172.19.0.1 (pasarela interna de Docker), no la IP
  del reloj; en un servidor sin Docker se ve la IP real.
- Presentación actualizada: **11 de 11 pruebas aprobadas**, latencia medida 1,6 s.

---

## Cómo activar ADMS (pasos para Josué)

1. **Abrir el puerto en Windows.** En PowerShell **como Administrador**:
   ```
   New-NetFirewallRule -DisplayName "AsistenciaERP ADMS 8069" -Direction Inbound -Protocol TCP -LocalPort 8069 -Action Allow -Profile Private
   ```
2. **Configurar el reloj F19**: *Menú → Comm. → Config. servidor nube (Cloud Server Setting)*:
   - Modo servidor: **ADMS**
   - Habilitar nombre de dominio: **No**
   - Dirección del servidor: **192.168.40.163**
   - Puerto del servidor: **8069**
   - Proxy: **No** · HTTPS: **No**
   - Guardar y, si lo pide, reiniciar el reloj.
3. Verificar en Odoo: *Configuración → Relojes biométricos* → el campo **Último contacto ADMS**
   debe actualizarse cada ~10 s. Luego marcar con la huella y ver la marca en *Marcas del reloj*
   (filtro *ADMS (tiempo real)*) en segundos.

---

## Cómo usar el prototipo

1. Si Docker no está corriendo: `scripts/reiniciar_docker.sh`
2. Levantar Odoo (desde la carpeta del proyecto): `docker.exe compose up -d`
3. Abrir en el navegador de Windows: **http://localhost:8069**
   - Administrador: `admin` / `admin`
   - Usuario de prueba (docente): `rrhh.demo` / `Demo2026!`
4. Menú **AsistenciaERP**:
   - *Operación → Pre-nómina*: abrir la quincena, ver resumen y detalle diario.
   - *Operación → Marcas del reloj*: las marcas crudas (no editables).
   - *Reportes*: gráficos y tablas dinámicas de costo, incidencias y sincronizaciones.
   - *Configuración → Relojes biométricos*: aquí se pone la IP del F19.
5. Apagar: `docker.exe compose stop`

## Cómo probar el F19 (cuando esté conectado)

1. En el reloj: **Menú → Comm. → Ethernet**: IP fija (ej. `192.168.1.201`), máscara
   `255.255.255.0`, puerta de enlace = la de tu router. **Comm. → Seguridad/Clave**: 0.
2. Conectar el cable de red al mismo router/switch que tu PC.
3. Desde Windows (PowerShell): `ping 192.168.1.201`
4. Prueba sin Odoo:
   `docker.exe compose exec odoo python3 /mnt/scripts/prueba_f19.py 192.168.1.201`
5. En Odoo: *Configuración → Relojes biométricos* → poner la IP → **Probar conexión** →
   **Importar usuarios del reloj** → **Sincronizar marcas**.
6. Para que las marcas reales entren en la pre-nómina, el ID del usuario en el reloj debe
   coincidir con el campo *ID en reloj biométrico* del empleado (pestaña *Asistencia y pre-nómina*).

---

## Pendientes

- [x] Levantar Odoo en Docker e instalar el módulo
- [x] Cargar datos de demo y verificar cálculos
- [x] Conectar el F19 y correr `scripts/prueba_f19.py` (lectura TCP OK)
- [x] Activar ADMS: abrir puerto 8069 + configurar reloj (1.6 s de latencia)
- [ ] Capturas de pantalla para el informe
- [ ] Informe técnico (borrador en `informe/`)
- [ ] Video demo (3–5 min)
- [ ] Anexo de declaración de uso de IA

## Qué necesito de ti (Josué)

1. Datos de la organización para el diagnóstico (real o ficticia con giro real).
2. Cómo se hace hoy la planilla y cuánto tarda (línea base de los KPI).
3. Confirmar horario, tolerancia, periodicidad (quincenal/mensual).
4. Configurar la IP del F19 (Menú → Comm. → Ethernet) y anotarla aquí.

### 2026-12-08 · noche — 📄 Informe técnico (borrador completo)

- Fuente en Markdown: `informe/01_inicio.md`, `02_diseno.md`, `03_gestion.md` (14 secciones de la guía + 4 anexos,
  incluida la **declaración de uso de IA**).
- Diagramas AS-IS, TO-BE y arquitectura: `informe/herramientas/diagramas.py` → `informe/diagramas/`.
- Se genera con `bash informe/herramientas/construir.sh` → `informe/salida/709_ProyectoFinal_Torres_Garcia.docx` y `.pdf`
  (pandoc + python-docx + LibreOffice en Docker; el índice se actualiza solo).
- Extensión: 26 páginas en total; 22 de contenido (resumen a conclusiones), dentro del rango de 15–25.
- Empresa ficticia "Distribuidora Comercial del Valle, S.A." (48 empleados). Línea base y costos son **estimaciones**
  marcadas como tales: 6 h/quincena, TCO 3 años L 52 200, beneficio L 31 200/año, ROI 79 %.
- **Pendiente para Josué:** poner el logo de CEUTEC en la portada, revisar número de cuenta y nombre del docente,
  y leer todo el informe antes de entregar.

### 2026-12-08 · noche — ⚙️ Niveles de hora extra, feriados y 3 roles (versión 17.0.1.1.0)

**Pregunta de Josué:** ¿se pueden ajustar los niveles de hora extra, fines de semana y feriados? ¿Roles RR. HH. y Asistente?

**Reglas nuevas (Configuración → Políticas de jornada):**
- Hora extra en **3 niveles por franja horaria** (las horas extra son las últimas del día):
  N1 antes de 19:00 ×1,25 · N2 19:00–22:00 ×1,50 · N3 después de 22:00 ×1,75
  (recargos 25/50/75 % del art. 330; las horas de cada franja son configurables).
- **Día de descanso** (todo día no marcado como laboral, p. ej. sábado/domingo): ×2,0.
- **Feriados** (Configuración → Feriados, ya cargados los de Honduras 2026–2027 de fecha fija + Semana Santa):
  no trabajado = no es ausencia y se paga la jornada; trabajado = jornada + horas ×2,0.
- Nuevo total de la quincena demo: **L 36 395,90** (antes 35 912,55), porque Lucía trabajó un fin de semana
  (ahora ×2,0) y Ana tuvo 0,23 h en nivel 2. La verificación independiente se actualizó: 6/6 coinciden.

**Roles (3, acumulativos):**
| Usuario | Rol | Qué puede |
|---|---|---|
| `asistente.rrhh` / `Demo2026!` | Asistente de RR. HH. | Ver marcas, importar, calcular |
| `jefa.rrhh` / `Demo2026!` | RR. HH. (jefatura) | + aprobar/reabrir, consultar reglas (Reportes → Reglas vigentes) |
| `admin` / `admin` | Administrador | + único que cambia relojes, políticas y feriados |

- **Cambios "bajo instrucción de RR. HH.":** el admin no puede guardar un cambio de parámetros sin escribir una
  nueva *Instrucción de RR. HH.* (ej. "Memo RRHH-2026-014") y *Autorizado por*. El chatter guarda valor anterior/nuevo.
- Defecto corregido: el Asistente no podía calcular porque no tenía acceso a fichas de empleado (`hr.group_hr_user`).
- Pruebas: `scripts/prueba_roles_reglas.py` → **12 de 12** (11 de roles + feriado). Evidencia: `evidencias/prueba_roles_reglas.txt`.
- Informe actualizado (sección 4.4, RACI, usuarios, pruebas P12–P13, anexo A); 22 páginas de contenido.

### 2026-12-08 · noche — 🎤 Presentación de defensa (versión reducida, AWS)

- Josué dejó una nota de voz con lo que necesita (transcrita localmente con Whisper; el audio no se sube a GitHub).
- Nueva presentación de **14 diapositivas (10–15 min)**: https://claude.ai/artifact/PaYNN7UMLnvQKnygghLiny
  organizada en **4 pilares**: 1 Infraestructura (AWS, ciberseguridad en 6 capas, resiliencia), 2 Arquitectura
  (ADMS/TCP/USB, recorrido de una huella en 1,6 s), 3 Funcionalidad (reglas, pre-nómina, roles) y
  4 **Gestión** (beneficios, dos niveles de inversión en AWS, hoja de ruta, decisión). Cada diapositiva tiene guion en notas.
- **Diagrama general**: sucursales con F19 → AWS (Route 53, WAF/Shield, ALB, EC2 en 2 zonas, RDS Multi-AZ, EFS,
  S3/Backup, CloudWatch) → usuarios. Copia en `informe/diagramas/diagrama_general_aws.png`.
- Costos AWS estimados: Esencial ≈ US$ 40/mes (piloto) y Alta disponibilidad ≈ US$ 220/mes (con sucursales).
  ⚠ El informe usaba un VPS de L 450/mes en el TCO: conviene alinearlo con el nivel Esencial.
- Punto honesto de seguridad: el F19 envía ADMS por HTTP → en internet debe ir por VPN o limitado a IP de sucursales.

### 2026-12-08 · noche — ☁️ Informe alineado con AWS

- Sección 4.2: nueva **infraestructura de producción en AWS** (diagrama general, Tabla 4 de servicios, seguridad del
  canal ADMS por VPN/IP autorizadas, dos niveles de inversión).
- Sección 7.3: tabla de niveles (Esencial ≈ US$ 40/mes; Alta disponibilidad ≈ US$ 220/mes) y **TCO recalculado con
  AWS Esencial: L 74 160 a 3 años**, beneficio neto L 19 440, ROI 26 %, recuperación ~mes 20 (antes: VPS L 450/mes,
  TCO L 52 200, ROI 79 %). Se agregó un análisis de sensibilidad y la opción de Savings Plans.
- Sección 8: controles de AWS (VPC, WAF/Shield, KMS/TLS, MFA/IAM, CloudTrail/GuardDuty), respaldos con RDS
  (RPO 5 min) y AWS Backup en otra región, riesgo R8 de costos de nube.
- Resumen ejecutivo, supuestos, cronograma, capacitación, conclusiones, recomendaciones y referencias actualizados.
- Extensión: 30 páginas en total, **24 de contenido** (límite 25).

### 2026-12-08 · noche — 🎬 Guion del video

- `entrega/guion_video.md`: video de ~4:30 en 6 escenas (huella en vivo, reglas y control de cambios, pre-nómina
  con roles, reportes, cierre), con preparación, privacidad, restauración de la demo y plan B si falla el reloj.
- ⚠ A las 22:20 el reloj **no respondía** (sin ping; estado «Error» desde ~21:23). Revisar cable/corriente antes de grabar.

### 2026-12-09 — ☸️ Capa de Kubernetes (Amazon EKS)

- Diagrama general (diapositiva 4 e informe, Figura 4): Odoo corre en **pods dentro de un clúster EKS** que abarca
  las dos zonas de disponibilidad. Ajustadas las diapositivas de infraestructura, resiliencia y costos.
- Nivel Alta disponibilidad: Kubernetes (EKS) en 2 zonas, **≈ US$ 300/mes (≈ L 7 950)** por el plano de control de
  EKS y los nodos. El nivel Esencial sigue con un EC2 + Docker (US$ 40/mes), así que el TCO no cambia.

### 2026-12-09 · noche — 📦 Informe final alineado con la presentación y lineamientos

- Portada y resumen con el título y la decisión de la presentación final (piloto en AWS Esencial, US$ 40/mes).
- Roles actualizados en resumen y TO-BE; AS-IS con los dos caminos actuales (USB y TCP/IP + software gratuito);
  sucursales previstas en 2027; propósito de integridad de la información en el contexto y las conclusiones.
- Marcos: COBIT DSS04, ISO 27001 A.8.13/A.8.24, ITIL gestión de incidentes y control de cambios de parámetros.
- Sección 8: tabla de seis capas de defensa y tabla de respuesta ante fallas; fase 4 (sucursales) en el plan.
- Formato según lineamientos: interlineado 1.15, márgenes 2.5 cm, figuras numeradas; capturas secundarias al
  Anexo E. Extensión: **25 páginas de contenido**. Lista de verificación en `entrega/lista_verificacion.md`.

### 2026-12-10 — 🧹 Datos de prueba ajustados para la presentación del 12 de diciembre

- El F19 volvió a conectarse (último contacto ADMS 19:55); la lectura TCP recuperó 3 marcas reales del 9 y 10 de
  diciembre que el reloj guardó mientras estuvo sin conexión: evidencia de que no se pierden marcas.
- Se eliminaron las 20 marcas simuladas del 14 y 15 de diciembre (y sus 10 asistencias en Odoo) para no mostrar
  fechas futuras; la pre-nómina de demostración ahora cubre del 1 al 12 de diciembre. Las marcas reales se conservan.
- Nuevos totales de la demo: 104 marcas, 8 tardanzas, 3 ausencias, 32,83 h con recargo, **L 30 664,81**.
  Verificación independiente: 6 de 6 coinciden. Respaldo previo en `respaldos/` (no se publica).
