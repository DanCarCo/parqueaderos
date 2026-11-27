# Resultados de la simulación – Parqueaderos Supercentro

> Archivo generado automáticamente por `python main.py`. No editar a mano.

## Estado estable y número de réplicas
- Piloto: 1000 réplicas de 720 min.
- Wq: la media acumulada queda dentro de ±2% desde la réplica 310; precisión ±5% exige 210.
- TS: estabiliza en 4; precisión exige 5.
- **Réplicas usadas: n = 310**.
- Calentamiento (transitorio) eliminado: **300 min** iniciales de cada jornada.

## Punto A – Cajeros (estado estable, IC95)
| cajero | medida | media | desv | li | ls | min | max |
|---|---|---|---|---|---|---|---|
| 1 | ts | 3.589 | 0.494 | 3.533 | 3.644 | 2.286 | 5.201 |
| 1 | w | 18.372 | 12.465 | 16.979 | 19.765 | 5.475 | 97.983 |
| 1 | wq | 14.783 | 12.198 | 13.420 | 16.146 | 2.721 | 94.074 |
| 1 | rho | 0.777 | 0.109 | 0.765 | 0.789 | 0.509 | 1.000 |
| 2 | ts | 3.626 | 0.509 | 3.569 | 3.683 | 2.432 | 6.197 |
| 2 | w | 19.270 | 14.153 | 17.688 | 20.852 | 5.105 | 110.898 |
| 2 | wq | 15.644 | 13.885 | 14.092 | 17.195 | 2.196 | 106.698 |
| 2 | rho | 0.778 | 0.116 | 0.765 | 0.791 | 0.489 | 1.000 |
| 3 | ts | 3.595 | 0.460 | 3.544 | 3.647 | 2.553 | 5.046 |
| 3 | w | 18.131 | 13.814 | 16.587 | 19.675 | 3.954 | 137.140 |
| 3 | wq | 14.536 | 13.581 | 13.018 | 16.053 | 1.401 | 132.898 |
| 3 | rho | 0.767 | 0.110 | 0.755 | 0.780 | 0.434 | 1.000 |

- tiempo de atención (TS): menor = cajero 1, mayor = cajero 2 (ANOVA F = 0.53, p = 0.591).
- tiempo en el sistema (W): menor = cajero 3, mayor = cajero 2 (ANOVA F = 0.61, p = 0.542).
- tiempo en cola (Wq): menor = cajero 3, mayor = cajero 2 (ANOVA F = 0.60, p = 0.550).

## Punto B – Usuarios por tipo (total 3 cajeros)
| tipo | atendidos_jornada_media | atendidos_desv | atendidos_li | atendidos_ls | proporcion | en_sistema_L_media | en_sistema_li | en_sistema_ls | por_cajero_media |
|---|---|---|---|---|---|---|---|---|---|
| Rápido | 118.239 | 12.064 | 116.891 | 119.587 | 0.253 | 2.821 | 2.677 | 2.965 | 39.413 |
| Normal | 93.168 | 10.227 | 92.025 | 94.311 | 0.200 | 2.479 | 2.354 | 2.605 | 31.056 |
| Lento | 127.600 | 11.550 | 126.309 | 128.891 | 0.273 | 3.352 | 3.176 | 3.528 | 42.533 |
| Muy lento | 127.635 | 10.221 | 126.493 | 128.778 | 0.274 | 3.516 | 3.338 | 3.695 | 42.545 |

## Punto C – Escenarios
| id | nombre | wq | wq_ls | rho_max | lq_fila | p_espera5 | horas_espera_jornada | cumple | wq_estres | cumple_estres |
|---|---|---|---|---|---|---|---|---|---|---|
| E0 | Actual: 3 cajeros, filas independientes | 15.115 | 16.021 | 0.866 | 3.242 | 0.600 | 68.356 | False | 21.962 | False |
| E1 | 3 cajeros con fila única | 3.797 | 4.122 | 0.792 | 2.484 | 0.276 | 17.314 | True | 7.075 | False |
| E2 | 3 cajeros + asistencia a lentos (-25 % servicio) | 5.917 | 6.195 | 0.710 | 1.276 | 0.371 | 26.687 | False | 7.802 | False |
| E3 | 3 cajeros + pago por app (-30 % demanda) | 5.597 | 5.847 | 0.635 | 0.853 | 0.337 | 18.026 | False | 6.831 | False |
| E4 | 4 cajeros, filas independientes | 6.318 | 6.612 | 0.686 | 1.025 | 0.366 | 28.811 | False | 8.322 | False |
| E5 | 4 cajeros con fila única | 0.646 | 0.695 | 0.613 | 0.420 | 0.035 | 2.934 | True | 1.054 | True |
| E6 | 5 cajeros, filas independientes | 4.199 | 4.358 | 0.582 | 0.547 | 0.268 | 19.047 | True | 4.836 | False |

**Recomendado:** E1 – 3 cajeros con fila única
**Contingencia (resiste +10 % de demanda):** E5 – 4 cajeros con fila única

## Punto D – Verificación y validación
- Acoplamiento Lindley vs lista de eventos: diferencia máxima = 0.00e+00 min.
- Ley de Little: error medio = 0.05 %.

| tipo | p_teorica | p_simulada | servicio_teorico | servicio_simulado |
|---|---|---|---|---|
| Rápido | 0.250 | 0.253 | 1.000 | 1.001 |
| Normal | 0.200 | 0.200 | 3.000 | 3.034 |
| Lento | 0.275 | 0.273 | 4.000 | 3.976 |
| Muy lento | 0.275 | 0.274 | 6.000 | 6.028 |

| tipo | medida | teorico | simulado | li | ls | error_pct | teorico_en_ic |
|---|---|---|---|---|---|---|---|
| Rápido | rho | 0.333 | 0.334 | 0.332 | 0.336 | 0.181 | True |
| Rápido | L | 0.500 | 0.501 | 0.497 | 0.505 | 0.253 | True |
| Rápido | Lq | 0.167 | 0.167 | 0.165 | 0.170 | 0.396 | True |
| Rápido | W | 1.500 | 1.501 | 1.492 | 1.510 | 0.064 | True |
| Rápido | Wq | 0.500 | 0.501 | 0.495 | 0.507 | 0.205 | True |
| Lento | rho | 0.800 | 0.802 | 0.797 | 0.806 | 0.230 | True |
| Lento | L | 4.000 | 4.053 | 3.952 | 4.154 | 1.336 | True |
| Lento | Lq | 3.200 | 3.252 | 3.153 | 3.350 | 1.612 | True |
| Lento | W | 20.000 | 20.231 | 19.756 | 20.707 | 1.157 | True |
| Lento | Wq | 16.000 | 16.229 | 15.760 | 16.698 | 1.432 | True |
| Muy lento | rho | 0.857 | 0.855 | 0.850 | 0.860 | 0.241 | True |
| Muy lento | L | 6.000 | 5.972 | 5.588 | 6.355 | 0.474 | True |
| Muy lento | Lq | 5.143 | 5.117 | 4.737 | 5.496 | 0.512 | True |
| Muy lento | W | 42.000 | 41.775 | 39.167 | 44.383 | 0.536 | True |
| Muy lento | Wq | 36.000 | 35.792 | 33.204 | 38.381 | 0.576 | True |

### Sensibilidad
| parametro | wq_base | wq_menos | wq_mas | efecto_pct |
|---|---|---|---|---|
| servicio Muy lento | 14.535 | 11.543 | 18.364 | 46.929 |
| reparto lentos/muy lentos (40/15 ↔ 15/40) | 14.535 | 12.712 | 17.296 | 31.540 |
| llegada Muy lento | 14.535 | 17.126 | 12.650 | -30.798 |
| servicio Lento | 14.535 | 12.600 | 16.882 | 29.461 |
| llegada Lento | 14.535 | 17.049 | 12.909 | -28.483 |
| llegada Rápido | 14.535 | 16.040 | 13.637 | -16.530 |
| servicio Normal | 14.535 | 13.520 | 15.682 | 14.870 |
| llegada Normal | 14.535 | 15.509 | 13.924 | -10.905 |
| servicio Rápido | 14.535 | 14.179 | 14.909 | 5.022 |

## Punto E – Antes y después del transitorio
| medida | antes | antes_semi | antes_desv | despues | despues_semi | despues_desv | cambio_pct |
|---|---|---|---|---|---|---|---|
| TS | 3.599 | 0.024 | 0.218 | 3.603 | 0.032 | 0.289 | 0.120 |
| W | 17.142 | 0.621 | 5.553 | 18.591 | 0.857 | 7.672 | 8.451 |
| Wq | 13.543 | 0.606 | 5.420 | 14.987 | 0.841 | 7.529 | 10.665 |
| L | 3.637 | 0.138 | 1.232 | 4.056 | 0.197 | 1.760 | 11.527 |
| Lq | 2.882 | 0.134 | 1.198 | 3.282 | 0.192 | 1.718 | 13.877 |
| rho | 0.755 | 0.006 | 0.050 | 0.774 | 0.007 | 0.063 | 2.552 |
| P(Wq>5) | 0.579 | 0.009 | 0.080 | 0.603 | 0.011 | 0.102 | 4.265 |
