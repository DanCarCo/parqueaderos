# Parqueaderos Supercentro: ¿alcanzan tres cajeros?

Simulación de eventos discretos del sistema de pago de parqueaderos del centro comercial Supercentro.
Corresponde a la Actividad didáctica 2 del Módulo 4 del Diplomado en Simulación.

Cada salida tiene **3 cajeros independientes** (modelo M/M/1, fila propia, sin cambio de fila ni deserción).
Los atienden cuatro tipos de usuario:

| Tipo | % usuarios | Media de uso del cajero | Media entre llegadas |
|---|---|---|---|
| Rápido | 25 % | 1 min | 3 min |
| Normal | 20 % | 3 min | 3 min |
| Lento | 27,5 %* | 4 min | 5 min |
| Muy lento | 27,5 %* | 6 min | 7 min |

\* El enunciado solo dice "el resto (55 %)". El reparto 27,5/27,5 está justificado en la [bitácora](BITACORA_DECISIONES.md) (D-02).

## Resultado en una frase

Con filas separadas, un usuario espera en promedio **≈15 min** antes de pagar, y el 60 % espera más de 5 min.
**Pasar a una fila única con los mismos 3 cajeros** baja la espera a **≈3,8 min** y cumple el criterio del equipo.
Si la demanda sube un 10 %, el plan de contingencia es **4 cajeros con fila única** (espera < 1 min).
Las cifras exactas están en [`resultados/RESULTADOS.md`](resultados/RESULTADOS.md).

## Estructura

```
parqueaderos/
├── main.py                    # ejecuta todo el estudio
├── simulacion/
│   ├── config.py              # parámetros del enunciado y del criterio de decisión
│   ├── modelo.py              # simulador (Lindley + lista de eventos TPLL/TPS, fila única)
│   ├── teoria.py              # fórmulas M/M/1 y aproximación de Kingman
│   ├── estadistica.py         # IC t-Student, media acumulada, Welch, MSER-5, ANOVA
│   ├── experimentos.py        # piloto, transitorio, escenarios, validación, sensibilidad
│   └── graficas.py            # figuras Matplotlib
├── tests/test_modelo.py       # pruebas unitarias (verificación)
├── resultados/                # CSV, resumen.json, RESULTADOS.md (generados)
├── figuras/                   # PNG (generadas)
├── presentacion/              # diapositivas del video (guion en las notas del orador)
├── entregable/                # documento final, lo agrega el equipo manualmente
├── BITACORA_DECISIONES.md     # registro de decisiones de modelado
└── requirements.txt
```

## Cómo ejecutar

Requiere Python 3.10 o superior.

```bash
pip install -r requirements.txt
python main.py               # estudio completo: ~30-60 s, regenera resultados/ y figuras/
python main.py --rapido      # versión corta para comprobar la instalación
python -m unittest discover -s tests -v    # pruebas de verificación
```

La presentación (`presentacion/Presentacion_Parqueaderos_Supercentro.pptx`) trae en las notas del orador el guion de cada diapositiva.

Los resultados son reproducibles porque usan una semilla fija (`config.SEMILLA`).

## Metodología (resumen)

1. **Modelo:** cada usuario recibe un tipo según las proporciones. Su tiempo entre llegadas y su tiempo de uso son exponenciales con las medias de su tipo, generadas por transformada inversa −m·ln(U). La jornada dura 720 min y arranca vacía.
2. **Estado estable y número de réplicas:** piloto de 1000 réplicas y técnica de la **media acumulada** sobre Wq. Se exige que la media quede en ±2 % del valor final y que el semiancho del IC95 sea ≤ 5 %. Resultado: **n = 310 réplicas** (fig. 01–03).
3. **Transitorio:** método de Welch (fig. 04) con corte objetivo MSER-5. Se eliminan los **primeros 300 min** de cada jornada.
4. **Puntos del enunciado:**

| Punto | Qué responde | Archivos |
|---|---|---|
| A | Cajero con menor y mayor tiempo promedio (TS, W, Wq), con IC95 y ANOVA | `puntoA_estadisticas_cajeros.csv`, fig. 05 |
| B | Usuarios de cada tipo atendidos por jornada y presentes en promedio | `puntoB_*.csv`, fig. 06 |
| C | 7 escenarios evaluados con el criterio del equipo y prueba de robustez | `puntoC_escenarios.csv`, fig. 14–15 |
| D | Verificación, calibración y validación | `verificacion_*.csv`, `validacion_*.csv`, `calibracion_sensibilidad.csv`, fig. 07–10 |
| E | Antes y después de eliminar el transitorio | `puntoE_antes_despues.csv`, fig. 11–13 |

   - **Criterio del punto C:** Wq ≤ 5 min, ρ ≤ 0,85, Lq ≤ 5 y P(Wq > 5) ≤ 30 %, evaluados sobre el límite superior del IC95. Entre los que cumplen se elige el de menos cajeros.
   - **Verificación (D):** pruebas unitarias, acoplamiento entre dos implementaciones, ley de Little y revisión de las entradas.
   - **Calibración (D):** sensibilidad ±10 % por parámetro.
   - **Validación (D):** comparación con las fórmulas M/M/1 (error < 2 %).

## Figuras

| # | Figura |
|---|---|
| 01–03 | Media acumulada (Wq, TS) y valores por réplica con media, IC95 y extremos |
| 04 | Transitorio dentro de la jornada (Welch + MSER-5) |
| 05 | Comparación entre cajeros |
| 06 | Usuarios por tipo |
| 07 | Diagrama del proceso de V&V |
| 08–09 | Validación contra la teoría; tipo Normal con ρ = 1 |
| 10 | Sensibilidad (tornado) |
| 11–13 | Antes y después de eliminar el transitorio |
| 14–15 | Escenarios y distribución de la espera |

## Autores

- **Equipo del Diplomado en Simulación**: los nombres de los integrantes van en el documento entregable.
- **Claude (Anthropic)**, coautor como asistente de IA. Participó en:
  - el diseño y la programación del simulador;
  - las pruebas, el análisis estadístico y las figuras;
  - la presentación y el borrador del documento.

Las decisiones de modelado quedaron registradas en la [bitácora](BITACORA_DECISIONES.md).
El equipo humano revisa, valida y edita el entregable final.
Los commits hechos con el asistente llevan la línea `Co-Authored-By: Claude`.

## Repositorio

https://github.com/DanCarCo/parqueaderos
