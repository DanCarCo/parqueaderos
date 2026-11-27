"""
Simulación del sistema de pago de parqueaderos - Centro Comercial Supercentro.

Ejecuta el estudio completo y deja:
  * resultados/  -> tablas CSV, resumen.json y RESULTADOS.md
  * figuras/     -> gráficas PNG

Uso:
    python main.py            # estudio completo (~1-2 min)
    python main.py --rapido   # versión reducida para probar la instalación
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import pandas as pd

from simulacion import config, estadistica as est, experimentos as ex, graficas as gr, teoria

RAIZ = Path(__file__).resolve().parent
RES = RAIZ / "resultados"
FIG = RAIZ / "figuras"


def ic_dict(x):
    return {k: v for k, v in est.ic_media(x).items()}


def tabla_md(df, decimales=3):
    df = df.copy()
    cols = [str(c) for c in df.columns]
    lineas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for fila in df.itertuples(index=False):
        celdas = []
        for v in fila:
            if isinstance(v, (float, np.floating)):
                celdas.append(f"{v:.{decimales}f}")
            else:
                celdas.append(str(v))
        lineas.append("| " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def main(rapido=False):
    t_inicio = time.time()
    RES.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    resumen = {"parametros": {"tipos": config.TIPOS, "cajeros": config.CAJEROS_BASE,
                              "T_sim_min": config.T_SIM, "semilla": config.SEMILLA,
                              "criterio": config.CRITERIO}}
    n_piloto = 200 if rapido else config.REPLICAS_PILOTO

    # ------------------------------------------------------------------ 1
    print("[1/8] Estudio piloto y número de réplicas (media acumulada)...")
    piloto, _ = ex.correr_base(n_piloto, experimento=1)
    piloto.to_csv(RES / "piloto_replicas.csv", index=False)
    nrep = ex.numero_replicas(piloto, "wq")
    nrep_ts = ex.numero_replicas(piloto, "ts")
    n = max(nrep["n_replicas"], nrep_ts["n_replicas"])
    if rapido:
        n = min(n, 100)
    resumen["replicas"] = {
        "piloto": n_piloto, "variable": "Wq promedio de la salida por réplica",
        "n_estable_wq": nrep["n_estable"], "n_precision_wq": nrep["n_precision"],
        "n_estable_ts": nrep_ts["n_estable"], "n_precision_ts": nrep_ts["n_precision"],
        "n_elegido": n, "media_final_wq": nrep["media_final"],
        "media_final_ts": nrep_ts["media_final"]}
    gr.media_acumulada(nrep, "Wq promedio por réplica (min)", FIG / "fig01_media_acumulada_wq.png")
    gr.media_acumulada(nrep_ts, "Tiempo de atención promedio (min)", FIG / "fig02_media_acumulada_ts.png")
    gr.valores_por_replica(nrep["serie"], "Piloto: Wq promedio de la salida en cada réplica",
                           "Wq (min)", FIG / "fig03_piloto_wq_por_replica.png", n_marca=n)
    print(f"      n estable(Wq)={nrep['n_estable']}  n precisión(Wq)={nrep['n_precision']}  "
          f"n estable(TS)={nrep_ts['n_estable']}  -> n = {n}")

    # ------------------------------------------------------------------ 2
    print(f"[2/8] Corrida principal con n = {n} réplicas...")
    principal, usuarios = ex.correr_base(n, experimento=2, guardar=True)
    principal.to_csv(RES / "principal_jornada_completa.csv", index=False)

    # ------------------------------------------------------------------ 3
    print("[3/8] Estado transitorio (Welch + MSER-5)...")
    centros, prom = ex.curva_transitorio(usuarios)
    cal = ex.calentamiento(centros, prom)
    t0 = cal["t_calentamiento"]
    pd.DataFrame({"minuto": centros, "wq_promedio": prom, "media_movil": cal["suavizada"]}) \
        .to_csv(RES / "transitorio_welch.csv", index=False)
    gr.transitorio(centros, prom, cal["suavizada"], t0, FIG / "fig04_transitorio_welch.png")
    estable = ex.metricas_replicas(usuarios, t0)
    estable.to_csv(RES / "principal_estado_estable.csv", index=False)
    resumen["transitorio"] = {"t_calentamiento_min": t0, "indice_mser": cal["indice_mser"],
                              "ancho_intervalo_min": 10.0}
    print(f"      calentamiento = {t0:.0f} min")

    # ------------------------------------------------------------------ 4  (punto A)
    print("[4/8] Punto A: cajero con menor y mayor tiempo promedio de atención...")
    filas_a = []
    for nombre_df, df in (("jornada", principal), ("estable", estable)):
        for k in sorted(df.cajero.unique()):
            d = df[df.cajero == k]
            for col in ("ts", "w", "wq", "rho", "L", "Lq", "p_espera5", "n"):
                ic = est.ic_media(d[col])
                filas_a.append({"datos": nombre_df, "cajero": int(k), "medida": col, **ic})
    tabla_a = pd.DataFrame(filas_a)
    tabla_a.to_csv(RES / "puntoA_estadisticas_cajeros.csv", index=False)
    punto_a = {}
    for nombre_df, df in (("jornada", principal), ("estable", estable)):
        bloque = {}
        for col in ("ts", "w", "wq"):
            medias = df.groupby("cajero")[col].mean()
            grupos = [df.loc[df.cajero == k, col] for k in sorted(df.cajero.unique())]
            bloque[col] = {"medias": {int(k): float(v) for k, v in medias.items()},
                           "menor": int(medias.idxmin()), "mayor": int(medias.idxmax()),
                           "anova": est.anova_un_factor(*grupos)}
        punto_a[nombre_df] = bloque
    resumen["puntoA"] = punto_a
    gr.comparar_cajeros(estable, FIG / "fig05_comparacion_cajeros.png")

    # ------------------------------------------------------------------ 5  (punto B)
    print("[5/8] Punto B: promedio de usuarios de cada tipo...")
    tipos = config.NOMBRES_TIPOS
    filas_b = []
    tabla_n = principal.groupby("cajero")[[f"n_{t}" for t in tipos]].mean()
    tabla_n.columns = tipos
    tabla_n.index = [f"Cajero {k}" for k in tabla_n.index]
    tot = principal.groupby("replica")[[f"n_{t}" for t in tipos]].sum()
    tabla_n.loc["Total 3 cajeros"] = tot.mean().to_numpy()
    tabla_L = estable.groupby("cajero")[[f"L_{t}" for t in tipos]].mean()
    tabla_L.columns = tipos
    tabla_L.index = [f"Cajero {k}" for k in tabla_L.index]
    totL = estable.groupby("replica")[[f"L_{t}" for t in tipos]].sum()
    tabla_L.loc["Total 3 cajeros"] = totL.mean().to_numpy()
    for t in tipos:
        icn = est.ic_media(tot[f"n_{t}"])
        icl = est.ic_media(totL[f"L_{t}"])
        filas_b.append({"tipo": t, "atendidos_jornada_media": icn["media"], "atendidos_desv": icn["desv"],
                        "atendidos_li": icn["li"], "atendidos_ls": icn["ls"],
                        "proporcion": icn["media"] / tot.sum(axis=1).mean(),
                        "en_sistema_L_media": icl["media"], "en_sistema_li": icl["li"],
                        "en_sistema_ls": icl["ls"],
                        "por_cajero_media": icn["media"] / config.CAJEROS_BASE})
    tabla_b = pd.DataFrame(filas_b)
    tabla_b.to_csv(RES / "puntoB_usuarios_por_tipo.csv", index=False)
    tabla_n.to_csv(RES / "puntoB_atendidos_por_cajero_y_tipo.csv")
    tabla_L.to_csv(RES / "puntoB_L_por_cajero_y_tipo.csv")
    resumen["puntoB"] = {"tabla": filas_b, "total_jornada": float(tot.sum(axis=1).mean())}
    gr.usuarios_por_tipo(tabla_n, tabla_L, FIG / "fig06_usuarios_por_tipo.png")

    # ------------------------------------------------------------------ 6  (punto D)
    print("[6/8] Punto D: verificación, calibración y validación...")
    entradas = ex.verificar_entradas(usuarios)
    entradas.to_csv(RES / "verificacion_entradas.csv", index=False)
    little = ex.ley_de_little(replicas=2 if rapido else 5)
    little.to_csv(RES / "verificacion_little.csv", index=False)
    err_little = float((abs(little.L - little.lambdaW) / little.L).mean() * 100)
    # acoplamiento: Lindley vs lista de eventos en las primeras réplicas
    from simulacion.modelo import atender_fifo_eventos
    max_dif = 0.0
    for u in usuarios[:20]:
        for k in range(config.CAJEROS_BASE):
            m = u.cajero == k
            ini, fin = atender_fifo_eventos(u.llegada[m], u.servicio[m])
            max_dif = max(max_dif, float(np.max(np.abs(fin - u.fin[m]))) if m.any() else 0.0)
    val = []
    for t in ("Rápido", "Lento", "Muy lento"):
        val += ex.validar_mm1(t, replicas=5 if rapido else 10)
    df_val = pd.DataFrame(val)
    df_val.to_csv(RES / "validacion_mm1.csv", index=False)
    normal = ex.crecimiento_normal(replicas=10 if rapido else 30)
    normal.to_csv(RES / "validacion_normal_rho1.csv", index=False)
    king = teoria.aproximacion_kingman()
    sens = ex.sensibilidad(30 if rapido else 200, t0)
    sens.to_csv(RES / "calibracion_sensibilidad.csv", index=False)
    resumen["puntoD"] = {
        "acoplamiento_max_diferencia": max_dif,
        "little_error_medio_pct": err_little,
        "entradas": entradas.to_dict("records"),
        "validacion_max_error_pct": float(df_val.error_pct.max()),
        "validacion_teorico_en_ic_pct": float(df_val.teorico_en_ic.mean() * 100),
        "kingman": king,
        "teoria_por_tipo": teoria.tabla_por_tipo(),
        "normal_rho1": normal.to_dict("records"),
        "sensibilidad": sens.to_dict("records"),
    }
    gr.proceso_vv(FIG / "fig07_proceso_vv.png")
    gr.validacion_teoria(df_val, FIG / "fig08_validacion_mm1.png")
    gr.crecimiento_normal(normal, FIG / "fig09_normal_rho1.png")
    gr.sensibilidad(sens, FIG / "fig10_sensibilidad.png")

    # ------------------------------------------------------------------ 7  (punto E)
    print("[7/8] Punto E: antes y después de eliminar el transitorio...")
    ra, rd = ex.por_replica(principal), ex.por_replica(estable)
    filas_e = []
    for col, etiqueta in (("ts", "TS"), ("w", "W"), ("wq", "Wq"), ("L", "L"), ("Lq", "Lq"),
                          ("rho", "rho"), ("p_espera5", "P(Wq>5)")):
        a, d = est.ic_media(ra[col]), est.ic_media(rd[col])
        filas_e.append({"medida": etiqueta, "antes": a["media"], "antes_semi": a["semiancho"],
                        "antes_desv": a["desv"], "despues": d["media"], "despues_semi": d["semiancho"],
                        "despues_desv": d["desv"],
                        "cambio_pct": (d["media"] - a["media"]) / a["media"] * 100})
    tabla_e = pd.DataFrame(filas_e)
    tabla_e.to_csv(RES / "puntoE_antes_despues.csv", index=False)
    resumen["puntoE"] = filas_e
    gr.antes_despues(ra["wq"].to_numpy(), rd["wq"].to_numpy(), "Wq (min)",
                     FIG / "fig11_antes_despues_wq.png")
    gr.antes_despues(ra["w"].to_numpy(), rd["w"].to_numpy(), "W (min)",
                     FIG / "fig12_antes_despues_w.png")
    gr.barras_antes_despues(tabla_e.set_index("medida"), FIG / "fig13_antes_despues_barras.png")

    # ------------------------------------------------------------------ 8  (punto C)
    print("[8/8] Punto C: escenarios y criterio de decisión...")
    filas_c, esperas = [], {}
    for esc in ex.ESCENARIOS:
        df = ex.correr_escenario(esc, n, t0, experimento=10)   # números aleatorios comunes
        fila = {"id": esc["id"], "nombre": esc["nombre"], "cajeros": esc["cajeros"]}
        res_esc = {}
        for col in ("wq", "w", "lq_fila", "rho", "rho_max", "p_espera5", "L"):
            ic = est.ic_media(df[col])
            res_esc[col] = ic
            fila[col], fila[col + "_li"], fila[col + "_ls"] = ic["media"], ic["li"], ic["ls"]
        fila["usuarios_jornada"] = float(df["n"].mean())
        fila["horas_espera_jornada"] = float((df["wq"] * df["n"]).mean() / 60)
        fila.update(ex.evaluar_criterio(res_esc))
        # Prueba de robustez: la misma configuración con +10 % de demanda
        estres = dict(esc, factor_demanda=esc.get("factor_demanda", 1.0) * 1.10)
        df_s = ex.correr_escenario(estres, n, t0, experimento=11)
        res_s = {col: est.ic_media(df_s[col]) for col in ("wq", "lq_fila", "rho_max", "p_espera5")}
        fila["wq_estres"] = res_s["wq"]["media"]
        fila["p_espera5_estres"] = res_s["p_espera5"]["media"]
        fila["cumple_estres"] = ex.evaluar_criterio(res_s)["cumple"]
        filas_c.append(fila)
    tabla_c = pd.DataFrame(filas_c)
    # Regla de decisión (D-10): cumplir todo -> menor nº de cajeros -> menor Wq.
    candidatos = tabla_c[tabla_c.cumple].sort_values(["cajeros", "wq"])
    recomendado = candidatos.iloc[0].to_dict() if len(candidatos) else None
    # Contingencia: la opción más barata que además resiste +10 % de demanda.
    robustos = tabla_c[tabla_c.cumple & tabla_c.cumple_estres].sort_values(["cajeros", "wq"])
    contingencia = robustos.iloc[0].to_dict() if len(robustos) else None
    tabla_c.to_csv(RES / "puntoC_escenarios.csv", index=False)
    resumen["puntoC"] = {"escenarios": filas_c, "recomendado": recomendado,
                         "contingencia": contingencia}
    gr.escenarios(tabla_c, FIG / "fig14_escenarios.png")
    # Distribución de la espera: actual vs recomendado
    for esc, color in ((ex.ESCENARIOS[0], "#d62828"),
                       (next(e for e in ex.ESCENARIOS if recomendado and e["id"] == recomendado["id"]),
                        "#2a9d8f")):
        kw = {k: esc[k] for k in ("cajeros", "cola_unica", "factor_servicio", "factor_demanda") if k in esc}
        datos = []
        for rng in ex.generadores(10, min(n, 200)):
            u = ex.simular_salida(rng, **kw)
            datos.append(u.espera[u.llegada >= t0])
        esperas[f"{esc['id']}: {esc['nombre']}"] = (np.concatenate(datos), color)
    gr.distribucion_espera(esperas, FIG / "fig15_distribucion_espera.png")

    resumen["tiempo_ejecucion_s"] = round(time.time() - t_inicio, 1)
    with open(RES / "resumen.json", "w", encoding="utf-8") as f:
        json.dump(resumen, f, ensure_ascii=False, indent=2, default=float)
    escribir_md(resumen, tabla_a, tabla_b, tabla_c, tabla_e, df_val, sens, entradas)
    print(f"Listo en {resumen['tiempo_ejecucion_s']} s. Resultados en {RES} y figuras en {FIG}")


def escribir_md(r, tabla_a, tabla_b, tabla_c, tabla_e, df_val, sens, entradas):
    rep, tr, pa = r["replicas"], r["transitorio"], r["puntoA"]
    est_ = tabla_a[(tabla_a.datos == "estable") & tabla_a.medida.isin(["ts", "w", "wq", "rho"])]
    est_ = est_[["cajero", "medida", "media", "desv", "li", "ls", "min", "max"]]
    rec = r["puntoC"]["recomendado"]
    l = [
        "# Resultados de la simulación – Parqueaderos Supercentro",
        "",
        "> Archivo generado automáticamente por `python main.py`. No editar a mano.",
        "",
        "## Estado estable y número de réplicas",
        f"- Piloto: {rep['piloto']} réplicas de {config.T_SIM:.0f} min.",
        f"- Wq: la media acumulada queda dentro de ±{config.TOLERANCIA_MEDIA:.0%} desde la réplica "
        f"{rep['n_estable_wq']}; precisión ±{config.PRECISION_RELATIVA:.0%} exige {rep['n_precision_wq']}.",
        f"- TS: estabiliza en {rep['n_estable_ts']}; precisión exige {rep['n_precision_ts']}.",
        f"- **Réplicas usadas: n = {rep['n_elegido']}**.",
        f"- Calentamiento (transitorio) eliminado: **{tr['t_calentamiento_min']:.0f} min** iniciales de cada jornada.",
        "",
        "## Punto A – Cajeros (estado estable, IC95)",
        tabla_md(est_),
        "",
    ]
    for col, nom in (("ts", "tiempo de atención (TS)"), ("w", "tiempo en el sistema (W)"),
                     ("wq", "tiempo en cola (Wq)")):
        b = pa["estable"][col]
        l.append(f"- {nom}: menor = cajero {b['menor']}, mayor = cajero {b['mayor']} "
                 f"(ANOVA F = {b['anova']['F']:.2f}, p = {b['anova']['p_valor']:.3f}).")
    l += ["", "## Punto B – Usuarios por tipo (total 3 cajeros)", tabla_md(tabla_b), "",
          "## Punto C – Escenarios",
          tabla_md(tabla_c[["id", "nombre", "wq", "wq_ls", "rho_max", "lq_fila", "p_espera5",
                            "horas_espera_jornada", "cumple", "wq_estres", "cumple_estres"]]), "",
          f"**Recomendado:** {rec['id']} – {rec['nombre']}" if rec else "Ningún escenario cumple.",
          (f"**Contingencia (resiste +10 % de demanda):** {r['puntoC']['contingencia']['id']} – "
           f"{r['puntoC']['contingencia']['nombre']}") if r["puntoC"]["contingencia"] else "",
          "", "## Punto D – Verificación y validación",
          f"- Acoplamiento Lindley vs lista de eventos: diferencia máxima = {r['puntoD']['acoplamiento_max_diferencia']:.2e} min.",
          f"- Ley de Little: error medio = {r['puntoD']['little_error_medio_pct']:.2f} %.",
          "", tabla_md(entradas), "", tabla_md(df_val), "", "### Sensibilidad", tabla_md(sens), "",
          "## Punto E – Antes y después del transitorio", tabla_md(tabla_e), ""]
    (RES / "RESULTADOS.md").write_text("\n".join(l), encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--rapido", action="store_true", help="corrida corta de prueba")
    main(ap.parse_args().rapido)
