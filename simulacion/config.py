"""
Parámetros del caso Supercentro (enunciado de la Actividad didáctica 2 - M4).

Todas las unidades de tiempo están en MINUTOS.
Las decisiones de modelado que no fija el enunciado están registradas en
BITACORA_DECISIONES.md (se citan aquí como D-xx).
"""

# --------------------------------------------------------------------------
# Tipos de usuario (tabla del enunciado)
#   media_servicio : media de la exponencial de uso del servicio (1/mu)
#   media_llegada  : media del tiempo entre llegadas (1/lambda)
#   p              : proporción de usuarios de ese tipo
# D-02: el enunciado dice "el resto (55 %) son lentos o muy lentos" sin
#       separarlos; se asume 27,5 % / 27,5 % y se prueba la sensibilidad.
# --------------------------------------------------------------------------
TIPOS = {
    "Rápido":    {"p": 0.25,  "media_servicio": 1.0, "media_llegada": 3.0},
    "Normal":    {"p": 0.20,  "media_servicio": 3.0, "media_llegada": 3.0},
    "Lento":     {"p": 0.275, "media_servicio": 4.0, "media_llegada": 5.0},
    "Muy lento": {"p": 0.275, "media_servicio": 6.0, "media_llegada": 7.0},
}
NOMBRES_TIPOS = list(TIPOS)

# Cajeros por punto de salida (situación actual)
CAJEROS_BASE = 3

# D-05: horizonte de cada réplica. Jornada de un centro comercial
# (10:00 a 22:00 = 12 h). El sistema arranca vacío (apertura).
T_SIM = 720.0

# D-06: semilla maestra -> resultados reproducibles
SEMILLA = 20261127

# D-07: réplicas del estudio piloto para hallar el estado estable
REPLICAS_PILOTO = 1000

# D-08: criterio de estabilización de la media acumulada
TOLERANCIA_MEDIA = 0.02       # la media acumulada debe quedar en +-2 % del valor final
PRECISION_RELATIVA = 0.05     # semiancho del IC95 <= 5 % de la media

CONFIANZA = 0.95

# D-10: criterio de decisión del equipo (umbrales tomados de la tabla de
# criterios del curso, Módulo 4 - Evaluación final y V&V)
CRITERIO = {
    "wq_max": 5.0,          # tiempo medio en cola aceptable (min)
    "rho_max": 0.85,        # utilización máxima aceptable por cajero
    "lq_max": 5.0,          # longitud media de cola aceptable (usuarios)
    "p_espera5_max": 0.30,  # proporción máxima de usuarios que esperan > 5 min
}
UMBRAL_ESPERA = 5.0          # minutos, para P(Wq > 5)
