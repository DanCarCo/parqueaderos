"""
Modelo de simulación de eventos discretos del sistema de pago de parqueaderos.

Cada cajero es una cola M/M/1 independiente (fila propia, sin cambio de fila
ni deserción, disciplina FIFO). Cada usuario que llega tiene un tipo
(Rápido, Normal, Lento, Muy lento) elegido con las proporciones del enunciado;
su tiempo entre llegadas y su tiempo de uso del cajero son exponenciales con
las medias de su tipo (D-03).

Se incluyen dos implementaciones del servidor FIFO:
  * `atender_fifo`          -> recursión de Lindley (rápida, la que se usa).
  * `atender_fifo_eventos`  -> lista de eventos TPLL / TPS al estilo del curso.
Ambas deben producir exactamente los mismos tiempos (prueba de acoplamiento
de la verificación, ver tests/).
"""
from __future__ import annotations

import heapq
from dataclasses import dataclass

import numpy as np

from . import config


# ----------------------------------------------------------------------------
# Generación de usuarios
# ----------------------------------------------------------------------------
@dataclass
class Usuarios:
    """Usuarios que llegan a una fila. Arreglos de igual longitud."""
    tipo: np.ndarray       # índice del tipo (0..3)
    llegada: np.ndarray    # instante de llegada
    servicio: np.ndarray   # duración de uso del cajero
    cajero: np.ndarray     # cajero que lo atiende (se llena al atender)
    inicio: np.ndarray | None = None
    fin: np.ndarray | None = None

    def __len__(self):
        return len(self.llegada)

    @property
    def espera(self):
        return self.inicio - self.llegada

    @property
    def sistema(self):
        return self.fin - self.llegada


def parametros_tipos(tipos=None, factor_servicio=None, factor_llegada=1.0):
    """Devuelve vectores (p, media_servicio, media_llegada) por tipo.

    factor_servicio : dict tipo -> multiplicador de la media de servicio
    factor_llegada  : multiplicador de TODAS las medias entre llegadas
                      (>1 significa menos demanda por cajero)
    """
    tipos = tipos or config.TIPOS
    factor_servicio = factor_servicio or {}
    p = np.array([tipos[t]["p"] for t in tipos], dtype=float)
    p = p / p.sum()
    ms = np.array([tipos[t]["media_servicio"] * factor_servicio.get(t, 1.0)
                   for t in tipos], dtype=float)
    ml = np.array([tipos[t]["media_llegada"] for t in tipos], dtype=float) * factor_llegada
    return p, ms, ml


def generar_usuarios(rng: np.random.Generator, T: float, p, media_servicio,
                     media_llegada) -> Usuarios:
    """Genera las llegadas a UNA fila durante [0, T].

    Para cada usuario: tipo ~ Categórica(p); tiempo desde la llegada anterior
    ~ Exp(media_llegada[tipo]); uso del cajero ~ Exp(media_servicio[tipo]).
    Las exponenciales se obtienen por transformada inversa, -m*ln(U), igual
    que en el material del curso.
    """
    media_gap = float(np.dot(p, media_llegada))
    n = int(T / media_gap * 1.5) + 50           # holgura; se amplía si falta
    while True:
        u_tipo = rng.random(n)
        tipo = np.searchsorted(np.cumsum(p), u_tipo, side="right")
        tipo = np.minimum(tipo, len(p) - 1)
        gap = -media_llegada[tipo] * np.log(1.0 - rng.random(n))
        llegada = np.cumsum(gap)
        if llegada[-1] > T:
            break
        n *= 2
    k = int(np.searchsorted(llegada, T, side="right"))
    servicio = -media_servicio[tipo[:k]] * np.log(1.0 - rng.random(k))
    return Usuarios(tipo=tipo[:k], llegada=llegada[:k], servicio=servicio,
                    cajero=np.zeros(k, dtype=int))


# ----------------------------------------------------------------------------
# Servidores
# ----------------------------------------------------------------------------
def atender_fifo(u: Usuarios, cajero_id: int = 0) -> Usuarios:
    """Un servidor FIFO (M/M/1) por recursión de Lindley:
    inicio_i = max(llegada_i, fin_{i-1}); fin_i = inicio_i + servicio_i."""
    n = len(u)
    inicio = np.empty(n)
    fin = np.empty(n)
    libre = 0.0
    for i in range(n):
        ini = u.llegada[i] if u.llegada[i] > libre else libre
        inicio[i] = ini
        libre = ini + u.servicio[i]
        fin[i] = libre
    u.inicio, u.fin = inicio, fin
    u.cajero = np.full(n, cajero_id)
    return u


def atender_fifo_eventos(llegadas, servicios):
    """Misma cola M/M/1 programada con lista de eventos (TPLL, TPS), al estilo
    del algoritmo del Módulo 3/4. Sirve solo para verificar `atender_fifo`.
    Devuelve (inicio, fin)."""
    n = len(llegadas)
    inicio = np.full(n, np.nan)
    fin = np.full(n, np.nan)
    INF = float("inf")
    i_lleg = 0            # próximo usuario por llegar
    cola = []             # índices en espera (FIFO)
    en_servicio = None
    tps = INF             # tiempo de próxima salida
    while i_lleg < n or en_servicio is not None:
        tpll = llegadas[i_lleg] if i_lleg < n else INF
        if tpll < tps:                       # evento: llegada
            reloj = tpll
            if en_servicio is None:
                en_servicio = i_lleg
                inicio[i_lleg] = reloj
                tps = reloj + servicios[i_lleg]
            else:
                cola.append(i_lleg)
            i_lleg += 1
        else:                                # evento: salida
            reloj = tps
            fin[en_servicio] = reloj
            if cola:
                en_servicio = cola.pop(0)
                inicio[en_servicio] = reloj
                tps = reloj + servicios[en_servicio]
            else:
                en_servicio, tps = None, INF
    return inicio, fin


def atender_cola_unica(u: Usuarios, c: int) -> Usuarios:
    """c servidores alimentados por UNA fila común FIFO (escenario de mejora)."""
    orden = np.argsort(u.llegada, kind="stable")
    for campo in ("tipo", "llegada", "servicio"):
        setattr(u, campo, getattr(u, campo)[orden])
    n = len(u)
    inicio, fin = np.empty(n), np.empty(n)
    cajero = np.empty(n, dtype=int)
    libres = [(0.0, k) for k in range(c)]     # (instante en que queda libre, id)
    heapq.heapify(libres)
    for i in range(n):
        t_libre, k = heapq.heappop(libres)
        ini = max(u.llegada[i], t_libre)
        inicio[i], fin[i], cajero[i] = ini, ini + u.servicio[i], k
        heapq.heappush(libres, (fin[i], k))
    u.inicio, u.fin, u.cajero = inicio, fin, cajero
    return u


def concatenar(lista):
    return Usuarios(**{c: np.concatenate([getattr(u, c) for u in lista])
                       for c in ("tipo", "llegada", "servicio", "cajero", "inicio", "fin")})


# ----------------------------------------------------------------------------
# Una réplica de un punto de salida
# ----------------------------------------------------------------------------
def simular_salida(rng, T=config.T_SIM, cajeros=config.CAJEROS_BASE,
                   cola_unica=False, factor_servicio=None, factor_demanda=1.0,
                   tipos=None) -> Usuarios:
    """Simula una jornada de un punto de salida.

    * Filas independientes (situación actual): cada cajero recibe su propio
      flujo. La demanda total de la salida equivale a 3 flujos base; con c
      cajeros cada uno recibe 3/c de ese flujo (D-11).
    * Cola única: los 3 flujos base se unen en una sola fila atendida por
      c cajeros.
    factor_demanda < 1 reduce la demanda (p. ej. pago por app).
    """
    if cola_unica:
        p, ms, ml = parametros_tipos(tipos, factor_servicio,
                                     factor_llegada=1.0 / factor_demanda)
        flujos = [generar_usuarios(rng, T, p, ms, ml) for _ in range(config.CAJEROS_BASE)]
        return atender_cola_unica(concatenar_basico(flujos), cajeros)
    factor_llegada = cajeros / config.CAJEROS_BASE / factor_demanda
    p, ms, ml = parametros_tipos(tipos, factor_servicio, factor_llegada)
    filas = [atender_fifo(generar_usuarios(rng, T, p, ms, ml), k) for k in range(cajeros)]
    return concatenar(filas)


def concatenar_basico(lista):
    return Usuarios(tipo=np.concatenate([u.tipo for u in lista]),
                    llegada=np.concatenate([u.llegada for u in lista]),
                    servicio=np.concatenate([u.servicio for u in lista]),
                    cajero=np.zeros(sum(len(u) for u in lista), dtype=int))


# ----------------------------------------------------------------------------
# Medidas de desempeño
# ----------------------------------------------------------------------------
def _traslape(a, b, t0, t1):
    """Suma de la duración de los intervalos [a_i, b_i] dentro de [t0, t1]."""
    return float(np.clip(np.minimum(b, t1) - np.maximum(a, t0), 0, None).sum())


def metricas(u: Usuarios, T: float, t0: float = 0.0, cajero=None):
    """Medidas de desempeño en la ventana de observación [t0, T].

    Medidas por usuario (TS, W, Wq): usuarios que LLEGAN dentro de [t0, T].
    Medidas en el tiempo (L, Lq, rho): integral del estado en [t0, T]
    (método del traslape de intervalos).
    """
    if cajero is not None:
        m = u.cajero == cajero
        u = Usuarios(*(getattr(u, c)[m] for c in ("tipo", "llegada", "servicio", "cajero")),
                     inicio=u.inicio[m], fin=u.fin[m])
        n_serv = 1
    else:
        n_serv = int(u.cajero.max()) + 1 if len(u) else 1
    span = T - t0
    obs = (u.llegada >= t0) & (u.llegada <= T)
    esp = u.espera[obs]
    res = {
        "n": int(obs.sum()),
        "ts": float(u.servicio[obs].mean()) if obs.any() else np.nan,
        "w": float(u.sistema[obs].mean()) if obs.any() else np.nan,
        "wq": float(esp.mean()) if obs.any() else np.nan,
        "p_espera5": float((esp > config.UMBRAL_ESPERA).mean()) if obs.any() else np.nan,
        "L": _traslape(u.llegada, u.fin, t0, T) / span,
        "Lq": _traslape(u.llegada, u.inicio, t0, T) / span,
        "rho": _traslape(u.inicio, u.fin, t0, T) / span / n_serv,
    }
    for k, nombre in enumerate(config.NOMBRES_TIPOS):
        mk = u.tipo == k
        res[f"n_{nombre}"] = int((obs & mk).sum())
        res[f"L_{nombre}"] = _traslape(u.llegada[mk], u.fin[mk], t0, T) / span
    return res
