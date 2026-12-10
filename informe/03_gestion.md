# 6. Plan de implementación

## 6.1 Cronograma

La implementación se propone en cuatro fases, con un piloto en paralelo antes de pagar con el sistema nuevo (Tabla 12).

Table: Tabla 12. Cronograma de implementación (diagrama de Gantt por semanas, diciembre 2026 – marzo 2027)

| Actividad | Responsable | Dic S1–S2 | Ene S1–S2 | Ene S3–S4 | Feb S1–S2 | Feb S3–S4 | Mar S1–S2 |
|---|---|---|---|---|---|---|---|
| **Fase 0. Prototipo** (diseño, desarrollo y pruebas) | Jefe de TI | ■■ | | | | | |
| Aprobación del piloto por la gerencia | Gerencia Adm. | ■ | | | | | |
| **Fase 1. Preparación**: cuenta AWS, red, servidor y respaldos | Técnico TI | | ■■ | | | | |
| Validar políticas de jornada con RR. HH. | Jefa RR. HH. | | ■■ | | | | |
| Medir línea base del proceso actual | Analista planillas | | ■■ | ■■ | | | |
| **Fase 2. Piloto en paralelo** (área de bodega, 2 quincenas) | Analista planillas | | | ■■ | ■■ | | |
| Comparar resultados y ajustar reglas | Jefe de TI y RR. HH. | | | | ■■ | | |
| **Fase 3. Producción** (todas las áreas) | Jefe de TI | | | | | ■■ | ■■ |
| Capacitación de supervisores | Jefa RR. HH. | | | | | ■■ | |
| Cierre y revisión de indicadores | Gerencia Adm. | | | | | | ■■ |

**Fase 4 (segundo trimestre de 2027): sucursales.** Pasar al nivel de alta disponibilidad (Kubernetes en dos zonas), conectar el reloj de cada sucursal por VPN y ampliar el módulo con permisos y vacaciones.

## 6.2 Plan de capacitación

Table: Tabla 13. Plan de capacitación

| Público | Contenido | Duración | Material |
|---|---|---|---|
| Analista de planillas y jefa de RR. HH. | Calcular, revisar el detalle diario, atender reclamos, aprobar, exportar | 3 horas | Manual de usuario (Anexo A) y práctica con el escenario de prueba |
| Técnico y jefe de TI | Despliegue en AWS, configuración del reloj y ADMS, respaldos, monitoreo y recuperación | 6 horas | README del repositorio y bitácora técnica |
| Supervisores de área | Lectura de reportes de incidencias y puntualidad | 1 hora | Guía de una página |
| Todo el personal | Cómo se calculan tardanzas y horas extra; cómo reportar una diferencia | 15 minutos | Comunicado y reglas publicadas |

## 6.3 Gestión del cambio

El cambio afecta algo sensible para las personas: su pago. Por eso el plan incluye:

- **Transparencia.** Publicar las reglas de la política de jornada antes del piloto, para que nadie sienta que el sistema «decide» a escondidas.
- **Piloto en paralelo.** Durante dos quincenas se calcula con el método actual y con el sistema; las diferencias se analizan antes de usar el sistema para pagar.
- **Canal para diferencias.** Cualquier empleado puede pedir su detalle diario; el analista lo muestra con la marca exacta del reloj.
- **Patrocinio.** La Gerencia Administrativa comunica el cambio como una mejora de exactitud y control, no como vigilancia.

# 7. Análisis de viabilidad

## 7.1 Viabilidad técnica

La viabilidad técnica está demostrada con el prototipo: el reloj existente se integró por ADMS y por TCP sin cambiar hardware, y el sistema funcionó de punta a punta con datos reales y simulados. Las tecnologías usadas (Odoo, PostgreSQL, Python, Docker) son maduras, de uso amplio y con documentación pública. Con AWS, el área de TI no administra hardware ni centros de datos: bajo el modelo de responsabilidad compartida, AWS protege la infraestructura física y TI se encarga de la configuración, los accesos y los datos, para lo cual el plan incluye capacitación técnica. El crecimiento es lineal: agregar un reloj es registrar su número de serie, y agregar una sede es apuntar su reloj al sistema por VPN o desde una IP autorizada.

## 7.2 Viabilidad operativa

Para los usuarios el cambio simplifica el trabajo: el empleado marca igual que hoy y el analista pasa de copiar datos a revisar excepciones. La interfaz es web, en español y no requiere instalar nada. El principal riesgo operativo es la adopción, que se atiende con el piloto y la gestión del cambio descritos en la sección 6.3.

## 7.3 Viabilidad económica

Los costos se estimaron con los siguientes supuestos, que deben confirmarse con cotizaciones:

- Hospedaje en AWS, nivel Esencial: un servidor EC2, base de datos RDS con respaldos automáticos, almacenamiento y monitoreo, por US$ 40 al mes (unos L 1 060 con un tipo de cambio de L 26,5). Son precios de referencia bajo demanda de la región us-east-1 (Amazon Web Services, s. f.-b), a confirmar con la calculadora de precios de AWS.
- Tarifa de implementación: L 250 por hora; 80 horas para instalación, configuración, ajustes del piloto y documentación.
- Costo por hora del analista de planillas, con cargas sociales: L 150.
- Errores de pago evitados: L 400 por quincena en promedio (pagos en exceso de horas extra o tardanzas no descontadas).

Table: Tabla 14. Niveles de infraestructura en AWS

| Concepto | Esencial (piloto, una sede) | Alta disponibilidad (con sucursales) |
|---|---|---|
| Servidores de Odoo | 1 servidor EC2 con Docker | Kubernetes (Amazon EKS) con réplicas en 2 zonas |
| Base de datos | RDS en una zona, respaldos automáticos | RDS en dos zonas, con copia en espera |
| Perímetro | Grupo de seguridad con IP autorizadas | Además WAF, Shield y balanceador |
| Si falla el servidor | 30 a 60 minutos para restaurar | Sin interrupción |
| Costo mensual aproximado | US$ 40 (≈ L 1 060) | US$ 300 (≈ L 7 950) |

Para una sola sede de 48 empleados el nivel Esencial es suficiente: la alta disponibilidad costaría unos L 82 700 más al año, en buena parte por el plano de control de EKS y los nodos en dos zonas,, más que el impacto de una caída de una hora, durante la cual el reloj conserva las marcas. Al conectar sucursales, una caída afecta a todas las sedes a la vez y aumenta el número de empleados, por lo que en esa fase se recomienda pasar a alta disponibilidad. El costo total de propiedad se calcula con el nivel Esencial (Tabla 15).

Table: Tabla 15. Costo total de propiedad (TCO) a tres años, en lempiras

| Concepto | Año 1 | Año 2 | Año 3 | Total |
|---|---|---|---|---|
| Licencias (Odoo Community, pyzk, PostgreSQL) | 0 | 0 | 0 | 0 |
| Reloj biométrico (existente) | 0 | 0 | 0 | 0 |
| Hospedaje AWS, nivel Esencial (L 1 060 × 12 meses) | 12 720 | 12 720 | 12 720 | 38 160 |
| Implementación (80 h × L 250) | 20 000 | — | — | 20 000 |
| Capacitación | 3 000 | 1 000 | — | 4 000 |
| Soporte y mantenimiento (16 h/año × L 250) | 4 000 | 4 000 | 4 000 | 12 000 |
| **Total** | **39 720** | **17 720** | **16 720** | **74 160** |

Table: Tabla 16. Beneficio estimado y retorno

| Concepto | Año 1 | Año 2 | Año 3 | Total |
|---|---|---|---|---|
| Horas liberadas del analista (144 h × L 150) | 21 600 | 21 600 | 21 600 | 64 800 |
| Errores de pago evitados (24 quincenas × L 400) | 9 600 | 9 600 | 9 600 | 28 800 |
| **Beneficio total** | **31 200** | **31 200** | **31 200** | **93 600** |
| Beneficio neto (beneficio − costo) | −8 520 | 13 480 | 14 480 | **19 440** |
| Beneficio neto acumulado | −8 520 | 4 960 | 19 440 | |

Con estos supuestos, la inversión se recupera durante el segundo año (alrededor del mes 20) y el retorno sobre la inversión a tres años es de 26 % (L 19 440 ÷ L 74 160). El costo de hospedaje puede bajar entre 30 % y 40 % con un compromiso de uso de uno a tres años (Savings Plans o instancias reservadas). Hay además beneficios no cuantificados: menor riesgo de reclamos laborales, evidencia ante auditorías, información diaria para los supervisores y no tener que comprar, mantener ni reponer un servidor propio. Si el ahorro real fuera un 25 % menor que el estimado, el beneficio a tres años (L 70 200) quedaría cerca del punto de equilibrio; por eso el piloto debe medir la línea base real antes de pasar a producción.

# 8. Riesgos, seguridad y continuidad

## 8.1 Matriz de riesgos

Probabilidad (P) e impacto (I) en escala de 1 a 5; nivel = P × I. Un nivel de 12 o más se considera prioritario.

Table: Tabla 17. Matriz de riesgos

| N.º | Riesgo | P | I | Nivel | Respuesta | Responsable |
|---|---|---|---|---|---|---|
| R1 | Resistencia del personal al control diario | 3 | 4 | 12 (alto) | Mitigar: reglas publicadas, piloto en paralelo, canal para diferencias | Jefa RR. HH. |
| R2 | Caída del servidor Odoo | 2 | 5 | 10 | Mitigar: respaldos automáticos de RDS y AWS Backup, alarmas de CloudWatch, procedimiento de recuperación; el reloj conserva las marcas | Técnico TI |
| R3 | Acceso no autorizado a datos de planilla | 2 | 5 | 10 | Mitigar: roles, MFA, IAM con mínimo privilegio, HTTPS, revisión trimestral de accesos | Jefe de TI |
| R4 | Cambio de IP de una sede o del reloj corta el ADMS | 3 | 3 | 9 | Mitigar: el reloj apunta a un nombre DNS de Route 53; IP reservadas en el router; alerta si un reloj deja de reportar | Técnico TI |
| R5 | Dependencia de una sola persona que conoce el código | 3 | 3 | 9 | Mitigar: README, bitácora, repositorio y capacitación técnica | Jefe de TI |
| R6 | Error en las reglas de cálculo | 2 | 4 | 8 | Mitigar: piloto en paralelo de dos quincenas y aprobación de cada período | Analista planillas |
| R7 | Reloj falso enviando marcas por ADMS | 1 | 4 | 4 | Mitigar: validación por número de serie, VPN o IP autorizadas en el grupo de seguridad, registro de IP de origen | Jefe de TI |
| R8 | Costo de nube mayor al previsto | 2 | 2 | 4 | Mitigar: presupuesto con alertas de AWS Budgets y revisión mensual de la factura | Jefe de TI |

## 8.2 Controles de seguridad

En producción los controles se organizan en seis capas de defensa (Tabla 18). Bajo el modelo de responsabilidad compartida, AWS protege los centros de datos, el hardware y la red física, y TI administra la configuración, los accesos y los datos.

Table: Tabla 18. Seis capas de defensa en AWS

| Capa | Controles |
|---|---|
| Perímetro | AWS Shield contra denegación de servicio; WAF bloquea peticiones maliciosas y orígenes no autorizados |
| Red | Odoo y la base en subredes privadas de una VPC; grupos de seguridad; relojes por VPN o desde IP autorizadas |
| Identidad | IAM con mínimo privilegio, MFA para TI y RR. HH., tres roles dentro de Odoo |
| Datos | Cifrado en tránsito (TLS, certificados de ACM) y en reposo (KMS) en base, archivos y respaldos |
| Aplicación | Solo relojes registrados por número de serie; marcas no editables; aprobación de cada período |
| Auditoría | CloudTrail registra quién hizo qué en AWS; GuardDuty detecta amenazas; Odoo guarda el historial de cambios |

Dentro de la aplicación se aplican además estos controles:

- **Control de acceso.** Tres roles acumulativos: *Asistente de RR. HH.* (consulta marcas, importa archivos, calcula), *RR. HH. (jefatura)* (además aprueba y reabre períodos y consulta las reglas vigentes) y *Administrador* (además configura relojes, políticas y feriados). Los permisos se definen por modelo de datos y las acciones de aprobar y reabrir se validan también en el servidor. El salario por hora solo es visible para estos roles. La prueba P12 comprobó los once casos.
- **Gestión de cambios de parámetros.** Una regla de pago solo cambia cuando RR. HH. lo instruye y el Administrador lo aplica registrando la referencia de la instrucción y quién la autorizó; el sistema rechaza el cambio sin esos datos y guarda el valor anterior y el nuevo en el historial.
- **Integridad.** Las marcas no se pueden modificar ni borrar desde la aplicación; un período aprobado no se puede recalcular ni eliminar.
- **Autenticación de dispositivos.** El receptor ADMS solo acepta datos de relojes registrados por número de serie y con la opción ADMS activa; los demás reciben un rechazo y quedan en el registro del servidor.
- **Registro y auditoría.** Historial de sincronizaciones (canal, resultado, marcas, duración, usuario, IP de origen) y seguimiento de cambios de estado de cada período.
- **Protección de datos personales.** Las evidencias publicadas están anonimizadas; el número de serie del reloj no se publica. En producción las contraseñas de demostración se cambian y el acceso se hace por HTTPS.

## 8.3 Respaldos y recuperación

- **Respaldos automáticos de RDS** que permiten restaurar la base de datos a cualquier minuto de los últimos 7 días, más una copia diaria con AWS Backup, retenida 30 días y copiada a otra región.
- **Archivos de Odoo** en EFS, con copia diaria en AWS Backup.
- **Prueba de restauración** mensual en un entorno de prueba levantado con el mismo `docker-compose.yml`.
- **Objetivos:** punto de recuperación (RPO) de 5 minutos para la base de datos y tiempo de recuperación (RTO) de 1 hora en el nivel Esencial. La Tabla 19 resume la respuesta ante cada tipo de falla en el nivel de alta disponibilidad.

Table: Tabla 19. Respuesta del sistema ante fallas

| Si ocurre… | Qué hace el sistema | Impacto |
|---|---|---|
| Falla un contenedor de Odoo | Kubernetes lo reinicia; la otra réplica sigue atendiendo | Sin interrupción |
| Falla un centro de datos | La base pasa sola a su copia en la otra zona | 1 a 2 minutos |
| Cae internet en una sucursal | El reloj guarda las marcas y las reenvía al volver | 0 marcas perdidas |
| Se borra o daña información | Se restaura la base al minuto anterior al error | Minutos |
| Desastre en toda la región | Se levanta el sistema en otra región con el respaldo | Unas 4 horas |

## 8.4 Atención de incidentes

1. **Detección:** una alarma de CloudWatch avisa a TI; el estado del reloj pasa a «Error» y el historial muestra sincronizaciones fallidas; el campo *Último contacto ADMS* deja de actualizarse.
2. **Diagnóstico:** el técnico verifica la red de la sede y la VPN, el estado del servicio y las alarmas en CloudWatch, y los grupos de seguridad.
3. **Contención:** si el servidor no está disponible, el reloj sigue guardando marcas; si no hay red, se usa la importación USB.
4. **Recuperación:** restaurar el servicio o el respaldo y ejecutar *Sincronizar* para recuperar las marcas pendientes.
5. **Cierre:** registrar la causa y la solución en la bitácora. Este procedimiento se aplicó durante el desarrollo, cuando el reloj perdió la conexión al configurar el ADMS.

# 9. Indicadores (KPI)

Table: Tabla 20. Indicadores de desempeño

| Indicador | Fórmula | Línea base | Meta | Frecuencia | Responsable |
|---|---|---|---|---|---|
| Tiempo de preparación de la planilla | Horas desde el cierre del período hasta la pre-nómina aprobada | 6 h (estimada) | ≤ 1 h | Quincenal | Analista de planillas |
| Errores de pago por asistencia | Ajustes por reclamo ÷ empleados en planilla × 100 | 8,3 % (4 de 48, estimada) | 0 % | Quincenal | Jefa de RR. HH. |
| Horas de trabajo manual eliminadas | Horas del proceso anterior − horas del proceso nuevo | 0 h | ≥ 120 h por año | Mensual | Jefe de TI |
| Marcas capturadas automáticamente | Marcas con origen ADMS o TCP ÷ total de marcas × 100 | 0 % | ≥ 98 % | Semanal | Técnico TI |
| Latencia de captura | Promedio de (hora de registro en Odoo − hora de la marca) | No aplica (manual) | ≤ 60 s | Mensual | Técnico TI |
| Puntualidad | Días puntuales ÷ días laborados × 100 | Se mide en el piloto | +5 puntos en 6 meses | Mensual | Supervisores |

Los indicadores 4 y 5 se calculan directamente con los datos del sistema (campo de origen de cada marca y fecha de registro); el 6, con el reporte de incidencias. En el prototipo, la latencia medida fue de 1,6 s y el 100 % de las marcas del reloj real se capturó sin intervención manual. La línea base de los indicadores 1 y 2 se medirá con datos reales durante la fase de preparación (Tabla 12).

**Gobierno de los indicadores.** El jefe de TI consolida los indicadores cada mes y los presenta a la Gerencia Administrativa junto con la jefa de RR. HH. (Tabla 8), lo que da seguimiento al objetivo MEA01 de COBIT 2019 (supervisión del desempeño). Para la gerencia, el tablero mensual resume cuatro: tiempo de planilla, errores de pago, marcas capturadas y puntualidad.

# 10. Conclusiones y recomendaciones

## 10.1 Conclusiones

1. **El problema era de integración, no de falta de sistemas.** La organización ya tenía un reloj biométrico confiable; el riesgo estaba en el traslado manual de sus datos. AsistenciaERP elimina ese traslado, de modo que la información de asistencia llega íntegra y correcta: lo que marcó el reloj es lo que se paga.
2. **Los objetivos 1, 2 y 3 se cumplieron en el prototipo.** Las marcas llegan solas a Odoo (1,6 s con el reloj real), el cálculo coincidió al 100 % con una verificación independiente y la integridad de los datos se comprobó con pruebas de acceso. Se aprobaron 13 de 13 pruebas.
3. **La propuesta original se cumplió, con una decisión justificada.** La sincronización en tiempo real se logró con el protocolo ADMS del propio reloj. El único cambio fue usar Odoo local para el prototipo, por las limitaciones técnicas explicadas en la sección 4.2; la arquitectura de producción sí es en la nube, en AWS.
4. **La solución es viable y de costo moderado.** No requiere licencias ni hardware nuevo. Con hospedaje en AWS en el nivel Esencial, la inversión se recupera durante el segundo año, y la organización deja de depender de un servidor propio.
5. **La continuidad está pensada desde el diseño.** Tres vías de captura con deduplicación, la memoria del reloj y los respaldos permiten que ninguna marca se pierda ante fallas de red o del servidor. Se comprobó durante el desarrollo, con un corte real de red.

## 10.2 Recomendaciones y siguientes pasos

1. **Aprobar el piloto** de dos quincenas en el área de bodega a partir de enero de 2027, en paralelo con el proceso actual.
2. **Medir la línea base real** de tiempo y errores durante la preparación, para reemplazar las estimaciones de este informe.
3. **Desplegar el nivel Esencial en AWS** antes del piloto, con HTTPS, respaldos automáticos, alarmas y la VPN o lista de IP autorizadas para el reloj. Pasar a alta disponibilidad al conectar sucursales.
4. **Conectar las sucursales** en el segundo trimestre de 2027 con alta disponibilidad y VPN, y **ampliar el módulo** con permisos, vacaciones e incapacidades (justificación de ausencias) y con la integración a la nómina legal completa.
5. **Documentar y transferir el conocimiento** al técnico de TI para reducir la dependencia de una sola persona.

# Referencias

Amazon Web Services. (s. f.-a). *AWS Well-Architected Framework*. Recuperado el 8 de diciembre de 2026, de https://docs.aws.amazon.com/wellarchitected/latest/framework/welcome.html

Amazon Web Services. (s. f.-b). *AWS Pricing Calculator*. Recuperado el 8 de diciembre de 2026, de https://calculator.aws/

AXELOS. (2019). *ITIL Foundation: ITIL 4 edition*. TSO.

Congreso Nacional de Honduras. (1959). *Código del Trabajo* (Decreto N.º 189-1959). La Gaceta.

COSO. (2013). *Internal control — Integrated framework*. Committee of Sponsoring Organizations of the Treadway Commission.

Docker Inc. (s. f.). *Docker Compose overview*. Recuperado el 8 de diciembre de 2026, de https://docs.docker.com/compose/

Fanani, F. (s. f.). *pyzk: Unofficial library of zkteco fingerprint attendance machine* [Software]. GitHub. Recuperado el 8 de diciembre de 2026, de https://github.com/fananimi/pyzk

International Organization for Standardization. (2022). *Information security, cybersecurity and privacy protection — Information security management systems — Requirements* (ISO/IEC 27001:2022).

ISACA. (2018). *COBIT 2019 framework: Governance and management objectives*. ISACA.

Odoo S.A. (2024). *Odoo 17.0 documentation*. Recuperado el 8 de diciembre de 2026, de https://www.odoo.com/documentation/17.0/

PostgreSQL Global Development Group. (2024). *PostgreSQL 16 documentation*. Recuperado el 8 de diciembre de 2026, de https://www.postgresql.org/docs/16/

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Anexos

**Acceso para la revisión.** Repositorio con el código, la bitácora y las evidencias: https://github.com/fj-23/asistencia-erp. Usuario de prueba: `rrhh.demo`, contraseña `Demo2026!` (instancia local levantada con `docker compose up -d`, según el README). Video de demostración: [pegar aquí el enlace del video].

## Anexo A. Manual de usuario breve

**Ingreso.** Abrir el navegador en la dirección del servidor (en el prototipo, http://localhost:8069) e ingresar con usuario y contraseña. Usuarios de prueba: `jefa.rrhh`, `asistente.rrhh` y `rrhh.demo`, todos con contraseña `Demo2026!` (Tabla 9).

**Calcular una quincena (Asistente de RR. HH.).**

1. Menú *AsistenciaERP → Operación → Pre-nómina → Nuevo*.
2. Escribir el nombre del período (por ejemplo, «1.ª quincena de enero 2027») y las fechas *Desde* y *Hasta*.
3. Presionar **Calcular**. Revisar la pestaña *Resumen por empleado* y, ante cualquier duda, la pestaña *Detalle diario*.
4. Revisar en especial las filas en rojo (ausencias) y en amarillo (tardanzas y marcas incompletas).
5. Avisar a la jefatura de RR. HH. que el período está listo para aprobar.

**Aprobar (RR. HH.).** Abrir el período calculado y presionar **Aprobar planilla**. Después de aprobado no se puede recalcular; si hay que corregir, RR. HH. lo reabre con **Reabrir** y queda registrado en el historial.

**Cambiar una regla de pago (RR. HH. instruye, Administrador aplica).**

1. RR. HH. revisa las reglas vigentes en *Reportes → Reglas vigentes* y envía la instrucción por escrito (memorando, correo o ticket) con un número de referencia.
2. El Administrador abre *Configuración → Políticas de jornada*, cambia el valor (por ejemplo, el factor del nivel 2), escribe la referencia en *Instrucción de RR. HH.*, elige quién autorizó y guarda.
3. El historial de la política muestra el cambio. Los períodos ya aprobados no se modifican; el cambio aplica en el siguiente cálculo.

**Registrar un feriado (Administrador).** *Configuración → Feriados → Nuevo*: fecha y nombre. La Semana Morazánica se registra cada año según el decreto vigente.

**Atender un reclamo.** Abrir el período, pestaña *Detalle diario*, filtrar por el empleado y mostrarle la hora exacta de entrada y salida de cada día. Para ver la marca original: *Operación → Marcas del reloj*.

**Cargar marcas por USB (contingencia).** En el reloj: *Menú → Pen Drive → Descargar → Registros de asistencia*. En Odoo: *Operación → Importar marcas (USB/CSV)*, elegir el archivo `attlog.dat` y presionar **Importar**. Las marcas repetidas se ignoran.

**Configurar un reloj nuevo (Administrador).**

1. *Configuración → Relojes biométricos → Nuevo*: nombre, IP y puerto (4370).
2. **Probar conexión** (lee modelo, serie y firmware) e **Importar usuarios del reloj**.
3. Para tiempo real, marcar *Recibir por ADMS* y, en el reloj, *Menú → Comm. → Config. servidor nube*: modo ADMS, dirección = IP del servidor y puerto 8069 en el prototipo; en producción, el nombre DNS del sistema en AWS, con el reloj conectado por VPN o desde una IP autorizada.
4. En cada empleado, pestaña *Asistencia y pre-nómina*: verificar el *ID en reloj biométrico* y el *salario por hora*.

## Anexo B. Evidencias de pruebas

Las evidencias completas están en la carpeta `evidencias/` del repositorio https://github.com/fj-23/asistencia-erp:

- `instalacion.log`: registro de la instalación del módulo (prueba P1).
- `prueba_verificacion_calculo.txt`: salida del recálculo independiente (prueba P3).
- `prueba_f19_conexion_anonimizada.txt`: conexión TCP con el reloj real (pruebas P6 y P7).
- `prueba_adms_tiempo_real.txt`: secuencia ADMS y marca en vivo (prueba P11).
- `prueba_roles_reglas.txt`: permisos de los tres roles y cálculo con feriado (pruebas P12 y P13).
- `capturas/`: quince capturas del prototipo, generadas automáticamente con `scripts/capturas.py`.
- `BITACORA.md`: registro cronológico de decisiones, incidentes y pruebas del proyecto.

## Anexo C. Estructura del código fuente

Table: Tabla 21. Archivos principales del módulo

| Archivo | Contenido |
|---|---|
| `controllers/adms.py` | Receptor ADMS: rutas `/iclock/cdata`, `/iclock/getrequest` y `/iclock/devicecmd` |
| `models/dispositivo.py` | Reloj, conexión por pyzk, sincronización, tarea programada e historial |
| `models/marca.py` | Marca no editable, registro con deduplicación y zona horaria, lectura de archivos |
| `models/politica.py` | Política de jornada |
| `models/prenomina.py` | Pre-nómina, reglas de cálculo por día, resumen y montos |
| `models/hr_employee.py` | Extensión de la ficha del empleado |
| `security/` | Grupos de usuarios y permisos por modelo |
| `views/` | Pantallas en XML: listas, formularios, gráficos, tablas dinámicas y menús |
| `wizard/importar_marcas.py` | Importación de archivo USB o CSV |
| `scripts/` | Prueba del reloj, datos simulados, carga de demostración, verificación y capturas |

## Anexo D. Declaración de uso de inteligencia artificial

En cumplimiento de la sección 7.1 de los lineamientos del proyecto, declaro que utilicé **Claude (Anthropic)**, mediante la aplicación Claude Code, como asistente para:

- Evaluar la viabilidad del proyecto y planificar el trabajo.
- Generar y depurar el código del módulo de Odoo, los scripts de prueba y la configuración de Docker.
- Diagnosticar problemas del entorno (Docker en Windows, firewall) y de comunicación con el reloj.
- Redactar el borrador de este informe, la bitácora y la presentación ejecutiva.

Las pruebas con el reloj ZKTeco F19 se realizaron con el equipo real del autor. Revisé, ejecuté y verifiqué el contenido entregado, y soy responsable de él. El historial de commits del repositorio indica la participación de la herramienta.

## Anexo E. Capturas adicionales del prototipo

![Figura 8. Historial de sincronización con intentos exitosos y fallidos.](../evidencias/capturas/03_historial_sincronizacion.png){width=12.5cm}

![Figura 9. Marcas del reloj, no editables.](../evidencias/capturas/04_marcas_inmutables.png){width=12.5cm}

![Figura 10. Política de jornada diurna.](../evidencias/capturas/05_politica_jornada.png){width=12.5cm}

![Figura 11. Detalle diario de la pre-nómina.](../evidencias/capturas/07_prenomina_detalle_diario.png){width=12.5cm}

![Figura 12. Ficha de empleado con la pestaña Asistencia y pre-nómina.](../evidencias/capturas/12_empleado_asistencia.png){width=12.5cm}
