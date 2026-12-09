# 4. Diseño de la solución

## 4.1 Situación propuesta (TO-BE)

El proceso rediseñado (Figura 2) elimina las transferencias manuales. El empleado marca igual que hoy; el reloj envía la marca al ERP en segundos; el analista calcula el período con un clic y dedica su tiempo a revisar excepciones; el administrador aprueba, y el período queda bloqueado.

![Proceso propuesto (TO-BE) con AsistenciaERP.](diagramas/tobe.png){width=15cm}

Table: Tabla 3. Comparación del proceso actual y el propuesto

| Aspecto | Antes (AS-IS) | Después (TO-BE) |
|---|---|---|
| Traslado de datos | USB, software del fabricante y Excel | Automático por ADMS, con respaldo TCP cada 5 minutos |
| Cálculo | Fórmulas propias, a criterio de quien calcula | Política de jornada parametrizada, igual para todos |
| Tiempo por quincena | ~6 horas | Menos de 1 hora (meta) |
| Trazabilidad | Ninguna | Marcas inmutables, historial de cambios y de sincronizaciones |
| Detección de tardanzas | Al cierre de la quincena | El mismo día |
| Segregación de funciones | Una persona hace todo | Asistente calcula, RR. HH. aprueba, administrador configura por instrucción de RR. HH. |
| Continuidad | Depende del analista y su archivo | Tres vías de captura, base de datos con respaldo |

## 4.2 Arquitectura

La solución se organiza en cuatro capas (Figura 3):

1. **Captura.** El reloj ZKTeco F19/ID existente, en la red local. No se modifica el hardware.
2. **Integración.** Tres vías que terminan en la misma función de registro, la cual convierte la hora local del reloj a UTC y descarta duplicados:
   - **ADMS (envío en tiempo real).** El firmware del reloj implementa el protocolo PUSH de ZKTeco: se presenta ante el servidor por HTTP, envía cada marca en el momento en que ocurre y consulta periódicamente si hay comandos. Es el equivalente a un *webhook*. El módulo implementa las rutas `/iclock/cdata`, `/iclock/getrequest` y `/iclock/devicecmd`.
   - **Lectura TCP (respaldo).** Con la librería pyzk (Fanani, s. f.), Odoo se conecta al reloj por el puerto 4370 y descarga sus marcas. Lo hace una tarea programada cada 5 minutos o el botón *Sincronizar*.
   - **Archivo USB (contingencia).** Si no hay red, el reloj exporta el archivo `attlog.dat` a una memoria y el analista lo carga en Odoo.
3. **Aplicación.** Odoo 17 Community (Odoo S.A., 2024) con el módulo propio `asistencia_erp`, escrito en Python (lógica) y XML (pantallas).
4. **Datos e infraestructura.** PostgreSQL 16 (PostgreSQL Global Development Group, 2024) en contenedores Docker (Docker Inc., s. f.). En el prototipo corre en un equipo local; en producción, el mismo diseño se despliega en Amazon Web Services (AWS), como se describe más adelante en esta sección.

![Arquitectura de AsistenciaERP.](diagramas/arquitectura.png){width=15cm}

**Decisión de diseño: Odoo local para el prototipo.** La propuesta original planteaba Odoo en la nube. Para el prototipo se usó Odoo Community en Docker por dos razones técnicas: el plan gratuito de Odoo Online no permite instalar módulos propios, y un servidor en la nube no alcanza a un reloj que está en la red privada de la oficina sin una VPN. La arquitectura de producción sí es en la nube, en AWS. El resto de la propuesta, incluida la sincronización en tiempo real, se cumplió.

**Infraestructura de producción en AWS.** Para producción se propone desplegar el sistema con servicios administrados de AWS, siguiendo los pilares de seguridad, fiabilidad y optimización de costos del AWS Well-Architected Framework (Amazon Web Services, s. f.-a), de modo que la organización no compre ni mantenga servidores. La Figura 4 muestra el diagrama general: los relojes de la oficina central, y de las sucursales que se agreguen, envían sus marcas por ADMS a la dirección del sistema. En AWS el tráfico pasa por el DNS, el firewall de aplicaciones y un balanceador hacia Odoo, que corre en contenedores dentro de un clúster de Kubernetes administrado por Amazon EKS, con una réplica en cada una de dos zonas de disponibilidad, que son centros de datos separados. Kubernetes reinicia un contenedor que falla y agrega réplicas cuando crece la carga. La base de datos es administrada y tiene una copia en espera en la otra zona.

![Diagrama general de producción en AWS.](diagramas/diagrama_general_aws.png){width=16cm}

Table: Tabla 4. Servicios de AWS en la arquitectura de producción

| Servicio | Función | Aporte a la gestión |
|---|---|---|
| Amazon VPC | Red privada con subredes públicas y privadas | Odoo y la base de datos no son accesibles desde internet |
| Amazon EKS (Kubernetes) | Orquesta los contenedores de Odoo con el módulo, en servidores EC2 | Un contenedor que falla se reinicia solo y la capacidad crece con la carga |
| Amazon RDS for PostgreSQL | Base de datos administrada, en dos zonas | Copia en espera, parches y respaldos automáticos |
| Application Load Balancer y ACM | Reparte el tráfico y aporta el certificado HTTPS | Sin interrupción si cae un servidor |
| Amazon EFS | Archivos y sesiones de Odoo compartidos | Las réplicas de Odoo trabajan con los mismos datos |
| AWS WAF y AWS Shield | Filtro de peticiones y protección contra DDoS | Menos ataques en el punto de entrada |
| AWS Backup y Amazon S3 | Respaldos cifrados con copia en otra región | Recuperación ante errores y desastres |
| CloudWatch, CloudTrail y GuardDuty | Monitoreo, auditoría y detección de amenazas | Alertas a TI y evidencia para auditoría |
| Amazon Route 53 | DNS con chequeo de salud | Los relojes apuntan a un nombre, no a una IP |

**Seguridad del canal ADMS.** El firmware del F19 envía los datos por HTTP sin cifrar. Por eso, en producción los relojes no quedan expuestos a todo internet. Se conectan por una VPN sitio a sitio entre cada sede y AWS o, como mínimo, el grupo de seguridad solo acepta el tráfico ADMS desde las IP públicas de las sedes. Esto se suma a la validación por número de serie que hace el módulo.

**Dos niveles de inversión.** La arquitectura completa de la Figura 4, con Kubernetes, es el nivel de *alta disponibilidad*. Para el piloto y una sola sede basta un nivel *Esencial*: un servidor EC2 con el mismo `docker-compose.yml` del prototipo, la base de datos en una zona con respaldos automáticos y acceso restringido por IP. La sección 7.3 compara ambos niveles.

## 4.3 Modelo de datos

El módulo define siete modelos (tablas) y extiende uno de Odoo:

Table: Tabla 5. Modelos de datos del módulo asistencia_erp

| Modelo | Propósito | Campos principales |
|---|---|---|
| `asistencia.dispositivo` | Reloj biométrico | IP, puerto, clave, zona horaria, número de serie, ADMS activo, estado, último contacto |
| `asistencia.sync.log` | Bitácora de sincronizaciones | Reloj, canal (ADMS o TCP), resultado, marcas leídas y nuevas, duración, usuario |
| `asistencia.marca` | Marca cruda, no editable | ID en reloj, empleado, fecha y hora (UTC), día local, reloj, origen |
| `asistencia.politica` | Reglas de jornada | Entrada, salida, tolerancia, almuerzo, horas de jornada, factor de hora extra, días laborales |
| `asistencia.prenomina` | Período de pago | Fechas, política, estado (borrador, calculado, aprobado), totales |
| `asistencia.prenomina.linea` | Resumen por empleado | Días, ausencias, tardanzas, minutos tarde, horas normales y extra, montos |
| `asistencia.dia` | Detalle diario | Empleado, fecha, entrada, salida, horas, minutos tarde, estado, asistencia de Odoo |
| `hr.employee` (extendido) | Empleado de Odoo | ID en reloj, salario por hora, política de jornada |

La restricción `unique(zk_user_id, fecha_hora)` en la tabla de marcas garantiza a nivel de base de datos que una misma marca no se registre dos veces, venga por la vía que venga.

## 4.4 Reglas de negocio

Para cada empleado y cada día del período, el sistema aplica la política de jornada:

1. La primera marca del día es la **entrada** y la última, la **salida**.
2. Día laboral sin marcas: **ausencia**. Una sola marca: **marca incompleta** (el empleado olvidó marcar).
3. **Horas trabajadas** = salida − entrada − 1 hora de almuerzo, si la permanencia supera 5 horas.
4. **Llegada tardía**: entrada posterior a 08:10 (08:00 más 10 minutos de tolerancia); los minutos se cuentan desde las 08:00.
5. **Horas normales** = hasta 8 horas; el excedente son **horas extra**. Como son las últimas horas del día, se reparten según la franja horaria en que se trabajaron, en tres niveles:

   | Nivel | Franja (configurable) | Factor por defecto | Referencia |
   |---|---|---|---|
   | 1 | Antes de las 19:00 | 1,25 | Recargo del 25 %, jornada diurna |
   | 2 | De 19:00 a 22:00 | 1,50 | Recargo del 50 %, jornada mixta |
   | 3 | Después de las 22:00 | 1,75 | Recargo del 75 %, jornada nocturna |

   Los porcentajes corresponden a los recargos del artículo 330 del Código del Trabajo de Honduras (Congreso Nacional de Honduras, 1959). Las horas de inicio de cada franja son parámetros que RR. HH. debe validar con su asesoría legal.
6. **Día de descanso** (cualquier día no marcado como laboral; por defecto sábado y domingo): todas las horas trabajadas se pagan con el factor de descanso, 2,0 (pago doble) por defecto.
7. **Feriados.** El administrador mantiene un calendario de feriados; ya vienen cargados los nacionales de fecha fija y la Semana Santa de 2026 y 2027. Un feriado no trabajado en día laboral **no es ausencia** y se paga como jornada normal. Un feriado trabajado paga la jornada más todas las horas trabajadas con el factor de feriado, 2,0 por defecto.
8. **Monto** = horas normales × salario por hora + Σ (horas con recargo × factor) × salario por hora.

Todos los valores son configurables y se pueden crear varias políticas, por ejemplo para un turno nocturno. **Solo el Administrador** puede cambiarlos, y el sistema le exige registrar la referencia de la instrucción de RR. HH. que autoriza el cambio y quién la dio; si no lo hace, el cambio se rechaza. Cada cambio queda en el historial de la política con el valor anterior, el nuevo, el usuario y la fecha.

## 4.5 Requisitos

Table: Tabla 6. Requisitos funcionales

| ID | Requisito | Estado |
|---|---|---|
| RF-01 | Registrar relojes biométricos con IP, puerto, clave y zona horaria, y probar la conexión. | Cumplido |
| RF-02 | Recibir marcas en tiempo real por ADMS solo de relojes registrados por número de serie. | Cumplido |
| RF-03 | Descargar marcas por TCP de forma programada y manual. | Cumplido |
| RF-04 | Importar marcas desde el archivo attlog.dat o un CSV. | Cumplido |
| RF-05 | Descartar marcas duplicadas sin importar la vía de llegada. | Cumplido |
| RF-06 | Crear empleados a partir de los usuarios del reloj y enlazar cada marca con su empleado. | Cumplido |
| RF-07 | Configurar políticas de jornada (horario, tolerancia, almuerzo, jornada, tres niveles de hora extra, descanso, feriado, días). | Cumplido |
| RF-08 | Calcular por período: horas normales y extra, tardanzas, ausencias, marcas incompletas y montos. | Cumplido |
| RF-09 | Aprobar un período y bloquear su recálculo. | Cumplido |
| RF-10 | Mostrar reportes de costo por empleado, incidencias y sincronizaciones, exportables a Excel. | Cumplido |
| RF-11 | Registrar los días completos en el módulo estándar de Asistencias de Odoo. | Cumplido |
| RF-12 | Mantener un calendario de feriados y aplicarlo en el cálculo. | Cumplido |
| RF-13 | Exigir la referencia de la instrucción de RR. HH. para cambiar parámetros y registrar el historial. | Cumplido |

Table: Tabla 7. Requisitos no funcionales

| ID | Requisito | Verificación |
|---|---|---|
| RNF-01 | Integridad: las marcas no se pueden modificar ni eliminar desde la aplicación. | Prueba P5 |
| RNF-02 | Seguridad: acceso por roles con permisos mínimos. | Prueba P4 |
| RNF-03 | Desempeño: una marca llega al ERP en menos de 60 s; una quincena se calcula en menos de 10 s. | 1,6 s y 0,06 s |
| RNF-04 | Disponibilidad: si falla la red, ninguna marca se pierde (memoria del reloj y tres vías). | Diseño y prueba P7 |
| RNF-05 | Usabilidad: interfaz en español, en el navegador, sin instalar programas en el equipo del usuario. | Capturas sección 5 |
| RNF-06 | Mantenibilidad: entorno reproducible con Docker y código versionado en Git. | Repositorio |

## 4.6 Matriz RACI

Table: Tabla 8. Matriz RACI (R = responsable, A = aprueba, C = consultado, I = informado)

| Actividad | Gerencia Adm. | Jefe de TI (Administrador) | Técnico TI | Jefa RR. HH. (RR. HH.) | Analista planillas (Asistente) |
|---|---|---|---|---|---|
| Aprobar presupuesto y piloto | A | R | I | C | I |
| Instalar y configurar servidor y módulo | I | A | R | I | I |
| Configurar reloj (red y ADMS) | — | A | R | — | I |
| Definir reglas de jornada, extras y feriados | C | C | I | A | R |
| Aplicar cambios de parámetros en el sistema | — | R | — | A | I |
| Calcular la pre-nómina del período | — | — | — | A | R |
| Aprobar la pre-nómina | I | — | — | A/R | C |
| Respaldos y monitoreo de sincronización | — | A | R | — | I |
| Revisar indicadores mensuales | I | R | I | A | C |

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# 5. Implementación y prototipo

## 5.1 Entorno y herramientas

El prototipo se construyó con Odoo 17 Community, PostgreSQL 16 y Python 3, en contenedores Docker definidos en un archivo `docker-compose.yml`. Con tres comandos cualquier persona puede levantar el sistema completo con datos de demostración. El código fuente, la bitácora y las evidencias están en el repositorio público **https://github.com/fj-23/asistencia-erp**.

El prototipo incluye un usuario por rol, para demostrar la segregación de funciones. No se usan credenciales reales de ninguna organización.

Table: Tabla 9. Usuarios de demostración

| Usuario | Contraseña | Rol | Puede |
|---|---|---|---|
| `admin` | `admin` | Administrador | Todo; es el único que configura relojes, políticas y feriados |
| `jefa.rrhh` | `Demo2026!` | RR. HH. (jefatura) | Calcular, aprobar y reabrir la pre-nómina; consultar las reglas vigentes |
| `asistente.rrhh` | `Demo2026!` | Asistente de RR. HH. | Consultar marcas, importar archivos y calcular |
| `rrhh.demo` | `Demo2026!` | Asistente de RR. HH. | Usuario de prueba para la revisión del docente |

## 5.2 Recorrido por el prototipo

Las siguientes capturas son del prototipo en funcionamiento. Las pantallas de pre-nómina usan un escenario simulado: seis empleados ficticios con perfiles distintos (puntual, tardón, ausentismo alto, muchas horas extra, olvida marcar la salida y promedio) durante la primera quincena de diciembre de 2026, para que aparezcan todos los casos que el sistema debe resolver.

**Reloj biométrico.** La ficha del reloj (Figura 5) muestra la conexión TCP/IP, la configuración ADMS y la información que el sistema leyó del equipo real: modelo F19/ID y firmware 6.60. El número de serie se ocultó en la captura porque actúa como credencial del reloj ante el servidor.

![Ficha del reloj ZKTeco F19 en estado Conectado.](../evidencias/capturas/02_reloj_biometrico.png){width=12.5cm}

**Historial de sincronización.** Cada intento de sincronización queda registrado, incluidos los fallidos (Figura 6). Durante el desarrollo, el reloj dejó de responder por unos minutos mientras se configuraba el ADMS; el sistema marcó el estado «Error» y lo registró sin intervención.

![Historial de sincronización con intentos exitosos y fallidos.](../evidencias/capturas/03_historial_sincronizacion.png){width=12.5cm}

**Marcas.** La lista de marcas (Figura 7) no tiene opciones para editar ni borrar. Indica el origen de cada marca: ADMS, lectura TCP o archivo.

![Marcas del reloj, no editables.](../evidencias/capturas/04_marcas_inmutables.png){width=12.5cm}

**Política de jornada.** Las reglas de negocio de la sección 4.4 se configuran en una pantalla (Figura 8): horario, tres niveles de hora extra, factores de descanso y feriado, días laborales y los datos de autorización del cambio. El panel derecho muestra el historial: qué cambió, quién lo cambió y con qué instrucción de RR. HH.

![Política de jornada diurna.](../evidencias/capturas/05_politica_jornada.png){width=12.5cm}

**Pre-nómina.** Al presionar *Calcular*, el sistema procesa todas las marcas del período (Figura 9). En el escenario de prueba: 10 llegadas tardías, 5 ausencias, 34,19 horas con recargo (25,38 de nivel 1, 0,36 de nivel 2 y 8,45 en día de descanso) y un total a pagar de L 36 395,90 para seis empleados, calculado en 0,06 segundos. El botón *Aprobar planilla* solo lo ven RR. HH. y el administrador.

![Pre-nómina de la primera quincena de diciembre, resumen por empleado.](../evidencias/capturas/06_prenomina_resumen.png){width=12.5cm}

**Detalle diario y auditoría.** Cada total se puede explicar día por día (Figura 10): entrada, salida, horas, extras, minutos de tardanza y estado. El panel lateral de la pre-nómina registra quién creó, calculó y aprobó el período.

![Detalle diario de la pre-nómina.](../evidencias/capturas/07_prenomina_detalle_diario.png){width=12.5cm}

**Reportes.** El análisis de costo por empleado (Figura 11) y el de incidencias permiten ver de inmediato quién llega tarde con frecuencia o concentra horas extra. Ambos se pueden ver como gráfico, tabla dinámica o lista exportable a Excel.

![Análisis de costo total por empleado.](../evidencias/capturas/09_analisis_costo.png){width=12.5cm}

**Integración con Odoo.** El módulo agrega una pestaña a la ficha estándar del empleado con su ID en el reloj, salario por hora y política (Figura 12), y registra cada día completo en el módulo nativo de Asistencias de Odoo.

![Ficha de empleado con la pestaña Asistencia y pre-nómina.](../evidencias/capturas/12_empleado_asistencia.png){width=12.5cm}

## 5.3 Pruebas realizadas y resultados

Table: Tabla 10. Pruebas del prototipo

| N.º | Prueba | Resultado esperado | Resultado obtenido | Estado |
|---|---|---|---|---|
| P1 | Instalar el módulo en una base de datos limpia | Sin errores | Sin errores | Aprobada |
| P2 | Importar archivo con 124 marcas | 124 registradas | 124 de 124 | Aprobada |
| P3 | Comparar el cálculo con un recálculo independiente | Coincidencia ≥ 95 % | 6 de 6 empleados (100 %) | Aprobada |
| P4 | El analista intenta crear un reloj | Acceso denegado | Acceso denegado | Aprobada |
| P5 | Borrar una marca, incluso como administrador | Bloqueado | Bloqueado | Aprobada |
| P6 | Conexión TCP con el F19 real | Lee usuarios y marcas | 5 usuarios, 87 marcas en 0,3 s | Aprobada |
| P7 | Sincronizar dos veces el reloj real | 0 duplicados | 0 duplicados | Aprobada |
| P8 | ADMS desde un reloj con serie no registrada | Rechazo | Rechazo (HTTP 403) | Aprobada |
| P9 | ADMS: envío simulado de marcas | Marcas con hora local correcta | Correcto (20:05 local = 02:05 UTC) | Aprobada |
| P10 | ADMS: alta de usuario en el reloj | Empleado creado en Odoo | Creado | Aprobada |
| P11 | ADMS con el F19 real: huella en vivo | En Odoo en menos de 60 s | En Odoo en 1,6 s | Aprobada |
| P12 | Permisos de los tres roles (11 casos) | Cada rol solo hace lo suyo | 11 de 11 correctos | Aprobada |
| P13 | Día feriado en el cálculo | Sin ausencias; horas con factor feriado | Correcto | Aprobada |

**Verificación del cálculo (P3).** Un programa independiente leyó el mismo archivo de marcas, aplicó las reglas de la sección 4.4 por su cuenta y comparó sus resultados con los de Odoo empleado por empleado:

Table: Tabla 11. Resultado de la pre-nómina verificada (escenario simulado, 1.ª quincena de diciembre de 2026)

| Empleado (ficticio) | Perfil | Tardanzas | Ausencias | Incompletas | H. normales | H. con recargo | Total (L) |
|---|---|---|---|---|---|---|---|
| Ana Martínez | Puntual | 1 | 0 | 0 | 87,22 | 4,07 | 8 774,75 |
| Carlos Mejía | Llega tarde | 8 | 0 | 0 | 85,25 | 2,21 | 5 500,79 |
| Daniel Ortiz | Promedio | 0 | 2 | 1 | 63,77 | 3,01 | 4 322,08 |
| Jorge Rivera | Ausentismo | 0 | 3 | 0 | 63,93 | 2,97 | 3 923,26 |
| Lucía Paz | Horas extra | 0 | 0 | 0 | 88,00 | 20,27 | 8 978,12 |
| María F. López | Olvida marcar | 1 | 0 | 1 | 79,54 | 1,66 | 4 896,90 |
| **Total** | | **10** | **5** | **2** | **467,71** | **34,19** | **36 395,90** |

**Prueba en tiempo real con el reloj real (P11).** Con la regla de firewall habilitada para el puerto 8069, el reloj se presentó solo ante Odoo (protocolo PUSH 2.4.1), envió su historial de 87 marcas (que Odoo reconoció como ya registradas por la vía TCP, sin crear duplicados) y comenzó a enviar un latido cada 2 a 4 segundos. Una huella marcada a las 20:34:59 quedó guardada en Odoo a las 20:35:00,593: **1,6 segundos** de punta a punta, con 0,01 segundos de procesamiento en el servidor.

**Defectos encontrados y corregidos.** Las pruebas del receptor ADMS detectaron dos defectos, corregidos antes de la entrega: algunos firmwares envían las marcas con un tipo de contenido de formulario que Odoo no leía, y la creación automática de empleados desde el reloj fallaba por no asignar la empresa. También se detectó que las horas se mostraban corridas seis horas en un navegador configurado en UTC; los datos estaban bien guardados, y se documentó que la zona horaria del navegador debe ser la de Honduras.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```
