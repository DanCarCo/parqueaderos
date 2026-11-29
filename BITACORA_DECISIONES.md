# Bitácora de decisiones – Simulación de parqueaderos Supercentro

Aquí se registran las decisiones de modelado y análisis que el enunciado no fija.
Cada entrada indica qué se decidió, qué alternativas había y por qué se eligió esa.
El código cita estas entradas como `D-xx`.

| Campo | Valor |
|---|---|
| Curso | Diplomado en Simulación – Módulo 4, Actividad didáctica 2 |
| Fecha de inicio | 2026-11-27 |
| Fuentes revisadas | `Instrucciones.pdf`, guías DG M1–M4, HTML "Módulo 4 Completo" y "Evaluación Final y V&V" |

---

## Registro

### D-01 · Herramienta: Python propio en lugar de SimPy
- **Decisión:** programar el simulador con Python, NumPy y Matplotlib, sin SimPy.
- **Alternativas:** SimPy, Excel, el código MM1 del módulo tal cual.
- **Razón:** el material del curso programa la M/M/1 "a mano" (variables TPLL/TPS). Hacerlo igual deja ver la lógica en la sustentación y evita una dependencia más. Las rutinas del módulo se reescribieron como funciones para poder correr miles de réplicas.

### D-02 · Reparto del 55 % entre lentos y muy lentos
- **Decisión:** 27,5 % lentos y 27,5 % muy lentos.
- **Problema:** el enunciado solo dice que "el resto son lentos o muy lentos".
- **Razón:** sin más información, lo neutral es repartirlo por partes iguales. El material del docente usa el mismo reparto.
- **Control:** el análisis de sensibilidad prueba 40/15 y 15/40 (`calibracion_sensibilidad.csv`). Cambiar el reparto mueve Wq entre −13 % y +19 %, así que el supuesto importa y queda documentado.

### D-03 · Cómo se interpretan las columnas de la tabla
- **Decisión:** cada cajero es una fila M/M/1 independiente con usuarios mezclados. Para cada usuario que llega:
  1. el tipo se elige con las proporciones 25/20/27,5/27,5;
  2. el tiempo desde la llegada anterior es Exp(media de llegada de su tipo);
  3. el uso del cajero es Exp(media de servicio de su tipo).
- **Alternativas descartadas:**
  - *Cuatro flujos de Poisson superpuestos en cada cajero* (uno por tipo): ignora los porcentajes y da ρ ≈ 3 por cajero. El sistema explotaría, cosa que el enunciado no sugiere.
  - *Cada tipo como una M/M/1 aislada* (lectura del material del docente): sirve como referencia teórica y se incluye en la validación, pero no responde la pregunta de la mezcla de usuarios en un mismo cajero.
- **Consecuencia:** tiempo medio entre llegadas por cajero = 4,65 min, servicio medio = 3,60 min y ρ = 0,774 (sistema estable). Llegadas y servicio son hiperexponenciales (SCV 1,26 y 1,52), así que no hay fórmula M/M/1 exacta para la mezcla. Por eso se valida con casos puros M/M/1 y con la aproximación de Kingman (D-13).

### D-04 · Disciplina de la fila
- FIFO, sin cambio de fila ni deserción, como dice el enunciado. La "velocidad de atención inmediata por evento y clic" significa que el cajero no agrega tiempo propio: todo el servicio es la interacción del usuario.

### D-05 · Horizonte de cada réplica: 720 min
- **Decisión:** una jornada de 12 h (10:00–22:00) que arranca con el sistema vacío.
- **Alternativas:** 480 min (ejemplo del módulo) o corridas muy largas (no terminales).
- **Razón:** es la jornada real de un centro comercial y deja ver el transitorio de la apertura (punto E). En las pruebas piloto, con 480 min casi toda la corrida era transitoria.
- **Qué es una réplica:** cada réplica es **un día de operación independiente**, con números aleatorios distintos, de una salida completa (3 cajeros).
- **Por qué no 480 min:** la fila tarda unas 5 horas (300 min, ver D-09) en llegar a su nivel normal. En una corrida de 8 h quedarían apenas 3 h de comportamiento estable.
- **Por qué no corridas continuas de varios días:** el sistema real se vacía cada noche, así que modelarlo como una jornada que empieza vacía es más fiel. Además permite ver en la misma corrida el arranque de la mañana (punto E) y varias horas de régimen estable (puntos A–C).

### D-06 · Semillas reproducibles
- Semilla maestra `20261127`. Cada experimento usa `SeedSequence([semilla, id])` y genera una secuencia independiente por réplica. Correr `python main.py` otra vez da exactamente los mismos números.

### D-07 · Estudio piloto de 1000 réplicas
- Se usó el mismo tamaño del ejemplo del módulo (1000 réplicas) para tener una curva de media acumulada larga y clara.

### D-08 · Número de réplicas por la técnica de la media acumulada
- **Variable:** Wq promedio de la salida en cada réplica. Es la variable más ruidosa y la que decide el caso. TS (tiempo de atención) se analiza aparte.
- **Regla:** n = máximo entre
  (a) la primera réplica desde la cual la media acumulada no vuelve a salir de ±2 % del valor final, y
  (b) las réplicas necesarias para que el semiancho del IC95 sea ≤ 5 % de la media, n = (t·s / 0,05·x̄)².
  El resultado se redondea a la decena superior.
- **Resultado:** Wq → 310 (estabilidad) y 210 (precisión); TS → 4 y 5. **Se usa n = 310.**
- **Cómo se lee el 310:** la media acumulada del piloto termina en 13,33 min, así que la banda de ±2 % va de 13,06 a 13,60 min. La última vez que la curva sale de esa banda es en la réplica 310 (figura 01). La regla de precisión pide menos (210), por eso manda la de estabilidad.
- **Por qué se dimensiona con Wq y no con TS:** cada jornada tiene unos 467 usuarios, así que el promedio de TS casi no cambia de un día a otro y se estabiliza con 4–5 réplicas. La espera depende de cómo se acumulan los usuarios lentos en la fila y varía mucho más entre días. Si se hubiera usado TS, el estudio habría quedado corto justo en la variable que decide el caso.
- **Por qué ±2 % y ±5 %:** los umbrales los fijó el equipo; el enunciado no los da. Una banda de ±5 % habría pedido menos réplicas. Se eligió ±2 % porque la decisión depende de márgenes estrechos: la fila única cumple el umbral del 30 % con 29,4 % (D-17), y sin precisión suficiente no se podría afirmar que cumple. El costo es bajo, porque el estudio completo corre en unos 30 s.
- **Por qué no solo "media ± varianza":** la banda media ± varianza del módulo cambia de ancho según la escala de la variable (con Wq, la varianza ≈ 30 min² sería una banda inútil). Una banda relativa de ±2 % sí se puede comparar entre variables. Las gráficas incluyen ambas cosas.

### D-09 · Detección del transitorio: Welch + MSER-5
- **Decisión:** promediar entre réplicas la espera de los usuarios que llegan en cada tramo de 10 min (método gráfico de Welch, media móvil w = 3). El punto de corte se elige con la regla MSER-5 y se redondea a la media hora.
- **Razón:** el módulo pide eliminar "los valores iniciales por fuera de los criterios"; MSER-5 lo hace de forma objetiva y repetible. Welch sirve para comprobarlo visualmente.
- **Resultado:** **calentamiento = 300 min.** Se descartan los usuarios que llegan antes del minuto 300 y las medidas de tiempo se integran en [300, 720].
- **Observación honesta:** después del minuto 300 la curva todavía sube despacio (≈14 → 16 min). Con ρ ≈ 0,77 y servicio muy variable, el sistema tarda mucho en relajarse. El valor estable que se reporta (≈15 min) coincide con corridas largas de 5000 min (14,9 min), así que el corte es razonable.
- El mismo calentamiento se aplica a todos los escenarios. Es conservador, porque los escenarios con menos carga se estabilizan antes.

### D-10 · Criterio de decisión del equipo
- **Umbrales** (tomados de la tabla de criterios del Módulo 4 – Evaluación final):
  - Wq ≤ 5 min
  - ρ del cajero más cargado ≤ 0,85
  - Lq por fila ≤ 5 usuarios
  - P(Wq > 5 min) ≤ 30 %
- **Conservadurismo:** cada umbral se compara contra el **límite superior del IC95**, no contra la media.
- **Regla lexicográfica:**
  1. cumplir los cuatro umbrales;
  2. entre los que cumplen, el de menos cajeros (menor inversión);
  3. si hay empate, el de menor Wq.
- **Robustez:** cada escenario se repite con +10 % de demanda. La opción más barata que también cumple bajo estrés queda como **plan de contingencia**.

### D-11 · Cómo se reparte la demanda al cambiar el número de cajeros
- **Filas independientes con c cajeros:** la demanda total de la salida (3 flujos base) se divide por igual, así que cada cajero recibe 3/c del flujo base (sus tiempos entre llegadas se multiplican por c/3).
- **Fila única:** los 3 flujos base se unen en una sola fila FIFO atendida por c cajeros.

### D-12 · Escenarios evaluados
| id | Escenario | Supuesto |
|---|---|---|
| E0 | Situación actual | 3 cajeros, filas independientes |
| E1 | Fila única | Misma capacidad; una sola fila en serpentina |
| E2 | Asistencia a lentos | Tutoriales/UI/auxiliar: −25 % en el servicio de lentos y muy lentos (el material sugiere 20–30 %) |
| E3 | Pago por app / lectura de placas | −30 % de la demanda en los cajeros |
| E4 | 4 cajeros | Filas independientes |
| E5 | 4 cajeros + fila única | — |
| E6 | 5 cajeros | Filas independientes |

- Todos los escenarios usan **números aleatorios comunes** (misma semilla) para que la comparación tenga menos varianza.

### D-13 · Verificación, calibración y validación
- **Verificación:**
  - 11 pruebas unitarias (`tests/`), entre ellas una traza calculada a mano y casos extremos.
  - Acoplamiento entre dos implementaciones (Lindley vs. lista de eventos TPLL/TPS): diferencia 0.
  - Ley de Little en corridas largas: error 0,05 %.
  - Proporciones y medias de entrada simuladas vs. parámetros.
- **Calibración:**
  - No hay datos reales del Supercentro, así que no se puede ajustar contra observaciones.
  - Se hizo calibración cualitativa (trazas, revisar que el comportamiento tenga sentido) y una búsqueda en el espacio de parámetros con sensibilidad ±10 %, un parámetro a la vez. Es lo que propone el módulo (Crooks et al., 2018).
  - Parámetros más sensibles: servicio de muy lentos (efecto 47 %), llegadas de muy lentos y de lentos, y servicio de lentos.
  - **Recomendación:** medir esos tiempos en campo antes de invertir.
- **Validación:**
  - Se configura el simulador con un solo tipo de usuario (M/M/1 pura) y se compara con las fórmulas exactas (Rápido ρ = 0,33; Lento 0,80; Muy lento 0,857). Error < 2 % y el valor teórico queda dentro del IC95 en las 15 comparaciones.
  - El tipo Normal (ρ = 1) se usa como prueba de inestabilidad: su Wq crece sin límite al alargar el horizonte, como predice la teoría.
  - Para la mezcla, la aproximación de Kingman (17,2 min) queda cerca del valor simulado (≈15 min). Kingman suele sobrestimar con llegadas tan variables.

### D-14 · Punto A: qué es "tiempo promedio de atención"
- Se reportan las tres lecturas posibles: tiempo de uso del cajero (TS), tiempo en el sistema (W) y tiempo en cola (Wq), cada una con IC95, desviación, mínimo y máximo por cajero.
- Se agrega un ANOVA de un factor para probar si las diferencias entre cajeros son reales.
- Como los tres cajeros son idénticos por diseño, era de esperar que no hubiera diferencias significativas (p ≈ 0,5–0,6). El "menor" y el "mayor" se identifican, pero se explica que la diferencia es ruido estadístico.

### D-15 · Punto B: dos lecturas de "promedio de usuarios de cada tipo"
- (1) Usuarios atendidos por jornada, por tipo, en cada cajero y en total.
- (2) Número promedio de usuarios presentes (L) por tipo, en estado estable.

### D-16 · Entregables y organización
- `parqueaderos/` es el repositorio. Contiene código, pruebas, resultados, figuras, presentación, README y esta bitácora.
- **Entregable final:** el equipo humano lo agrega manualmente en `entregable/` (ver D-18). El borrador automático no se versiona en el repositorio.
- **Fuera del repositorio, en `Supercentro/`:** el guion del video, el borrador del documento con su generador, y el generador de la presentación.
- **Notas del orador:** la presentación lleva en cada diapositiva el texto del guion correspondiente. El generador lo toma de las secciones `### Lámina N` de `guion_video.md`, así que si el guion cambia, basta con volver a generar.
- El documento pedido es `.doc`; se genera `.docx`, que Word abre y puede "Guardar como .doc" si la plataforma lo exige.

### D-17 · Recomendación final (resultado del criterio D-10)
- **E1 – fila única con los 3 cajeros actuales:**
  - cumple los cuatro umbrales;
  - baja Wq de ≈15 a ≈3,8 min sin comprar equipos.
- **Margen estrecho:** P(Wq > 5) tiene límite superior de 0,294 contra un umbral de 0,30, y **no resiste +10 % de demanda**.
- **Contingencia: E5 – 4 cajeros con fila única:**
  - Wq < 1 min;
  - resiste el estrés.
  - Se activa si la medición en campo muestra más demanda o usuarios más lentos que los supuestos.
- Las demás alternativas no alcanzan solas: la app, la asistencia y agregar 1 cajero con filas separadas mejoran, pero no cumplen. Se pueden combinar con E1.

### D-18 · Entregable final editado por el equipo (2026-11-29)
- **Archivo:** `entregable/Carvajal_Sandoval_Velasquez_Parqueadero.docx`, fechado el 29 de noviembre de 2026.
- **Autores:** Daniel Carvajal Correa, Jhon Edison Sandoval Barreto y Jhon Edison Velásquez Giraldo. Grupo PREICA2602B020045, docente Julián Andrés Loaiza López.
- **Qué cambió el equipo respecto al borrador automático:**
  - Portada con integrantes, grupo, facultad y docente, e índice de contenido.
  - Formato APA: títulos sin numeración, viñetas y listas con estilo propio, porcentajes sin espacio ("25%").
  - Se quitó el resumen; la estructura queda en Introducción, Objetivos (general y específicos), Metodología, Resultados (puntos A–E), Conclusiones, Anexos y Referencias, como pide el enunciado.
  - Se resolvieron y borraron todas las notas `[NOTA PARA EL EQUIPO]`.
  - Anexos nuevos: A (repositorio en GitHub), B (carpeta de Google Drive), C (enlace al video) y D (esta bitácora).
  - Las referencias se reemplazaron por las guías de normas APA usadas para el formato.
- **Qué se mantuvo:** el modelo, las cifras, las 6 tablas y las 13 figuras generadas por `main.py`, el criterio de decisión de D-10 sin cambios y la recomendación de D-17 (fila única con 3 cajeros y un 4.º cajero como contingencia).
- **Decisiones del equipo:**
  - No se agregó el análisis costo-beneficio opcional, porque no hay costos reales del Supercentro.
  - El nombre del archivo usa los apellidos de los tres integrantes en lugar del formato individual `Apellido_Nombre_problemaParqueadero` del enunciado.
- **Desde aquí:** el documento del equipo es la versión oficial. Si se vuelve a correr la simulación, las cifras del documento no se actualizan solas.

---

## Pendientes para el equipo humano
- [x] Entregable final editado por el equipo y subido a `entregable/` (D-18).
- [ ] Grabar el video siguiendo el guion y poner su enlace en el Anexo C del entregable, que todavía está vacío.
- [x] Repositorio publicado en https://github.com/DanCarCo/parqueaderos (enlace ya incluido en el documento y la presentación).
