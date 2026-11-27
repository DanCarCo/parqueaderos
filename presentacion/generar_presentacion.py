"""
Genera las diapositivas del video (pitch de 7 min, 3 presentadores, Círculo
Dorado de Simon Sinek: POR QUÉ -> CÓMO -> QUÉ).

Lee las cifras de ../resultados/resumen.json y las figuras de ../figuras,
por lo que debe ejecutarse después de `python main.py`.

    python presentacion/generar_presentacion.py
"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent
FIG = RAIZ / "figuras"
SALIDA = AQUI / "Presentacion_Parqueaderos_Supercentro.pptx"

# Paleta: asfalto + amarillo de señal de parqueo
ASFALTO = RGBColor(0x26, 0x32, 0x38)
ASFALTO2 = RGBColor(0x37, 0x47, 0x4F)
AMARILLO = RGBColor(0xF2, 0xC1, 0x4E)
BLANCO = RGBColor(0xFF, 0xFF, 0xFF)
GRIS = RGBColor(0x60, 0x6B, 0x73)
GRIS_CLARO = RGBColor(0xEE, 0xF1, 0xF3)
VERDE = RGBColor(0x2A, 0x9D, 0x8F)
ROJO = RGBColor(0xD6, 0x48, 0x3B)
TITULO_FONT, CUERPO_FONT = "Arial", "Calibri"

ETAPA = {"por": ("POR QUÉ", AMARILLO), "como": ("CÓMO", VERDE), "que": ("QUÉ", ROJO)}


# ---------------------------------------------------------------- utilidades
def num(v, d=1):
    return f"{v:.{d}f}".replace(".", ",")


def texto(slide, txt, x, y, w, h, size=16, bold=False, color=ASFALTO, align=PP_ALIGN.LEFT,
          font=CUERPO_FONT, anchor=MSO_ANCHOR.TOP, italic=False):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    lineas = txt if isinstance(txt, list) else [txt]
    for i, linea in enumerate(lineas):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        r = p.add_run()
        r.text = linea
        f = r.font
        f.size, f.bold, f.italic, f.name = Pt(size), bold, italic, font
        f.color.rgb = color
        p.space_after = Pt(size * 0.45)
    return tb


def vinetas(slide, items, x, y, w, h, size=16, color=ASFALTO):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, it in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        negrita, resto = (it if isinstance(it, tuple) else ("", it))
        if negrita:
            r = p.add_run()
            r.text = negrita + " "
            r.font.bold = True
            r.font.size, r.font.name, r.font.color.rgb = Pt(size), CUERPO_FONT, color
        r = p.add_run()
        r.text = resto
        r.font.size, r.font.name, r.font.color.rgb = Pt(size), CUERPO_FONT, color
        p.space_after = Pt(10)
    return tb


def caja(slide, x, y, w, h, color, radio=True):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radio else MSO_SHAPE.RECTANGLE,
                               Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = color
    s.line.fill.background()
    s.shadow.inherit = False
    if radio:
        s.adjustments[0] = 0.12
    return s


def imagen(slide, ruta, x, y, w, h):
    """Inserta la imagen ajustada (sin deformar) y centrada en la caja."""
    iw, ih = Image.open(ruta).size
    escala = min(w / iw, h / ih)
    ww, hh = iw * escala, ih * escala
    return slide.shapes.add_picture(str(ruta), Inches(x + (w - ww) / 2), Inches(y + (h - hh) / 2),
                                    Inches(ww), Inches(hh))


def señal_p(slide, x, y, lado=0.9, fondo=AMARILLO, letra=ASFALTO):
    """Motivo visual: señal de parqueadero."""
    s = caja(slide, x, y, lado, lado, fondo)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = "P"
    r.font.size, r.font.bold, r.font.name = Pt(lado * 46), True, TITULO_FONT
    r.font.color.rgb = letra
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE


def diapositiva(prs, etapa=None, titulo=None, oscuro=False, presentador=None, notas=""):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    fondo = s.background.fill
    fondo.solid()
    fondo.fore_color.rgb = ASFALTO if oscuro else BLANCO
    if etapa:
        nombre, color = ETAPA[etapa]
        et = caja(s, 0.6, 0.45, 1.55, 0.42, color)
        tf = et.text_frame
        tf.margin_top = tf.margin_bottom = 0
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = nombre
        r.font.size, r.font.bold, r.font.name = Pt(13), True, TITULO_FONT
        r.font.color.rgb = ASFALTO if etapa == "por" else BLANCO
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    if titulo:
        texto(s, titulo, 0.6, 0.95, 12.1, 0.9, size=32, bold=True, font=TITULO_FONT,
              color=BLANCO if oscuro else ASFALTO)
    if presentador:
        texto(s, presentador, 9.7, 0.45, 3.0, 0.42, size=12, color=GRIS, align=PP_ALIGN.RIGHT,
              anchor=MSO_ANCHOR.MIDDLE)
    if notas:
        s.notes_slide.notes_text_frame.text = notas
    return s


def cifra(slide, valor, etiqueta, x, y, w, color=ASFALTO, size=54, color_etq=GRIS):
    texto(slide, valor, x, y, w, 1.0, size=size, bold=True, font=TITULO_FONT, color=color)
    texto(slide, etiqueta, x, y + 1.0, w, 0.8, size=14, color=color_etq)


# ---------------------------------------------------------------- contenido
def construir(r):
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    e = {x["id"]: x for x in r["puntoC"]["escenarios"]}
    e0, rec, cont = e["E0"], r["puntoC"]["recomendado"], r["puntoC"]["contingencia"]
    rep, trans = r["replicas"], r["transitorio"]
    pa = r["puntoA"]["estable"]
    pe = {x["medida"]: x for x in r["puntoE"]}
    pb = {x["tipo"]: x for x in r["puntoB"]["tabla"]}
    pdv = r["puntoD"]
    P1, P2, P3 = "Presentador 1", "Presentador 2", "Presentador 3"

    # 1 ─ Portada
    s = diapositiva(prs, oscuro=True, notas="P1 abre. Ver guion, bloque 0:00-0:25.")
    señal_p(s, 0.8, 0.8, 1.2)
    texto(s, "¿Alcanzan tres cajeros?", 0.8, 2.4, 11.5, 1.2, size=50, bold=True,
          font=TITULO_FONT, color=BLANCO)
    texto(s, "Simulación del pago de parqueaderos del centro comercial Supercentro",
          0.8, 3.6, 11.5, 0.7, size=22, color=AMARILLO)
    texto(s, "Diplomado en Simulación · Módulo 4 · Actividad didáctica 2", 0.8, 5.9, 8, 0.5,
          size=14, color=RGBColor(0xB0, 0xBE, 0xC5))
    texto(s, f"{P1} · {P2} · {P3}", 0.8, 6.35, 8, 0.5, size=14,
          color=RGBColor(0xB0, 0xBE, 0xC5))

    # 2 ─ Por qué
    s = diapositiva(prs, "por", "La última impresión es la fila para pagar",
                    presentador=P1, notas="P1: el porqué. La experiencia termina en el cajero.")
    cifra(s, f"{e0['wq']:.0f} min", "de espera promedio en fila antes de pagar\n(situación actual, estado estable)",
          0.8, 2.3, 3.8, color=ROJO, size=60)
    cifra(s, f"{e0['p_espera5']:.0%}", "de los usuarios espera\nmás de 5 minutos", 4.9, 2.3, 3.6,
          color=ROJO, size=60)
    cifra(s, f"{e0['horas_espera_jornada']:.0f} h", "horas-cliente en fila por salida\nentre las 15:00 y las 22:00",
          8.8, 2.3, 4.0, color=ROJO, size=60)
    caja(s, 0.8, 5.1, 11.7, 1.4, GRIS_CLARO)
    texto(s, "Creemos que una compra no termina en la tienda: termina cuando el carro sale. "
             "Si la salida castiga al cliente, el centro comercial pierde lo que ganó adentro.",
          1.1, 5.25, 11.1, 1.1, size=18, italic=True, color=ASFALTO, anchor=MSO_ANCHOR.MIDDLE)

    # 3 ─ La pregunta
    s = diapositiva(prs, "por", "La pregunta: ¿tres cajeros por salida son suficientes?",
                    presentador=P1, notas="P1: presenta el caso y los 4 tipos de usuario.")
    filas = [("Tipo", "% usuarios", "Uso del cajero", "Entre llegadas", "ρ si estuviera solo")]
    for t in pdv["teoria_por_tipo"]:
        filas.append((t["tipo"], f"{t['p']:.1%}".replace(".", ","),
                      f"{1 / t['mu']:.0f} min", f"{1 / t['lambda']:.0f} min", f"{t['rho']:.2f}".replace(".", ",")))
    tabla = s.shapes.add_table(len(filas), 5, Inches(0.6), Inches(2.0), Inches(7.6), Inches(3.0)).table
    for i, fila in enumerate(filas):
        for j, v in enumerate(fila):
            c = tabla.cell(i, j)
            c.text = v
            p = c.text_frame.paragraphs[0]
            p.font.size, p.font.name = Pt(15), CUERPO_FONT
            p.font.bold = i == 0
            p.font.color.rgb = BLANCO if i == 0 else ASFALTO
            p.alignment = PP_ALIGN.CENTER if j else PP_ALIGN.LEFT
            c.fill.solid()
            c.fill.fore_color.rgb = ASFALTO if i == 0 else (GRIS_CLARO if i % 2 else BLANCO)
    texto(s, "* El enunciado solo dice que el 55 % restante son lentos o muy lentos: asumimos 27,5 % / 27,5 %.",
          0.6, 5.2, 7.6, 0.6, size=11, color=GRIS)
    caja(s, 8.7, 2.0, 4.0, 3.6, ASFALTO)
    texto(s, ["3 cajeros por salida", "Filas independientes", "Sin cambio de fila", "Sin deserción",
              "Cada cajero = M/M/1"], 9.0, 2.25, 3.5, 3.2, size=18, color=BLANCO)
    texto(s, "Usuarios normales con ρ = 1: solos, su fila crecería sin límite.", 0.6, 5.85, 12, 0.6,
          size=15, bold=True, color=ROJO)

    # 4 ─ Cómo: el modelo
    s = diapositiva(prs, "como", "Cómo: un gemelo digital de la salida en Python",
                    presentador=P2, notas="P2: explica el modelo y los supuestos.")
    pasos = [("1", "Llega un usuario", "Se sortea su tipo\n25 / 20 / 27,5 / 27,5 %"),
             ("2", "Tiempo entre llegadas", "Exponencial con la\nmedia de su tipo"),
             ("3", "Fila FIFO", "Espera si el cajero\nestá ocupado"),
             ("4", "Paga", "Uso exponencial con\nla media de su tipo")]
    for i, (n, t, d) in enumerate(pasos):
        x = 0.6 + i * 3.1
        caja(s, x, 2.1, 2.8, 2.3, GRIS_CLARO)
        señal_p(s, x + 0.2, 2.3, 0.6, fondo=VERDE, letra=BLANCO)
        s.shapes[-1].text_frame.paragraphs[0].runs[0].text = n
        texto(s, t, x + 0.2, 3.0, 2.5, 0.5, size=17, bold=True)
        texto(s, d, x + 0.2, 3.5, 2.5, 0.9, size=14, color=GRIS)
    vinetas(s, [("Jornada:", "720 min (10:00-22:00), arranca vacía."),
                ("Mezcla:", "llegadas cada 4,65 min, servicio de 3,6 min → ρ = 0,77 por cajero."),
                ("Reproducible:", "semilla fija, 11 pruebas unitarias, todo en GitHub.")],
            0.6, 4.8, 12, 1.9, size=16)

    # 5 ─ Cómo: réplicas
    s = diapositiva(prs, "como", "¿Cuántas réplicas? Hasta que la media se estabiliza",
                    presentador=P2, notas="P2: técnica de la media acumulada.")
    imagen(s, FIG / "fig01_media_acumulada_wq.png", 0.5, 1.9, 8.2, 4.9)
    cifra(s, f"{rep['n_elegido']}", "réplicas de una jornada completa", 9.1, 2.0, 3.8, color=VERDE)
    vinetas(s, [("Piloto:", f"{rep['piloto']} réplicas."),
                ("Estabilidad:", f"media en ±2 % desde la réplica {rep['n_estable_wq']}."),
                ("Precisión:", f"IC95 ≤ ±5 % con {rep['n_precision_wq']}.")], 9.1, 4.0, 3.9, 2.6, size=15)

    # 6 ─ Cómo: transitorio
    s = diapositiva(prs, "como", "Las primeras horas engañan: eliminamos el transitorio",
                    presentador=P2, notas="P2: Welch + MSER-5, antes y después.")
    imagen(s, FIG / "fig04_transitorio_welch.png", 0.5, 1.9, 8.2, 4.9)
    cifra(s, f"{trans['t_calentamiento_min']:.0f} min", "de calentamiento descartados (Welch + MSER-5)",
          9.1, 2.0, 3.9, color=VERDE)
    wa, wd = pe["Wq"]["antes"], pe["Wq"]["despues"]
    vinetas(s, [("Antes:", f"Wq = {num(wa)} min"), ("Después:", f"Wq = {num(wd)} min"),
                ("", f"Con la fila arrancando vacía, la espera se subestima un {abs(pe['Wq']['cambio_pct']):.0f} %.")],
            9.1, 4.0, 3.9, 2.6, size=15)

    # 7 ─ Cómo: V&V
    s = diapositiva(prs, "como", "¿Confiamos en el modelo? Verificar, calibrar, validar",
                    presentador=P2, notas="P2: V&V con cifras.")
    imagen(s, FIG / "fig07_proceso_vv.png", 0.5, 1.9, 7.9, 4.9)
    tarjetas = [("Verificación", f"Dos implementaciones, diferencia {pdv['acoplamiento_max_diferencia']:.0f} min · Little {num(pdv['little_error_medio_pct'], 2)} %"),
                ("Calibración", "Sensibilidad ±10 %: el servicio de muy lentos es el parámetro más sensible"),
                ("Validación", f"vs fórmulas M/M/1: error máx. {num(pdv['validacion_max_error_pct'])} %, teoría dentro del IC95 en {pdv['validacion_teorico_en_ic_pct']:.0f} %")]
    for i, (t, d) in enumerate(tarjetas):
        y = 1.95 + i * 1.6
        caja(s, 8.7, y, 4.1, 1.42, GRIS_CLARO)
        texto(s, t, 8.9, y + 0.1, 3.8, 0.4, size=16, bold=True, color=VERDE)
        texto(s, d, 8.9, y + 0.5, 3.8, 0.9, size=13)

    # 8 ─ Qué: punto A
    s = diapositiva(prs, "que", "A. Los tres cajeros se comportan igual",
                    presentador=P3, notas="P3: punto A, menor y mayor tiempo de atención.")
    imagen(s, FIG / "fig05_comparacion_cajeros.png", 0.5, 1.9, 8.6, 4.4)
    ts = pa["ts"]
    vinetas(s, [("Menor TS:", f"cajero {ts['menor']} ({num(ts['medias'][str(ts['menor'])], 2)} min)"),
                ("Mayor TS:", f"cajero {ts['mayor']} ({num(ts['medias'][str(ts['mayor'])], 2)} min)"),
                ("Menor / mayor Wq:", f"cajero {pa['wq']['menor']} / cajero {pa['wq']['mayor']}"),
                ("ANOVA:", f"p = {num(ts['anova']['p_valor'], 2)} → la diferencia es azar, no un cajero peor.")],
            9.4, 2.0, 3.6, 4.3, size=15)
    texto(s, "El problema no es un cajero: es el diseño de la fila.", 0.6, 6.45, 12, 0.5,
          size=17, bold=True, color=ROJO)

    # 9 ─ Qué: punto B
    s = diapositiva(prs, "que", "B. Más de la mitad de quienes pagan son lentos",
                    presentador=P3, notas="P3: punto B, promedio de usuarios por tipo.")
    imagen(s, FIG / "fig06_usuarios_por_tipo.png", 0.5, 1.9, 8.6, 3.6)
    for i, t in enumerate(["Rápido", "Normal", "Lento", "Muy lento"]):
        x = 0.6 + i * 2.15
        texto(s, f"{pb[t]['atendidos_jornada_media']:.0f}", x, 5.6, 2.0, 0.7, size=30, bold=True,
              font=TITULO_FONT, color=ASFALTO)
        texto(s, f"{t.lower()}s / jornada", x, 6.25, 2.0, 0.4, size=13, color=GRIS)
    caja(s, 9.4, 2.0, 3.5, 4.4, ASFALTO)
    frac_l = ((pb["Lento"]["en_sistema_L_media"] + pb["Muy lento"]["en_sistema_L_media"])
              / sum(x["en_sistema_L_media"] for x in pb.values()))
    cifra(s, f"{r['puntoB']['total_jornada']:.0f}", "usuarios por salida\nen cada jornada",
          9.65, 2.2, 3.1, color=AMARILLO, color_etq=BLANCO)
    cifra(s, f"{frac_l:.0%}", "de las personas en fila\nson lentas o muy lentas",
          9.65, 4.2, 3.1, color=AMARILLO, color_etq=BLANCO)

    # 10 ─ Qué: criterio
    s = diapositiva(prs, "que", "Criterio de decisión, fijado antes de ver resultados",
                    presentador=P3, notas="P3: criterio del equipo.")
    crit = r["parametros"]["criterio"]
    cs = [("Wq ≤ %g min" % crit["wq_max"], "tiempo medio en cola"),
          ("ρ ≤ %s" % str(crit["rho_max"]).replace(".", ","), "utilización del cajero más cargado"),
          ("Lq ≤ %g" % crit["lq_max"], "personas en cada fila"),
          ("≤ %d %%" % (crit["p_espera5_max"] * 100), "de usuarios espera más de 5 min")]
    for i, (v, d) in enumerate(cs):
        x = 0.6 + i * 3.1
        caja(s, x, 2.1, 2.8, 2.2, GRIS_CLARO)
        texto(s, v, x + 0.2, 2.35, 2.5, 0.8, size=28, bold=True, font=TITULO_FONT, color=VERDE)
        texto(s, d, x + 0.2, 3.25, 2.5, 0.9, size=15, color=ASFALTO)
    vinetas(s, [("Conservador:", "se evalúa el límite superior del IC95, no la media."),
                ("Regla:", "cumplir los 4 → el de menos cajeros → el de menor espera."),
                ("Robustez:", "repetir con +10 % de demanda para tener un plan B.")],
            0.6, 4.7, 12, 2.0, size=17)

    # 11 ─ Qué: escenarios
    s = diapositiva(prs, "que", "C. Siete escenarios contra el criterio",
                    presentador=P3, notas="P3: resultados de los escenarios.")
    imagen(s, FIG / "fig14_escenarios.png", 0.4, 1.85, 12.5, 5.4)

    # 12 ─ Recomendación
    s = diapositiva(prs, oscuro=True, notas="P3: recomendación y plan B.")
    señal_p(s, 0.6, 0.45, 0.6)
    texto(s, "Recomendación: una sola fila, los mismos tres cajeros", 1.4, 0.4, 11.5, 0.8,
          size=30, bold=True, font=TITULO_FONT, color=BLANCO)
    for i, (et, a, b, col) in enumerate([
            ("HOY (E0)", f"{num(e0['wq'])} min", f"{e0['p_espera5']:.0%} espera > 5 min", ROJO),
            (f"AHORA ({rec['id']})", f"{num(rec['wq'])} min", f"{rec['p_espera5']:.0%} espera > 5 min · $0 en equipos", AMARILLO),
            (f"PLAN B ({cont['id']})", f"{num(cont['wq'])} min", f"{cont['p_espera5']:.0%} espera > 5 min · +1 cajero", VERDE)]):
        x = 0.6 + i * 4.15
        caja(s, x, 1.7, 3.85, 3.3, ASFALTO2)
        texto(s, et, x + 0.25, 1.85, 3.4, 0.5, size=16, bold=True, color=col)
        texto(s, a, x + 0.25, 2.4, 3.4, 1.1, size=50, bold=True, font=TITULO_FONT, color=BLANCO)
        texto(s, "espera promedio en fila", x + 0.25, 3.5, 3.4, 0.4, size=13,
              color=RGBColor(0xB0, 0xBE, 0xC5))
        texto(s, b, x + 0.25, 3.95, 3.4, 0.9, size=14, color=RGBColor(0xEC, 0xEF, 0xF1))
    vinetas(s, [("Por qué fila única:", "nadie queda atrapado detrás de un usuario muy lento mientras otro cajero está libre."),
                ("Cuándo activar el plan B:", f"con +10 % de demanda la fila única pasa a {num(rec['wq_estres'])} min y deja de cumplir."),
                ("Antes de invertir:", "medir en campo los tiempos de los usuarios lentos, que son el parámetro más sensible.")],
            0.6, 5.25, 12.2, 2.0, size=15, color=BLANCO)

    # 13 ─ Cierre
    s = diapositiva(prs, oscuro=True, notas="P1 cierra regresando al porqué.")
    señal_p(s, 0.8, 0.8, 1.2)
    texto(s, "La compra termina cuando el carro sale", 0.8, 2.4, 11.8, 1.0, size=44, bold=True,
          font=TITULO_FONT, color=BLANCO)
    texto(s, "Simular antes de construir nos dejó probar siete decisiones sin poner un solo cajero ni "
             "hacer esperar a un solo cliente.", 0.8, 3.5, 11.5, 1.0, size=20, color=AMARILLO)
    texto(s, ["Código, datos, figuras y bitácora de decisiones:", "github.com/<usuario>/parqueaderos"],
          0.8, 5.6, 11, 1.0, size=16, color=RGBColor(0xB0, 0xBE, 0xC5))
    return prs


if __name__ == "__main__":
    resumen = json.loads((RAIZ / "resultados" / "resumen.json").read_text(encoding="utf-8"))
    construir(resumen).save(SALIDA)
    print(f"Presentación guardada en {SALIDA}")
