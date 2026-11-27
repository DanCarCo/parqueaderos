"""Figuras del estudio (Matplotlib)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from . import config, estadistica as est  # noqa: E402

COLOR_TIPO = {"Rápido": "#2a9d8f", "Normal": "#457b9d", "Lento": "#f4a261", "Muy lento": "#e76f51"}
AZUL, ROJO, VERDE, AMARILLO, GRIS = "#1d3557", "#d62828", "#2a9d8f", "#e9c46a", "#6c757d"

plt.rcParams.update({"figure.dpi": 110, "savefig.dpi": 160, "font.size": 10,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25})


def _guardar(fig, ruta):
    fig.tight_layout()
    fig.savefig(ruta, bbox_inches="tight")
    plt.close(fig)


def valores_por_replica(serie, titulo, ylabel, ruta, n_marca=None):
    """Estilo del material del curso: valor por réplica (azul), media (rojo),
    media ± varianza (verde), IC95 (amarillo) y extremos (negro)."""
    ic = est.ic_media(serie)
    x = np.arange(1, len(serie) + 1)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(x, serie, color="#8ecae6", lw=0.8, label="Valor por réplica")
    ax.axhline(ic["media"], color=ROJO, ls="--", lw=1.6, label=f"Media = {ic['media']:.2f}")
    ax.axhline(ic["media"] + ic["desv"], color=VERDE, ls="--", lw=1, label="Media ± desv. estándar")
    ax.axhline(ic["media"] - ic["desv"], color=VERDE, ls="--", lw=1)
    ax.axhspan(ic["li"], ic["ls"], color=AMARILLO, alpha=0.6,
               label=f"IC95 [{ic['li']:.2f}, {ic['ls']:.2f}]")
    ax.axhline(ic["min"], color="black", lw=0.8, label="Extremos")
    ax.axhline(ic["max"], color="black", lw=0.8)
    if n_marca:
        ax.axvline(n_marca, color=AZUL, ls=":", lw=1.4, label=f"n = {n_marca} réplicas")
    ax.set(title=titulo, xlabel="Réplica", ylabel=ylabel)
    ax.legend(fontsize=8, ncol=3, loc="upper right")
    _guardar(fig, ruta)


def media_acumulada(res, ylabel, ruta):
    acum = res["acumulada"]
    x = np.arange(1, len(acum) + 1)
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.plot(x, acum, color=AZUL, lw=1.6, label="Media acumulada")
    ax.axhspan(res["banda_inf"], res["banda_sup"], color=VERDE, alpha=0.18,
               label=f"Banda ±{config.TOLERANCIA_MEDIA:.0%} de la media final")
    ax.axhline(res["media_final"], color=ROJO, ls="--", lw=1.2,
               label=f"Media final = {res['media_final']:.2f}")
    ax.axvline(res["n_estable"], color=GRIS, ls=":", lw=1.4,
               label=f"Estabiliza en r = {res['n_estable']}")
    ax.axvline(res["n_replicas"], color=AZUL, ls="--", lw=1.4,
               label=f"Réplicas elegidas n = {res['n_replicas']}")
    ax.set(title="Estado estable por la técnica de la media acumulada",
           xlabel="Número de réplicas (r)", ylabel=ylabel)
    ax.legend(fontsize=8)
    _guardar(fig, ruta)


def comparar_cajeros(df, ruta):
    fig, axes = plt.subplots(1, 3, figsize=(12, 4))
    for ax, (col, titulo) in zip(axes, (("ts", "Tiempo de atención TS (min)"),
                                        ("w", "Tiempo en el sistema W (min)"),
                                        ("wq", "Tiempo en cola Wq (min)"))):
        datos = [df.loc[df.cajero == k, col].to_numpy() for k in sorted(df.cajero.unique())]
        ax.boxplot(datos, showfliers=False, widths=0.5,
                   medianprops={"color": GRIS})
        for i, d in enumerate(datos, start=1):
            ic = est.ic_media(d)
            ax.errorbar(i, ic["media"], yerr=ic["semiancho"], fmt="o", color=ROJO,
                        capsize=6, lw=2, ms=6)
            ax.annotate(f"{ic['media']:.2f}", (i + 0.27, ic["media"]), fontsize=9, color=ROJO,
                        va="center")
        ax.set_xticks(range(1, len(datos) + 1), [f"Cajero {k}" for k in range(1, len(datos) + 1)])
        ax.set_title(titulo)
    fig.suptitle("Comparación entre cajeros (caja: dispersión entre réplicas; punto rojo: media ± IC95)")
    _guardar(fig, ruta)


def usuarios_por_tipo(tabla_n, tabla_L, ruta):
    """tabla_n / tabla_L: DataFrame filas=cajero (incl. 'Total'), columnas=tipo."""
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3))
    tipos = config.NOMBRES_TIPOS
    for ax, tabla, titulo, ylabel in (
            (axes[0], tabla_n, "Usuarios atendidos por jornada", "Usuarios / jornada"),
            (axes[1], tabla_L, "Usuarios presentes en promedio (L por tipo)", "Usuarios en el sistema")):
        filas = list(tabla.index)
        x = np.arange(len(filas))
        w = 0.8 / len(tipos)
        for i, t in enumerate(tipos):
            barras = ax.bar(x + (i - 1.5) * w, tabla[t], w, label=t, color=COLOR_TIPO[t])
            ax.bar_label(barras, fmt="%.1f", fontsize=7, padding=1)
        ax.set_xticks(x, filas)
        ax.set(title=titulo, ylabel=ylabel)
    axes[0].legend(fontsize=8)
    _guardar(fig, ruta)


def proceso_vv(ruta):
    """Diagrama del proceso de verificación, calibración y validación seguido."""
    pasos = [
        ("1. Formulación", "Enunciado Supercentro\n4 tipos de usuario, 3 cajeros M/M/1", "#e0fbfc"),
        ("2. Modelo conceptual", "Llegadas y servicio exponenciales\nfilas independientes FIFO", "#e0fbfc"),
        ("3. Programación", "Python + NumPy\n(Lindley y lista de eventos)", "#e0fbfc"),
        ("4. VERIFICACIÓN", "Pruebas unitarias, acoplamiento de\n2 implementaciones, ley de Little,\nentradas vs parámetros", "#caf0f8"),
        ("5. CALIBRACIÓN", "Calibración cualitativa (trazas)\nSensibilidad ±10 % por parámetro\n(búsqueda en el espacio de parámetros)", "#ffe8d6"),
        ("6. VALIDACIÓN", "Comparación con fórmulas M/M/1\n(error < 5 %, teoría dentro del IC95)\ny aproximación de Kingman", "#d8f3dc"),
        ("7. Experimentación", "Media acumulada → n réplicas\nWelch + MSER-5 → calentamiento", "#f1faee"),
        ("8. Análisis y decisión", "IC95, ANOVA entre cajeros\nescenarios vs criterio del equipo", "#f1faee"),
    ]
    fig, ax = plt.subplots(figsize=(12, 6.2))
    ax.set_xlim(0, 4)
    ax.set_ylim(0, 2.2)
    ax.axis("off")
    pos = [(0.5, 1.6), (1.5, 1.6), (2.5, 1.6), (3.5, 1.6), (3.5, 0.55), (2.5, 0.55), (1.5, 0.55), (0.5, 0.55)]
    for (titulo, texto, color), (x, y) in zip(pasos, pos):
        caja = FancyBboxPatch((x - 0.45, y - 0.36), 0.9, 0.72, boxstyle="round,pad=0.02",
                              fc=color, ec=AZUL, lw=1.4)
        ax.add_patch(caja)
        ax.text(x, y + 0.22, titulo, ha="center", va="center", fontsize=10.5, weight="bold", color=AZUL)
        ax.text(x, y - 0.08, texto, ha="center", va="center", fontsize=8.3)
    flechas = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7)]
    for a, b in flechas:
        (x1, y1), (x2, y2) = pos[a], pos[b]
        if y1 == y2:
            s = 1 if x2 > x1 else -1
            ax.annotate("", (x2 - s * 0.46, y2), (x1 + s * 0.46, y1),
                        arrowprops={"arrowstyle": "-|>", "color": AZUL, "lw": 1.6})
        else:
            ax.annotate("", (x2, y2 + 0.37), (x1, y1 - 0.37),
                        arrowprops={"arrowstyle": "-|>", "color": AZUL, "lw": 1.6})
    # bucles de retroalimentación
    for (xa, ya) in ((3.5, 0.55), (2.5, 0.55)):
        ax.annotate("", (2.5, 1.6 - 0.37), (xa - 0.1, ya + 0.37),
                    arrowprops={"arrowstyle": "-|>", "color": ROJO, "lw": 1.1, "ls": "--",
                                "connectionstyle": "arc3,rad=-0.25"})
    ax.text(2.95, 1.08, "si falla:\ncorregir / ajustar", color=ROJO, fontsize=8.5, ha="center")
    ax.set_title("Proceso de verificación, calibración y validación aplicado al modelo", fontsize=13,
                 color=AZUL, weight="bold")
    _guardar(fig, ruta)


def validacion_teoria(df_val, ruta):
    tipos = list(df_val.tipo.unique())
    medidas = ["rho", "L", "Lq", "W", "Wq"]
    fig, axes = plt.subplots(1, len(tipos), figsize=(4.2 * len(tipos), 4))
    for ax, t in zip(np.atleast_1d(axes), tipos):
        d = df_val[df_val.tipo == t].set_index("medida").loc[medidas]
        x = np.arange(len(medidas))
        ax.bar(x - 0.2, d.teorico, 0.4, label="Teórico M/M/1", color="#a8dadc")
        ax.bar(x + 0.2, d.simulado, 0.4, label="Simulado (IC95)", color=AZUL,
               yerr=[d.simulado - d.li, d.ls - d.simulado], capsize=3)
        for i, e in enumerate(d.error_pct):
            ax.text(x[i], max(d.teorico.iloc[i], d.ls.iloc[i]) * 1.04, f"{e:.1f}%", ha="center", fontsize=8)
        ax.set_xticks(x, medidas)
        rho = d.loc["rho", "teorico"]
        ax.set_title(f"{t} (ρ = {rho:.3f})")
    np.atleast_1d(axes)[0].legend(fontsize=8)
    fig.suptitle("Validación: simulador vs fórmulas M/M/1 (texto = error relativo)")
    _guardar(fig, ruta)


def sensibilidad(df_s, ruta):
    d = df_s.iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 5))
    base = d.wq_base.iloc[0]
    y = np.arange(len(d))
    ax.barh(y, d.wq_mas - base, left=base, color=ROJO, alpha=0.75, label="+10 %")
    ax.barh(y, d.wq_menos - base, left=base, color=VERDE, alpha=0.75, label="−10 %")
    ax.axvline(base, color="black", lw=1)
    ax.set_yticks(y, d.parametro)
    ax.set(xlabel="Wq en estado estable (min)",
           title="Calibración – sensibilidad de Wq a cada parámetro (±10 %)")
    ax.legend(fontsize=8)
    _guardar(fig, ruta)


def transitorio(centros, promedio, suav, t_warm, ruta):
    fig, ax = plt.subplots(figsize=(9.5, 4.3))
    ax.plot(centros, promedio, color="#8ecae6", lw=1, label="Promedio entre réplicas (intervalos de 10 min)")
    ax.plot(centros, suav, color=AZUL, lw=2, label="Media móvil de Welch (w = 3)")
    estable = np.nanmean(promedio[centros > t_warm])
    ax.axhline(estable, color=ROJO, ls="--", lw=1.2, label=f"Nivel estable ≈ {estable:.1f} min")
    ax.axvspan(0, t_warm, color=GRIS, alpha=0.15, label=f"Transitorio (0 – {t_warm:.0f} min)")
    ax.axvline(t_warm, color=GRIS, ls=":", lw=1.5)
    ax.set(title="Identificación del estado transitorio dentro de la jornada (Welch + MSER-5)",
           xlabel="Minuto de la jornada en que llega el usuario", ylabel="Wq promedio (min)")
    ax.legend(fontsize=8, loc="lower right")
    _guardar(fig, ruta)


def antes_despues(serie_antes, serie_despues, variable, ruta):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.3), sharey=True)
    for ax, serie, titulo, color in ((axes[0], serie_antes, "ANTES (jornada completa)", "#8ecae6"),
                                     (axes[1], serie_despues, "DESPUÉS (sin transitorio)", "#90be6d")):
        ic = est.ic_media(serie)
        x = np.arange(1, len(serie) + 1)
        ax.plot(x, serie, color=color, lw=0.8, label="Valor por réplica")
        ax.plot(x, est.media_acumulada(serie), color=AZUL, lw=2, label="Media acumulada")
        ax.axhline(ic["media"], color=ROJO, ls="--", lw=1.4, label=f"Media = {ic['media']:.2f}")
        ax.axhspan(ic["li"], ic["ls"], color=AMARILLO, alpha=0.7,
                   label=f"IC95 [{ic['li']:.2f}, {ic['ls']:.2f}]")
        ax.set(title=titulo, xlabel="Réplica")
        ax.legend(fontsize=8, loc="upper right")
    axes[0].set_ylabel(variable)
    fig.suptitle(f"{variable}: valores promedio antes y después de eliminar el estado transitorio")
    _guardar(fig, ruta)


def barras_antes_despues(tabla, ruta):
    """tabla: DataFrame index=medida, columnas antes, despues, li/ls."""
    fig, ax = plt.subplots(figsize=(9, 4))
    x = np.arange(len(tabla))
    ax.bar(x - 0.2, tabla.antes, 0.4, color="#8ecae6", label="Antes",
           yerr=tabla.antes_semi, capsize=3)
    ax.bar(x + 0.2, tabla.despues, 0.4, color="#90be6d", label="Después",
           yerr=tabla.despues_semi, capsize=3)
    for i in range(len(tabla)):
        cambio = (tabla.despues.iloc[i] - tabla.antes.iloc[i]) / tabla.antes.iloc[i] * 100
        ax.text(x[i], max(tabla.antes.iloc[i], tabla.despues.iloc[i]) * 1.05, f"{cambio:+.1f}%",
                ha="center", fontsize=8)
    ax.set_xticks(x, tabla.index)
    ax.set_yscale("log")
    ax.set(title="Medidas de desempeño antes vs después de eliminar el transitorio (escala log)")
    ax.legend(fontsize=8)
    _guardar(fig, ruta)


def escenarios(df_res, ruta):
    fig, axes = plt.subplots(1, 3, figsize=(15, 5))
    etiquetas = df_res.id
    colores = [VERDE if c else ROJO for c in df_res.cumple]
    for ax, (col, lim, titulo) in zip(axes, (
            ("wq", config.CRITERIO["wq_max"], "Tiempo medio en cola Wq (min)"),
            ("rho_max", config.CRITERIO["rho_max"], "Utilización del cajero más cargado"),
            ("p_espera5", config.CRITERIO["p_espera5_max"], "P(esperar > 5 min)"))):
        ax.bar(etiquetas, df_res[col], color=colores,
               yerr=[df_res[col] - df_res[col + "_li"], df_res[col + "_ls"] - df_res[col]], capsize=4)
        ax.axhline(lim, color="black", ls="--", lw=1.3, label=f"Umbral = {lim}")
        for i, (v, tope) in enumerate(zip(df_res[col], df_res[col + "_ls"])):
            ax.text(i, tope * 1.01, f"{v:.2f}", ha="center", va="bottom", fontsize=8)
        ax.set_title(titulo)
        ax.legend(fontsize=8)
    texto = "\n".join(f"{r.id}: {r.nombre}" for r in df_res.itertuples())
    fig.text(0.01, -0.02, texto, fontsize=8.5, va="top", family="monospace")
    fig.suptitle("Escenarios evaluados con el criterio del equipo (verde = cumple todos los umbrales)")
    _guardar(fig, ruta)


def distribucion_espera(esperas: dict, ruta):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for nombre, (datos, color) in esperas.items():
        x = np.sort(datos)
        y = np.arange(1, len(x) + 1) / len(x)
        ax.plot(x, y, color=color, lw=2, label=nombre)
    ax.axvline(config.UMBRAL_ESPERA, color="black", ls="--", lw=1, label="5 minutos")
    ax.set_xlim(0, 60)
    ax.set(title="Distribución acumulada del tiempo en cola (estado estable)",
           xlabel="Tiempo en cola (min)", ylabel="Proporción de usuarios")
    ax.legend(fontsize=8)
    _guardar(fig, ruta)


def crecimiento_normal(df, ruta):
    fig, ax = plt.subplots(figsize=(7, 3.8))
    ax.plot(df.horizonte, df.wq, "o-", color=ROJO)
    ax.set(xscale="log", title="Usuarios 'Normal' solos (ρ = 1): la espera no se estabiliza",
           xlabel="Horizonte simulado (min, escala log)", ylabel="Wq promedio (min)")
    _guardar(fig, ruta)
