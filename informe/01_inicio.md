::: {custom-style="Portada"}
[Insertar aquí el logo de CEUTEC]

**CENTRO UNIVERSITARIO TECNOLÓGICO (CEUTEC)**

709 Fundamentos de Administración de Tecnologías de Información

Período académico 2026 Q4
:::

::: {custom-style="PortadaTitulo"}
AsistenciaERP: del reloj biométrico a la planilla, en tiempo real y en la nube
:::

::: {custom-style="Portada"}
Informe técnico del Proyecto Tecnológico Final

Módulo de automatización de asistencia y pre-nómina para Odoo 17, desplegado en Amazon Web Services

**Integrante**

Francisco Josué Torres García — N.º de cuenta 61221007

**Docente**

Yoni Moreles

Tegucigalpa, Honduras, 9 de diciembre de 2026
:::

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

::: {custom-style="TituloIndice"}
Índice
:::

```{=openxml}
<w:p><w:r><w:fldChar w:fldCharType="begin" w:dirty="true"/></w:r><w:r><w:instrText xml:space="preserve"> TOC \o "1-1" \h \z \u </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>Haga clic derecho aquí y elija «Actualizar campo» para generar el índice.</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p>
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```

# Resumen ejecutivo

**Problema.** En Distribuidora Comercial del Valle, S.A., los empleados registran su entrada y salida en un reloj biométrico ZKTeco F19, pero la planilla se calcula en otro lugar. Entre ambos hay un proceso manual: descargar las marcas, ordenarlas en Excel, emparejar entradas y salidas, calcular tardanzas, horas extra y ausencias, y digitar los totales. Se estima que este trabajo consume unas 6 horas del analista de planillas por quincena, genera alrededor de 4 reclamos de pago por período y no deja pista de auditoría: cualquier persona con el archivo puede cambiar un dato sin que quede registro.

**Solución.** Se desarrolló **AsistenciaERP**, un módulo propio para Odoo 17 Community (ERP de código abierto) que recibe las marcas del reloj de forma automática y aplica las reglas de la jornada laboral para producir la pre-nómina de cada período. El reloj envía cada marca a Odoo en el momento en que ocurre mediante el protocolo ADMS de ZKTeco; como respaldo, Odoo consulta el reloj cada 5 minutos por la red y, si no hay red, se puede importar el archivo que el reloj descarga por USB. Las marcas no se pueden editar ni borrar; la asistente de RR. HH. calcula, la jefatura de RR. HH. aprueba y solo el administrador cambia las reglas, por instrucción de RR. HH. Un período aprobado queda bloqueado. En producción el sistema corre en AWS, con Kubernetes en dos zonas de disponibilidad, respaldos automáticos y seis capas de seguridad.

**Resultados del prototipo.** El prototipo funciona de punta a punta con el reloj real de la organización: una huella quedó registrada en Odoo **1,6 segundos** después de marcarse; el historial de 87 marcas del reloj se sincronizó en 0,3 segundos sin duplicados, y el cálculo de una quincena de prueba (6 empleados, 124 marcas) tomó 0,06 segundos y coincidió en el 100 % de los casos con un recálculo independiente. Se aprobaron 13 de 13 pruebas documentadas, incluidas las de roles y feriados.

**Inversión y beneficio.** Odoo Community y las librerías usadas son software libre y el reloj ya existe, por lo que no hay costo de licencias. El costo total de propiedad estimado a tres años, con hospedaje en Amazon Web Services (AWS) en un nivel básico, es de **L 74 160**, principalmente hospedaje e implementación. El beneficio estimado (horas de trabajo manual liberadas y errores de pago evitados) es de **L 31 200 por año**, con lo que la inversión se recupera durante el segundo año.

**Resultado esperado.** Reducir el tiempo de preparación de la planilla de 6 horas a menos de 1 hora por quincena, llevar los errores de pago por marcas a cero y disponer de información diaria de puntualidad. Se recomienda aprobar un piloto de dos quincenas en AWS, nivel Esencial (unos US$ 40 al mes), a partir de enero de 2027 y en paralelo con el proceso actual.

# 1. Introducción y objetivos

## 1.1 Contexto

Las tecnologías de información existen para gestionar y brindar información, pero no cualquier información: datos íntegros y correctos. La administración de TI no consiste en instalar herramientas, sino en usarlas para generar valor, reducir riesgos y apoyar las decisiones de la organización. Este proyecto aplica ese principio a un proceso concreto y frecuente en las empresas hondureñas: el paso de los registros de asistencia de un reloj biométrico al cálculo de la planilla.

Muchas organizaciones ya invirtieron en relojes biométricos y en sistemas administrativos, pero los mantienen aislados. El resultado es que la información más confiable que tienen (la huella del empleado, con su fecha y hora) termina copiada a mano en hojas de cálculo antes de convertirse en pago. AsistenciaERP elimina ese paso integrando el reloj directamente con el ERP: al automatizarlo, la conexión con el biométrico es inmediata e independiente del usuario, y no queda lugar a dudas sobre la integridad de las marcas.

La organización usada como caso es **Distribuidora Comercial del Valle, S.A.**, un nombre ficticio con giro real, conforme a la sección 7.2 de los lineamientos del proyecto. El hardware, el software y las pruebas son reales: el prototipo se conectó al reloj ZKTeco F19 del autor. Las cifras del diagnóstico de la situación actual son estimaciones razonadas para un proceso típico y se indican como tales; la sección 9 explica cómo se medirá la línea base real durante el piloto.

## 1.2 Objetivo general

Automatizar el flujo de información entre el reloj biométrico ZKTeco F19 y el sistema administrativo de Distribuidora Comercial del Valle, mediante un módulo integrado en Odoo 17 que capture las marcas en tiempo real y calcule la pre-nómina, para eliminar la transferencia manual de datos, reducir errores de pago y garantizar la trazabilidad de la información de asistencia.

## 1.3 Objetivos específicos (SMART)

1. **Capturar** el 100 % de las marcas del reloj en Odoo sin intervención manual, con una demora menor a 60 segundos por marca, verificable en el prototipo al 9 de diciembre de 2026. *(Logrado: 1,6 s.)*
2. **Calcular** automáticamente las horas trabajadas, las horas extra, las llegadas tardías y las ausencias de un período de pago, con resultados idénticos a un recálculo independiente en al menos el 95 % de los empleados del escenario de prueba, al 9 de diciembre de 2026. *(Logrado: 100 %.)*
3. **Asegurar** la integridad de los datos de asistencia mediante marcas no editables, tres roles con permisos diferenciados y aprobación del período, comprobado con pruebas de acceso documentadas antes de la entrega final. *(Logrado.)*
4. **Reducir** el tiempo de preparación de la planilla de 6 horas a 1 hora o menos por quincena durante el piloto de enero de 2027, medido por el analista de planillas.
5. **Disponer** de al menos cuatro indicadores de desempeño con fórmula, línea base y meta, calculables desde la información que registra el sistema, antes del inicio del piloto.

## 1.4 Alcance

**Incluye:**

- Módulo de Odoo `asistencia_erp`: registro de relojes, marcas, políticas de jornada, pre-nómina por período, roles y reportes.
- Integración con relojes ZKTeco por tres vías: ADMS (envío en tiempo real), lectura por red TCP (puerto 4370) e importación de archivo USB.
- Reglas de jornada configurables: horario, tolerancia, almuerzo, horas de jornada, tres niveles de hora extra por franja horaria, recargo por día de descanso y por feriado, días laborales y calendario de feriados.
- Reportes de costo por empleado, incidencias diarias e historial de sincronizaciones.
- Entorno reproducible con Docker, código versionado en GitHub y documentación (bitácora, README y este informe).

**No incluye:**

- El cálculo de la nómina legal completa (IHSS, RAP, ISR, décimo tercer y décimo cuarto mes). El módulo oficial de nómina de Odoo pertenece a la edición Enterprise; AsistenciaERP entrega la pre-nómina que alimenta ese cálculo.
- Permisos, vacaciones e incapacidades (justificación de ausencias), previstos para una fase posterior.
- Turnos rotativos o nocturnos con reglas propias, aunque el diseño admite varias políticas.
- La compra de hardware nuevo y el despliegue en AWS, que forman parte del plan de implementación.

## 1.5 Supuestos y limitaciones

- El reloj se comunica con el servidor por la red local o, en producción, por internet hacia AWS mediante VPN o desde IP autorizadas.
- La hora del reloj está sincronizada con la del servidor (zona horaria de Honduras, UTC−6).
- El ID de cada empleado en el reloj se registra en su ficha de Odoo.
- El prototipo corre en un equipo local con Docker; los tiempos medidos pueden variar en producción.
- Las cifras económicas y de línea base son estimaciones del caso y deben validarse con información real de la organización.

# 2. Diagnóstico organizacional

## 2.1 Perfil de la organización

Distribuidora Comercial del Valle, S.A. es una empresa de distribución mayorista de abarrotes y productos de consumo masivo con sede central en Tegucigalpa (oficinas administrativas, bodega y patio de despacho) y planes de abrir sucursales en 2027, cada una con su propio reloj. Cuenta con **48 empleados** en cinco áreas: bodega (14), despacho y motoristas (12), ventas (10), administración y finanzas (8) y tecnología (2). La jornada es diurna, de lunes a viernes de 08:00 a 17:00 con una hora de almuerzo, y la planilla se paga de forma **quincenal**.

El **área de TI** está formada por un jefe de TI y un técnico de soporte, y reporta a la Gerencia Administrativa y Financiera. Administra la red, los equipos de usuario, el correo y el sistema administrativo. **Recursos Humanos** tiene una jefa de RR. HH. y un analista de planillas. En la recepción hay un reloj biométrico **ZKTeco F19/ID** (firmware 6.60) conectado a la red local, donde todo el personal marca su entrada y salida con huella.

## 2.2 Situación actual (AS-IS)

El proceso actual de preparación de la planilla quincenal se muestra en la Figura 1 y consta de cinco pasos:

1. **Marca.** Cada empleado pone su huella al entrar y al salir.
2. **Descarga.** Al cierre de la quincena, el analista obtiene las marcas por uno de dos caminos: (a) las descarga del reloj a una memoria USB y las lleva a su computadora, o (b) las lee por la red TCP/IP con el software gratuito del fabricante, que no calcula la planilla y exporta un reporte en Excel o PDF que se puede editar.
3. **Ordenamiento en Excel.** Copia las marcas a una hoja de cálculo, las ordena por empleado y fecha, y empareja entradas con salidas. Las marcas olvidadas o repetidas se resuelven a criterio.
4. **Cálculo manual.** Con fórmulas propias calcula horas trabajadas, llegadas tardías, horas extra y ausencias de cada empleado.
5. **Digitación.** Traslada los totales al sistema de pago, donde se calcula la planilla.

![Figura 1. Proceso actual (AS-IS) de preparación de la planilla.](diagramas/asis.png){width=15cm}

## 2.3 Problemática con evidencia

A partir del proceso descrito, se estiman los siguientes efectos (estimaciones razonadas del caso, por validar en el piloto):

Table: Tabla 1. Efectos estimados del proceso actual

| Indicador | Valor estimado | Base de la estimación |
|---|---|---|
| Tiempo del analista por quincena | 6 h | 0,5 h descarga + 3 h Excel + 2 h cálculo y revisión + 0,5 h digitación |
| Tiempo por año | 144 h | 6 h × 24 quincenas |
| Reclamos de pago por quincena | 4 | Diferencias en tardanzas u horas extra reclamadas por empleados |
| Pista de auditoría | Ninguna | El archivo de Excel se puede editar sin registro de cambios |
| Momento en que se conoce una tardanza | Al cierre de la quincena | Los datos no se revisan hasta el cálculo |

El problema de fondo no es la falta de un sistema, sino la **desconexión** entre el hardware que captura la información y el sistema donde se usa. Esa desconexión produce tres riesgos: **operativo** (errores de copia y de fórmulas que se pagan de más o de menos), **de control** (los datos fuente pasan por archivos editables, sin evidencia de alteraciones) y **de continuidad** (el proceso depende de una sola persona y de su hoja de cálculo).

## 2.4 Análisis FODA del proceso

Table: Tabla 2. Análisis FODA del proceso de asistencia y planilla

| Fortalezas | Debilidades |
|---|---|
| El reloj biométrico ya existe, funciona y está en red. | Transferencia manual de datos en cuatro de cinco pasos. |
| El personal ya está acostumbrado a marcar con huella. | Reglas de cálculo no documentadas ni uniformes. |
| TI administra la red y tiene capacidad para mantener un servidor. | Sin pista de auditoría ni segregación de funciones. |
| La gerencia tiene interés en reducir errores de pago. | Dependencia de una sola persona para la planilla. |
| **Oportunidades** | **Amenazas** |
| Odoo Community es libre y tiene una comunidad amplia. | Reclamos laborales por pagos incorrectos de horas extra. |
| El firmware del reloj soporta ADMS (envío en tiempo real). | Alteración no detectada de registros de asistencia. |
| Indicadores diarios de puntualidad para los supervisores. | Resistencia del personal a un control más inmediato. |
| Base para integrar nómina completa y más sedes. | Pérdida de datos si el archivo o el equipo del analista fallan. |

## 2.5 Alineación estratégica

La solución apoya tres objetivos de la organización:

- **Control interno y cumplimiento.** La planilla es uno de los mayores gastos de una distribuidora; asegurar que se paga exactamente lo trabajado, con evidencia verificable, reduce el riesgo de pagos indebidos y de reclamos ante la Secretaría de Trabajo.
- **Eficiencia operativa.** Liberar alrededor de 144 horas al año del analista de planillas para tareas de mayor valor, como el análisis de ausentismo o la gestión de permisos.
- **Crecimiento.** Con el sistema en AWS, abrir una sucursal es apuntar su reloj al servidor, sin comprar servidores ni licencias.
- **Gestión del desempeño.** Dar a los supervisores de bodega y despacho información diaria de puntualidad, importante en una operación donde la hora de salida de los camiones depende de que el personal esté completo.

# 3. Marco de referencia

Los marcos se aplican de forma concreta: cada práctica se relaciona con un elemento verificable del prototipo.

## 3.1 COBIT 2019

COBIT 2019 (ISACA, 2018) organiza el gobierno y la gestión de TI en objetivos. Se aplicaron tres:

- **DSS06 — Controles de procesos de negocio gestionados.** Este objetivo busca que la información de los procesos de negocio sea íntegra y precisa. En AsistenciaERP se refleja en: (a) marcas no editables ni eliminables, ni siquiera por el administrador; (b) restricción de unicidad en la base de datos que impide registrar dos veces la misma marca; (c) aprobación formal de cada período, tras la cual no se puede recalcular; y (d) aceptación de datos por ADMS solo desde relojes registrados por número de serie.
- **BAI03 — Soluciones identificadas y construidas gestionadas.** Exige diseñar, construir y probar las soluciones de forma controlada. Se aplicó con requisitos documentados (sección 4.5), trece pruebas con resultado registrado (sección 5.3), código versionado en un repositorio Git y una bitácora de decisiones.

- **DSS04 — Continuidad gestionada.** La arquitectura en AWS define objetivos de recuperación (RPO de 5 minutos), base de datos con copia en espera en otra zona, respaldos copiados a otra región y prueba de restauración mensual (sección 8.3).

## 3.2 COSO — Control interno

El marco integrado de control interno de COSO (2013) define cinco componentes. Dos se aplicaron directamente:

- **Actividades de control.** Segregación de funciones en tres roles: el *Asistente de RR. HH.* calcula la pre-nómina, *RR. HH. (jefatura)* la aprueba y el *Administrador* es el único que cambia los parámetros, y solo con la referencia de una instrucción de RR. HH. Así nadie puede definir una regla y aplicarla a su conveniencia. Además, las reglas de cálculo son las mismas para todos los empleados y están parametrizadas, no escondidas en fórmulas de una hoja de cálculo.
- **Información y comunicación.** Los reportes de incidencias y de costo, el detalle diario por empleado y el historial de cambios de cada período permiten que la información llegue a quien la necesita y que cualquier total pueda explicarse.

## 3.3 ISO/IEC 27001

De la norma ISO/IEC 27001:2022 (ISO, 2022) se tomaron controles de su Anexo A:

- **Control de acceso (A.5.15) y derechos de acceso (A.5.18):** tres grupos de seguridad con permisos mínimos sobre cada modelo de datos.
- **Registro de eventos (A.8.15):** cada sincronización queda registrada con fecha, canal, resultado, número de marcas, duración y usuario.
- **Protección de registros (A.5.33):** las marcas de asistencia son registros que no se pueden modificar.
- **Respaldo (A.8.13) y uso de criptografía (A.8.24):** respaldos automáticos cifrados con KMS y tráfico cifrado con TLS en AWS (secciones 8.2 y 8.3).
- **Privacidad y protección de datos personales (A.5.34):** las evidencias publicadas en el repositorio se anonimizaron y el número de serie del reloj, que actúa como credencial, no se publicó.

## 3.4 ITIL 4

De ITIL 4 (AXELOS, 2019) se aplicó la práctica de **habilitación del cambio**: todo cambio al módulo queda registrado en el historial de Git con su descripción, y el entorno se despliega de forma reproducible con Docker Compose, lo que permite probar un cambio en una copia antes de llevarlo a producción. La misma práctica se aplica a los parámetros de pago: el administrador solo puede cambiarlos con la referencia de una instrucción de RR. HH., y el sistema guarda el valor anterior y el nuevo. Además, la sección 8.4 sigue la práctica de **gestión de incidentes** (detección, diagnóstico, contención, recuperación y cierre). El plan de implementación (sección 6) incluye además un piloto en paralelo, que es la forma de reducir el riesgo de un cambio con impacto en el pago de las personas.

```{=openxml}
<w:p><w:r><w:br w:type="page"/></w:r></w:p>
```
