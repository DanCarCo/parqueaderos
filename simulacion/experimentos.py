"""Experimentos del estudio: piloto, estado estable, transitorio, escenarios,
validación y sensibilidad."""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import config, estadistica as est, teoria
from .modelo import (atender_fifo, generar_usuarios, metricas, parametros_tipos,
                     simular_salida)


def generadores(experimento: int, n: int):
    """n generadores independientes y reproducibles para un experimento."""
    ss = np.random.SeedSequence([config.SEMILLA, experimento])
    return [np.random.default_rng(s) for s in ss.spawn(n)]


# ----------------------------------------------------------------------------
# Situación actual: 3 cajeros, filas independientes
# ----------------------------------------------------------------------------
def correr_base(n_replicas: int, experimento: int, T=config.T_SIM, guardar=False):
    """Corre n réplicas de la situación actual. Devuelve (DataFrame por
    réplica y cajero con t0 = 0, lista de usuarios si guardar=True)."""
    filas, usuarios = [], []
    for r, rng in enumerate(generadores(experimento, n_replicas)):
        u = simular_salida(rng, T=T)
        for k in range(config.CAJEROS_BASE):
            m = metricas(u, T, 0.0, cajero=k)
            m.update(replica=r + 1, cajero=k + 1)
            filas.append(m)
        if guardar:
            usuarios.append(u)
    return pd.DataFrame(filas), usuarios


def metricas_replicas(usuarios, t0, T=config.T_SIM):
    filas = []
    for r, u in enumerate(usuarios):
        for k in range(config.CAJEROS_BASE):
            m = metricas(u, T, t0, cajero=k)
            m.update(replica=r + 1, cajero=k + 1)
            filas.append(m)
    return pd.DataFrame(filas)


def por_replica(df):
    """Promedio de la salida (3 cajeros) en cada réplica."""
    cols = ["n", "ts", "w", "wq", "p_espera5", "L", "Lq", "rho"]
    g = df.groupby("replica")
    out = g[cols].mean()
    out["n"] = g["n"].sum()
    return out


# ----------------------------------------------------------------------------
# Estado estable y número de réplicas (técnica de la media acumulada)
# ----------------------------------------------------------------------------
def numero_replicas(df_piloto, variable="wq"):
    serie = por_replica(df_piloto)[variable].to_numpy()
    res = est.replicas_estado_estable(serie)
    res["serie"] = serie
    res["variable"] = variable
    return res


# ----------------------------------------------------------------------------
# Estado transitorio dentro de la jornada (Welch + MSER-5)
# ----------------------------------------------------------------------------
def curva_transitorio(usuarios, ancho=10.0, T=config.T_SIM, variable="espera"):
    """Promedio entre réplicas de la espera de los usuarios que llegan en cada
    intervalo de `ancho` minutos (método gráfico de Welch)."""
    bordes = np.arange(0, T + ancho, ancho)
    nb = len(bordes) - 1
    matriz = np.full((len(usuarios), nb), np.nan)
    for r, u in enumerate(usuarios):
        idx = np.minimum(np.digitize(u.llegada, bordes) - 1, nb - 1)
        y = getattr(u, variable)
        suma = np.bincount(idx, weights=y, minlength=nb)
        cuenta = np.bincount(idx, minlength=nb)
        with np.errstate(invalid="ignore", divide="ignore"):
            matriz[r] = suma / cuenta
    centros = (bordes[:-1] + bordes[1:]) / 2
    promedio = np.nanmean(matriz, axis=0)
    return centros, promedio


def calentamiento(centros, promedio, ancho=10.0, ventana=3):
    suav = est.media_movil(promedio, ventana)
    d = est.mser(promedio, lote=5)
    t_warm = float(np.ceil(d * ancho / 30.0) * 30.0)  # redondeo a media hora
    return {"indice_mser": d, "t_calentamiento": t_warm, "suavizada": suav}


# ----------------------------------------------------------------------------
# Escenarios de mejora
# ----------------------------------------------------------------------------
ESCENARIOS = [
    {"id": "E0", "nombre": "Actual: 3 cajeros, filas independientes", "cajeros": 3},
    {"id": "E1", "nombre": "3 cajeros con fila única", "cajeros": 3, "cola_unica": True},
    {"id": "E2", "nombre": "3 cajeros + asistencia a lentos (-25 % servicio)", "cajeros": 3,
     "factor_servicio": {"Lento": 0.75, "Muy lento": 0.75}},
    {"id": "E3", "nombre": "3 cajeros + pago por app (-30 % demanda)", "cajeros": 3,
     "factor_demanda": 0.70},
    {"id": "E4", "nombre": "4 cajeros, filas independientes", "cajeros": 4},
    {"id": "E5", "nombre": "4 cajeros con fila única", "cajeros": 4, "cola_unica": True},
    {"id": "E6", "nombre": "5 cajeros, filas independientes", "cajeros": 5},
]


def correr_escenario(esc, n_replicas, t0, experimento, T=config.T_SIM):
    filas = []
    kw = {k: esc[k] for k in ("cajeros", "cola_unica", "factor_servicio", "factor_demanda")
          if k in esc}
    filas_cola = 1 if esc.get("cola_unica") else esc["cajeros"]
    for r, rng in enumerate(generadores(experimento, n_replicas)):
        u = simular_salida(rng, T=T, **kw)
        m = metricas(u, T, t0)
        m["lq_fila"] = m["Lq"] / filas_cola
        m["rho_max"] = max(metricas(u, T, t0, cajero=k)["rho"] for k in range(esc["cajeros"]))
        m["replica"] = r + 1
        filas.append(m)
    return pd.DataFrame(filas)


def evaluar_criterio(resumen: dict) -> dict:
    """Regla de decisión del equipo (D-10). Se usa el límite SUPERIOR del IC95
    para que la decisión sea conservadora."""
    c = config.CRITERIO
    checks = {
        "wq_ok": resumen["wq"]["ls"] <= c["wq_max"],
        "rho_ok": resumen["rho_max"]["ls"] <= c["rho_max"],
        "lq_ok": resumen["lq_fila"]["ls"] <= c["lq_max"],
        "p5_ok": resumen["p_espera5"]["ls"] <= c["p_espera5_max"],
    }
    checks["cumple"] = all(checks.values())
    return checks


# ----------------------------------------------------------------------------
# Validación contra la teoría M/M/1 (un solo tipo de usuario)
# ----------------------------------------------------------------------------
def validar_mm1(nombre_tipo, T=200_000.0, t0=5_000.0, replicas=10, experimento=900):
    d = config.TIPOS[nombre_tipo]
    p = np.array([1.0])
    ms = np.array([d["media_servicio"]])
    ml = np.array([d["media_llegada"]])
    filas = []
    for rng in generadores(experimento + config.NOMBRES_TIPOS.index(nombre_tipo), replicas):
        u = atender_fifo(generar_usuarios(rng, T, p, ms, ml))
        filas.append(metricas(u, T, t0))
    df = pd.DataFrame(filas)
    teo = teoria.mm1(d["media_llegada"], d["media_servicio"])
    out = []
    for sim_k, teo_k in (("rho", "rho"), ("L", "L"), ("Lq", "Lq"), ("w", "W"), ("wq", "Wq")):
        ic = est.ic_media(df[sim_k])
        t = teo[teo_k]
        out.append({"tipo": nombre_tipo, "medida": teo_k, "teorico": t,
                    "simulado": ic["media"], "li": ic["li"], "ls": ic["ls"],
                    "error_pct": abs(ic["media"] - t) / t * 100 if np.isfinite(t) else np.nan,
                    "teorico_en_ic": bool(ic["li"] <= t <= ic["ls"]) if np.isfinite(t) else False})
    return out


def crecimiento_normal(horizontes=(500, 1000, 2000, 5000, 10000), replicas=30):
    """Usuarios 'Normal' solos (rho = 1): la espera crece con el horizonte."""
    d = config.TIPOS["Normal"]
    p, ms, ml = np.array([1.0]), np.array([d["media_servicio"]]), np.array([d["media_llegada"]])
    filas = []
    for i, T in enumerate(horizontes):
        wq = []
        for rng in generadores(950 + i, replicas):
            u = atender_fifo(generar_usuarios(rng, T, p, ms, ml))
            wq.append(u.espera.mean())
        filas.append({"horizonte": T, "wq": float(np.mean(wq))})
    return pd.DataFrame(filas)


def verificar_entradas(usuarios, T=config.T_SIM):
    """Verificación de los generadores: proporciones y medias por tipo."""
    tipo = np.concatenate([u.tipo for u in usuarios])
    serv = np.concatenate([u.servicio for u in usuarios])
    filas = []
    for k, nombre in enumerate(config.NOMBRES_TIPOS):
        m = tipo == k
        filas.append({"tipo": nombre, "p_teorica": config.TIPOS[nombre]["p"],
                      "p_simulada": float(m.mean()),
                      "servicio_teorico": config.TIPOS[nombre]["media_servicio"],
                      "servicio_simulado": float(serv[m].mean())})
    return pd.DataFrame(filas)


def ley_de_little(replicas=5, T=100_000.0, t0=5_000.0, experimento=800):
    """Verificación L = lambda * W en corridas largas del modelo base (la
    igualdad solo se cumple en estado estable, por eso T es grande)."""
    filas = []
    for rng in generadores(experimento, replicas):
        u = simular_salida(rng, T=T)
        for k in range(config.CAJEROS_BASE):
            m = metricas(u, T, t0, cajero=k)
            lam = m["n"] / (T - t0)
            filas.append({"L": m["L"], "lambdaW": lam * m["w"],
                          "Lq": m["Lq"], "lambdaWq": lam * m["wq"]})
    return pd.DataFrame(filas)


# ----------------------------------------------------------------------------
# Calibración: análisis de sensibilidad +-10 % (un parámetro a la vez)
# ----------------------------------------------------------------------------
def sensibilidad(n_replicas, t0, experimento=500, variacion=0.10):
    import copy
    filas = []
    base = correr_escenario({"cajeros": 3}, n_replicas, t0, experimento)["wq"].mean()
    for nombre in config.NOMBRES_TIPOS:
        for campo, etiqueta in (("media_servicio", "servicio"), ("media_llegada", "llegada")):
            res = {}
            for signo in (-1, 1):
                tipos = copy.deepcopy(config.TIPOS)
                tipos[nombre][campo] *= 1 + signo * variacion
                wq = []
                for rng in generadores(experimento, n_replicas):   # números comunes
                    u = simular_salida(rng, tipos=tipos)
                    wq.append(metricas(u, config.T_SIM, t0)["wq"])
                res[signo] = float(np.mean(wq))
            filas.append({"parametro": f"{etiqueta} {nombre}", "wq_base": float(base),
                          "wq_menos": res[-1], "wq_mas": res[1],
                          "efecto_pct": (res[1] - res[-1]) / base * 100})
    # reparto del 55 % entre lentos y muy lentos (D-02):
    # "menos" = 40 % lentos / 15 % muy lentos ; "más" = 15 % / 40 %
    res = {}
    for signo, (pl, pml) in ((-1, (0.40, 0.15)), (1, (0.15, 0.40))):
        tipos = copy.deepcopy(config.TIPOS)
        tipos["Lento"]["p"], tipos["Muy lento"]["p"] = pl, pml
        wq = [metricas(simular_salida(rng, tipos=tipos), config.T_SIM, t0)["wq"]
              for rng in generadores(experimento, n_replicas)]
        res[signo] = float(np.mean(wq))
    filas.append({"parametro": "reparto lentos/muy lentos (40/15 ↔ 15/40)", "wq_base": float(base),
                  "wq_menos": res[-1], "wq_mas": res[1],
                  "efecto_pct": (res[1] - res[-1]) / base * 100})
    return pd.DataFrame(filas).sort_values("efecto_pct", key=abs, ascending=False)
