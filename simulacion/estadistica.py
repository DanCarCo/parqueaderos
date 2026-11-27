"""Herramientas estadísticas del análisis de salida (Módulo 4)."""
from __future__ import annotations

import math

import numpy as np
from scipy import stats

from . import config


def ic_media(x, confianza=config.CONFIANZA) -> dict:
    """Intervalo de confianza para la media con sigma desconocida (t de Student):
    X̄ ± t(alfa/2, n-1) * s / sqrt(n)."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    media = float(x.mean())
    s = float(x.std(ddof=1)) if n > 1 else 0.0
    t = float(stats.t.ppf(1 - (1 - confianza) / 2, n - 1)) if n > 1 else float("nan")
    semi = t * s / math.sqrt(n) if n > 1 else float("nan")
    return {"n": n, "media": media, "desv": s, "var": s ** 2, "min": float(x.min()),
            "max": float(x.max()), "semiancho": semi, "li": media - semi, "ls": media + semi}


def media_acumulada(x):
    """Técnica del promedio sobre una variable: media de las primeras r réplicas."""
    x = np.asarray(x, dtype=float)
    return np.cumsum(x) / np.arange(1, len(x) + 1)


def replicas_estado_estable(x, tol=config.TOLERANCIA_MEDIA,
                            precision=config.PRECISION_RELATIVA,
                            confianza=config.CONFIANZA) -> dict:
    """Número de réplicas a partir de la media acumulada.

    1) n_estable: primera réplica a partir de la cual la media acumulada queda
       SIEMPRE dentro de la banda (media final ± tol·media final).
    2) n_precision: réplicas para que el semiancho del IC sea <= precision·media,
       n = (t·s / (precision·media))².
    Se usa el mayor de los dos, redondeado a la decena superior.
    """
    x = np.asarray(x, dtype=float)
    acum = media_acumulada(x)
    final = acum[-1]
    fuera = np.abs(acum - final) > tol * abs(final)
    n_estable = int(np.max(np.nonzero(fuera)[0]) + 2) if fuera.any() else 1
    s = x.std(ddof=1)
    t = stats.t.ppf(1 - (1 - confianza) / 2, len(x) - 1)
    n_precision = int(math.ceil((t * s / (precision * final)) ** 2))
    n = int(math.ceil(max(n_estable, n_precision) / 10.0) * 10)
    return {"media_final": float(final), "banda_inf": float(final * (1 - tol)),
            "banda_sup": float(final * (1 + tol)), "n_estable": n_estable,
            "n_precision": n_precision, "n_replicas": n, "acumulada": acum}


def media_movil(y, ventana):
    """Media móvil centrada de Welch (ventana w: promedia 2w+1 puntos; en los
    extremos usa la ventana disponible)."""
    y = np.asarray(y, dtype=float)
    out = np.empty_like(y)
    for i in range(len(y)):
        a, b = max(0, i - ventana), min(len(y), i + ventana + 1)
        if i < ventana:
            a, b = 0, 2 * i + 1
        out[i] = np.nanmean(y[a:b])
    return out


def mser(y, lote=5):
    """Regla MSER-5 (Marginal Standard Error Rule): truncamiento d que
    minimiza var(y[d:]) / (n-d)^2 sobre lotes de tamaño 5. Devuelve el índice
    (en la serie original) donde termina el transitorio."""
    y = np.asarray(y, dtype=float)
    nb = len(y) // lote
    z = y[: nb * lote].reshape(nb, lote).mean(axis=1)
    mejores = []
    for d in range(nb // 2):            # solo se evalúa la primera mitad
        cola = z[d:]
        mejores.append(cola.var() / len(cola))
    d = int(np.argmin(mejores))
    return d * lote


def anova_un_factor(*grupos):
    """ANOVA de un factor (¿difieren las medias entre cajeros?)."""
    f, p = stats.f_oneway(*grupos)
    return {"F": float(f), "p_valor": float(p)}
