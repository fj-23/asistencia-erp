# Guion del video de demostración — AsistenciaERP

**Duración objetivo:** 4 min 45 s (máximo 5 min) · **Formato:** grabación de pantalla con tu voz; el reloj F19 aparece en cámara en la escena 1.

> La idea del video: **mostrar que funciona**, no explicar todo. La explicación larga va en la presentación. Cada escena prueba una afirmación del informe.

---

## 1. Preparación (antes de grabar, unos 15 min)

### 1.1 Sistema

Levantar Odoo (en la carpeta del proyecto):

```bash
docker.exe compose up -d
```

Dejar la quincena de prueba en estado *Calculado*, con los usuarios por rol:

```bash
docker.exe compose exec -T odoo python3 /mnt/scripts/cargar_demo.py
```

### 1.2 Reloj F19 (ADMS)

- [ ] El reloj encendido y conectado. **Hoy a las 22:20 no respondía** (sin ping a 192.168.40.201 y el estado en Odoo es «Error»): revisa el cable o la corriente.
- [ ] Tu PC sigue con la IP **192.168.40.163**. Si cambió, actualiza en el reloj *Menú → Comm. → Config. servidor nube*.
- [ ] En Odoo, *Configuración → Relojes biométricos → F19*: el campo **Último contacto ADMS** debe actualizarse cada pocos segundos (recarga la página para verlo).
- [ ] Haz una marca de prueba antes de grabar y confirma que aparece.

### 1.3 Navegador (tres sesiones, una por rol)

| Ventana | Usuario | Contraseña |
|---|---|---|
| Chrome normal | `admin` | `admin` |
| Chrome incógnito | `asistente.rrhh` | `Demo2026!` |
| Edge (u otro perfil) | `jefa.rrhh` | `Demo2026!` |

- Dirección: `http://localhost:8069`. Zoom del navegador al 110 % para que se lea en el video.
- Cierra notificaciones, WhatsApp y pestañas personales.

### 1.4 Privacidad

- El reloj tiene **5 usuarios reales**. En la lista de marcas usa siempre el filtro **«ADMS (tiempo real)»** o **«Desde archivo»**, para que solo aparezcan tu marca y los empleados ficticios.
- **No muestres el número de serie** del reloj: en la ficha del reloj, baja directo a la sección ADMS o tapa ese campo al editar.

### 1.5 Grabación

- **OBS Studio** (gratis): una fuente «Captura de pantalla» más una «Cámara» pequeña en una esquina apuntando al reloj. Alternativa: **Win + Alt + R** (Xbox Game Bar) para la pantalla, y el celular grabando la huella para insertarla después.
- Resolución 1920×1080. Ten el guion abierto en otra pantalla o impreso.

---

## 2. Escenas

### Escena 0 — Presentación y propósito · 0:00 a 0:40

**Pantalla:** portada de la presentación (diapositiva 1).

> «Soy Francisco Josué Torres García, de la clase de Fundamentos de Administración de Tecnologías de Información.
>
> Las tecnologías de información existen para gestionar y brindar información. Pero no cualquier información: datos íntegros y correctos. Ese es el propósito de AsistenciaERP, un módulo para Odoo que automatiza la asistencia y la pre-nómina: que no quede ninguna duda sobre la integridad de las marcas de los empleados.
>
> Al automatizarlo, la conexión con el reloj biométrico es inmediata e independiente del usuario: nadie descarga, copia ni transcribe una marca. En este video lo muestro funcionando con un reloj real.»

*Tono: esta es la idea central del video; dila despacio y con pausas entre los tres párrafos.*

### Escena 1 — Problema y arquitectura · 0:40 a 1:00

**Pantalla:** diapositiva 2 (dos caminos de hoy) unos 10 s, después la diapositiva 4 (diagrama general).

> «Hoy los registros se descargan por USB o con un software gratuito, se pasan a Excel o PDF y se procesan a mano: en cada paso manual los datos pueden perder integridad. Con AsistenciaERP, cada reloj envía sus marcas a Odoo por el protocolo ADMS. En producción el sistema corre en AWS, en dos centros de datos y con respaldos; el prototipo que van a ver corre en mi equipo con Docker.»

### Escena 2 — Huella en tiempo real · 1:00 a 1:55  ⭐ la más importante

**Pantalla (admin):** *AsistenciaERP → Operación → Marcas del reloj*, filtro **ADMS (tiempo real)**. Se ve la cámara con el reloj.

1. Señala la lista: «Estas son las marcas que llegaron por ADMS.»
2. **Pon la huella en cámara.** Di la hora en voz alta: «Son las 9 y 14 con 20 segundos.»
3. Recarga la lista (F5). Aparece la marca nueva con tu nombre y la hora.

> «La huella llegó sola a Odoo. En las pruebas medí 1,6 segundos desde el reloj hasta la base de datos. Nadie descargó nada: la marca pasó del reloj a la base de datos sin que ninguna persona la tocara.»

4. Abre *Reportes → Historial de sincronización*: muestra la línea **ADMS · 1 leída · 1 nueva**.

> «Cada envío queda registrado: canal, marcas leídas, nuevas y duración. Si el reloj vuelve a mandar una marca, no se duplica: cuando conecté el ADMS, el reloj reenvió 87 marcas históricas y se guardaron cero duplicadas.»

5. Intenta borrar la marca (selecciónala → *Acción*): no hay opción de eliminar.

> «Las marcas no se pueden editar ni borrar, ni siquiera el administrador. Esto es lo que garantiza la integridad.»

### Escena 3 — Reglas y control de cambios · 1:55 a 2:45

**Pantalla (admin):** *Configuración → Políticas de jornada → Jornada diurna*.

> «Las reglas de pago son configurables: horario, tolerancia, tres niveles de hora extra con los recargos del artículo 330 del Código del Trabajo, pago doble en días de descanso y en feriados.»

1. Muestra los niveles 1,25 / 1,50 / 1,75 y los factores de descanso y feriado.
2. Abre un momento *Configuración → Feriados*: «Ya vienen los feriados de Honduras.»
3. Vuelve a la política. Cambia la **tolerancia de 10 a 15** y presiona Guardar **sin** escribir la instrucción → aparece el error.

> «Pero solo el administrador puede cambiarlas, y únicamente con la instrucción de Recursos Humanos. Si no la registro, el sistema rechaza el cambio.»

4. Escribe en *Instrucción de RR. HH.*: `Memo RRHH-2026-015`, elige *Autorizado por: Jefa de RR. HH.*, guarda. Muestra el historial a la derecha.

> «Con la referencia sí se guarda, y queda el valor anterior, el nuevo, quién lo hizo y con qué instrucción.»

5. **Revierte (puedes cortarlo en la edición):** tolerancia a 10 con `Memo RRHH-2026-016`.

### Escena 4 — Pre-nómina y roles · 2:45 a 3:50

**Pantalla (incógnito, asistente.rrhh):** *Operación → Pre-nómina → 1ª quincena diciembre 2026*.

1. Presiona **Calcular**.

> «La asistente de Recursos Humanos calcula la quincena: seis empleados, 104 marcas del 1 al 12 de diciembre, en menos de una décima de segundo.»

2. Recorre el resumen: tardanzas en amarillo, ausencias en rojo, columnas de extra por nivel y horas de descanso, total **L 30 664,81**.
3. Pestaña *Detalle diario*: busca a **Lucía Paz** y muestra un sábado trabajado (estado «Trabajó en día de descanso»).

> «Cada total se puede explicar día por día. Si un empleado reclama, se le muestra la hora exacta de su marca.»

4. Señala que **no aparece el botón Aprobar**.

> «La asistente no puede aprobar.»

**Pantalla (Edge, jefa.rrhh):** la misma pre-nómina.

5. Presiona **Aprobar planilla** → confirma. Estado *Aprobado*; muestra el mensaje en el historial.

> «La jefatura de Recursos Humanos aprueba, y desde ese momento el período queda bloqueado. Quien calcula no aprueba, y quien configura no decide.»

### Escena 5 — Reportes e integración · 3:50 a 4:15

**Pantalla (jefa.rrhh o admin):**

1. *Reportes → Análisis de pre-nómina* (gráfico de costo por empleado). Cambia a la vista de tabla dinámica y muestra el botón de descarga a Excel.
2. *Reportes → Incidencias diarias* (gráfico de tardanzas y ausencias por empleado).
3. Opcional, 5 s: la ficha de un empleado con la pestaña *Asistencia y pre-nómina*.

> «La gerencia ve el costo y la puntualidad por empleado, y todo se exporta a Excel. Además, cada día completo se registra en el módulo estándar de Asistencias de Odoo.»

### Escena 6 — Cierre · 4:15 a 4:45

**Pantalla:** diapositiva 13 (hoja de ruta) o 14 (decisión).

> «En resumen: el prototipo funciona con el reloj real, pasó 13 de 13 pruebas y elimina la transferencia manual de datos. La información de asistencia llega íntegra y correcta, que es para lo que existen las tecnologías de información. Propongo un piloto de dos quincenas en AWS por unos 40 dólares al mes, con la meta de tener la planilla en menos de una hora y cero errores de pago. El código y la documentación están en GitHub. Gracias.»

---

## 3. Después de grabar

Dejar la demo como estaba: la jefa reabre y se recalcula.

```bash
docker.exe compose exec -T odoo python3 /mnt/scripts/prueba_roles_reglas.py
```

(La prueba reabre y deja el período en *Calculado*). Otra opción es que, como `jefa.rrhh`, presiones **Reabrir** y luego **Calcular**.

- Verifica que la tolerancia quedó en **10**.
- Sube el video (YouTube **no listado** o Google Drive con enlace de lectura) y pega el enlace en la entrega y en el README.
- Nombre sugerido del archivo: `709_ProyectoFinal_Torres_Garcia_video.mp4`.

## 4. Si algo falla durante la grabación

| Problema | Solución rápida |
|---|---|
| La marca no aparece | Espera 5 s y recarga; revisa *Último contacto ADMS*. Si no hay contacto, usa el botón **Sincronizar marcas** de la ficha del reloj (lectura TCP) y dilo: «este es el canal de respaldo». |
| El reloj no responde | Graba la escena 2 con la importación USB (*Operación → Importar marcas*, archivo `scripts/attlog_simulado.dat`) y menciona que la prueba en vivo quedó en la evidencia P11. |
| Las horas salen corridas 6 h | La zona horaria del navegador o del usuario no es Honduras: *Preferencias → Zona horaria → America/Tegucigalpa*. |
| Odoo no abre | `docker.exe compose up -d` y espera 20 s. Si Docker Desktop no arranca: `bash scripts/reiniciar_docker.sh`. |
