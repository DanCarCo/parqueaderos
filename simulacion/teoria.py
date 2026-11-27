"""Resultados analíticos usados para verificar y validar el simulador."""
from __future__ import annotations

import math

import numpy as np

from . import config
from .modelo import parametros_tipos


def mm1(media_llegada: float, media_servicio: float) -> dict:
    """Fórmulas exactas de la cola M/M/1 en estado estable."""
    lam, mu = 1.0 / media_llegada, 1.0 / media_servicio
    rho = lam / mu
    if rho >= 1:
        inf = float("inf")
        return {"lambda": lam, "mu": mu, "rho": rho, "L": inf, "Lq": inf,
                "W": inf, "Wq": inf, "p_espera5": 1.0, "estable": False}
    return {
        "lambda": lam, "mu": mu, "rho": rho,
        "L": rho / (1 - rho),
        "Lq": rho ** 2 / (1 - rho),
        "W": 1 / (mu - lam),
        "Wq": rho / (mu - lam),
        # P(Wq > t) = rho * exp(-mu (1-rho) t)
        "p_espera5": rho * math.exp(-mu * (1 - rho) * config.UMBRAL_ESPERA),
        "estable": True,
    }


def tabla_por_tipo() -> list[dict]:
    """Lectura 'teórica' del enunciado: cada tipo de usuario como si fuera
    una M/M/1 pura (la que presenta el material del curso)."""
    filas = []
    for nombre, d in config.TIPOS.items():
        r = mm1(d["media_llegada"], d["media_servicio"])
        r["tipo"] = nombre
        r["p"] = d["p"]
        filas.append(r)
    return filas


def momentos_mezcla(p, medias):
    """Media y coeficiente de variación al cuadrado (SCV) de una mezcla de
    exponenciales (hiperexponencial)."""
    p, medias = np.asarray(p), np.asarray(medias)
    m1 = float(np.dot(p, medias))
    m2 = float(np.dot(p, 2 * medias ** 2))
    var = m2 - m1 ** 2
    return m1, var / m1 ** 2


def aproximacion_kingman(factor_servicio=None, factor_llegada=1.0) -> dict:
    """Aproximación de Kingman (GI/G/1) para la fila de un cajero con la
    mezcla de usuarios: Wq ~ rho/(1-rho) * (ca2 + cs2)/2 * E[S]."""
    p, ms, ml = parametros_tipos(factor_servicio=factor_servicio,
                                 factor_llegada=factor_llegada)
    ea, ca2 = momentos_mezcla(p, ml)
    es, cs2 = momentos_mezcla(p, ms)
    rho = es / ea
    wq = rho / (1 - rho) * (ca2 + cs2) / 2 * es if rho < 1 else float("inf")
    return {"E[A]": ea, "ca2": ca2, "E[S]": es, "cs2": cs2, "rho": rho,
            "Wq": wq, "W": wq + es, "Lq": wq / ea, "L": (wq + es) / ea}
