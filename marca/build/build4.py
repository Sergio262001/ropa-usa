"""Ronda 4: tres conceptos con personaje (mascota). Cada personaje es una parte real del negocio.
Uso: python3 build4.py  →  ../propuesta-{10,11,12}-*.html y ../logos/
"""
import os
import build as b1

OUT = b1.OUT
INK = "#1d1a24"


def svg(inner, vb="0 0 400 400", label=""):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" role="img" aria-label="{label}">{inner}</svg>'


# ---------------------------------------------------------------------
# Personaje 1: DOÑA OFE (Mamá Sabe): la mamá que revisa etiquetas
# ---------------------------------------------------------------------
M_SKIN, M_HAIR, M_GLS, M_SHIRT, M_GOLD, M_CRM = "#c3825a", "#2a1712", "#e6337a", "#13897a", "#f2b134", "#fff4e6"


def dona(expr="feliz"):
    eyes = {
        "feliz": f'<circle cx="160" cy="204" r="10" fill="{INK}"/><circle cx="240" cy="204" r="10" fill="{INK}"/>',
        "guino": f'<circle cx="160" cy="204" r="10" fill="{INK}"/><path d="M224 206 Q240 194 256 206" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>',
        "sospecha": f'<ellipse cx="160" cy="206" rx="11" ry="5" fill="{INK}"/><ellipse cx="240" cy="206" rx="11" ry="5" fill="{INK}"/>',
    }[expr]
    brows = {
        "feliz": "M134 154 Q160 142 186 154 M214 154 Q240 142 266 154",
        "guino": "M134 154 Q160 142 186 154 M214 160 Q240 152 266 160",
        "sospecha": "M134 158 L186 170 M214 150 Q240 136 266 148",
    }[expr]
    mouth = {
        "feliz": f'<path d="M166 250 Q200 294 234 250 Z" fill="{INK}"/><path d="M180 270 Q200 282 220 270" fill="#ff8a9a"/>',
        "guino": f'<path d="M172 258 Q200 280 228 258" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>',
        "sospecha": f'<path d="M180 266 Q200 258 222 268" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>',
    }[expr]
    extra = ""
    if expr == "sospecha":  # sostiene una etiqueta
        extra = (f'<g transform="rotate(-14 320 300)"><path d="M290 262 H350 L366 280 V340 H290Z" fill="{M_CRM}" stroke="{INK}" stroke-width="5"/>'
                 f'<circle cx="350" cy="282" r="5" fill="{INK}"/><text x="326" y="320" font-family="Futura,sans-serif" font-weight="700" font-size="22" text-anchor="middle" fill="{M_GLS}">$$</text></g>')
    return f'''
  <circle cx="200" cy="188" r="122" fill="{M_HAIR}"/><circle cx="200" cy="60" r="46" fill="{M_HAIR}"/>
  <rect x="168" y="70" width="64" height="12" rx="6" fill="{M_GLS}"/>
  <path d="M76 400 Q76 296 200 296 Q324 296 324 400Z" fill="{M_SHIRT}"/>
  <path d="M160 296 L200 336 L240 296" fill="{M_CRM}"/>
  <rect x="176" y="250" width="48" height="56" fill="{M_SKIN}"/>
  <ellipse cx="200" cy="200" rx="92" ry="102" fill="{M_SKIN}"/>
  <path d="M106 176 Q122 92 200 94 Q278 92 294 176 Q252 128 200 140 Q148 128 106 176Z" fill="{M_HAIR}"/>
  <circle cx="108" cy="238" r="17" fill="none" stroke="{M_GOLD}" stroke-width="7"/><circle cx="292" cy="238" r="17" fill="none" stroke="{M_GOLD}" stroke-width="7"/>
  <circle cx="136" cy="238" r="14" fill="#ff6f8a" opacity=".35"/><circle cx="264" cy="238" r="14" fill="#ff6f8a" opacity=".35"/>
  {eyes}
  <circle cx="160" cy="204" r="35" fill="#fff" fill-opacity=".25" stroke="{M_GLS}" stroke-width="10"/>
  <circle cx="240" cy="204" r="35" fill="#fff" fill-opacity=".25" stroke="{M_GLS}" stroke-width="10"/>
  <path d="M195 200 Q200 192 205 200" stroke="{M_GLS}" stroke-width="8" fill="none"/>
  <path d="{brows}" stroke="{M_HAIR}" stroke-width="9" fill="none" stroke-linecap="round"/>
  {mouth}{extra}'''


# ---------------------------------------------------------------------
# Personaje 2: TOBI (Buen Olfato): sabueso que huele ofertas y réplicas
# ---------------------------------------------------------------------
D_FUR, D_LIGHT, D_EAR, D_CAP, D_NAVY, D_MUS = "#b0703a", "#f3dcb8", "#6e3d17", "#e63b2e", "#1c2541", "#f4b400"


def tobi(expr="feliz"):
    eyes = {
        "feliz": f'<path d="M148 196 Q165 180 182 196 M218 196 Q235 180 252 196" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>',
        "olfatea": f'<path d="M148 190 Q165 200 182 190 M218 190 Q235 200 252 190" stroke="{INK}" stroke-width="8" fill="none" stroke-linecap="round"/>',
        "alerta": (f'<circle cx="165" cy="190" r="16" fill="#fff"/><circle cx="235" cy="190" r="16" fill="#fff"/>'
                   f'<circle cx="168" cy="192" r="9" fill="{INK}"/><circle cx="238" cy="192" r="9" fill="{INK}"/>'
                   f'<path d="M144 160 L182 168 M256 160 L218 168" stroke="{D_EAR}" stroke-width="8" stroke-linecap="round"/>'),
    }[expr]
    extra = ""
    if expr == "feliz":
        extra = f'<path d="M188 272 Q200 314 214 272Z" fill="#ff7a8a" stroke="{INK}" stroke-width="4"/>'
    if expr == "olfatea":
        extra = "".join(f'<path d="M{x} {y} q12 -10 24 0 t24 0" stroke="{D_NAVY}" stroke-width="6" fill="none" stroke-linecap="round" opacity=".7"/>' for x, y in ((250, 216), (262, 240), (250, 264)))
    if expr == "alerta":
        extra = f'<text x="312" y="120" font-family="\'Arial Black\',sans-serif" font-size="80" fill="{D_CAP}">!</text>'
    return f'''
  <path d="M90 400 Q100 296 200 296 Q300 296 310 400Z" fill="{D_FUR}"/>
  <rect x="140" y="292" width="120" height="24" rx="12" fill="{D_MUS}"/><circle cx="200" cy="330" r="16" fill="{D_MUS}" stroke="{INK}" stroke-width="4"/>
  <ellipse cx="112" cy="222" rx="40" ry="96" fill="{D_EAR}" transform="rotate(14 112 222)"/>
  <ellipse cx="288" cy="222" rx="40" ry="96" fill="{D_EAR}" transform="rotate(-14 288 222)"/>
  <ellipse cx="200" cy="196" rx="102" ry="108" fill="{D_FUR}"/>
  <ellipse cx="200" cy="258" rx="70" ry="52" fill="{D_LIGHT}"/>
  <path d="M100 154 Q106 66 200 64 Q294 66 300 154 Q200 126 100 154Z" fill="{D_CAP}"/>
  <path d="M100 154 Q200 126 300 154 L330 158 Q300 170 290 160 Q200 140 106 164Z" fill="#b82a20"/>
  <circle cx="200" cy="66" r="9" fill="#b82a20"/>
  {eyes}
  <ellipse cx="200" cy="234" rx="28" ry="19" fill="{INK}"/><ellipse cx="192" cy="228" rx="8" ry="5" fill="#fff" opacity=".6"/>
  <path d="M200 252 V266 M200 266 Q182 284 166 270 M200 266 Q218 284 234 270" stroke="{INK}" stroke-width="6" fill="none" stroke-linecap="round"/>
  {extra}'''


# ---------------------------------------------------------------------
# Personaje 3: CAJO (Destape): la caja que viaja con los originales
# ---------------------------------------------------------------------
C_BOX, C_SIDE, C_TOP, C_TAPE, C_RED, C_BLUE, C_PAPER = "#d39a5c", "#a8743f", "#e8b878", "#efe0bd", "#ff5a3c", "#2f6bff", "#f6efe4"


def cajo(expr="feliz"):
    face = {
        "feliz": (f'<circle cx="168" cy="220" r="11" fill="{INK}"/><circle cx="232" cy="220" r="11" fill="{INK}"/>'
                  f'<path d="M168 252 Q200 286 232 252Z" fill="{INK}"/>'),
        "wow": (f'<circle cx="168" cy="216" r="15" fill="#fff" stroke="{INK}" stroke-width="5"/><circle cx="232" cy="216" r="15" fill="#fff" stroke="{INK}" stroke-width="5"/>'
                f'<circle cx="168" cy="218" r="7" fill="{INK}"/><circle cx="232" cy="218" r="7" fill="{INK}"/>'
                f'<ellipse cx="200" cy="266" rx="16" ry="20" fill="{INK}"/>'),
        "guino": (f'<circle cx="168" cy="220" r="11" fill="{INK}"/><path d="M220 222 Q232 210 244 222" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>'
                  f'<path d="M172 256 Q200 276 228 256" stroke="{INK}" stroke-width="7" fill="none" stroke-linecap="round"/>'),
    }[expr]
    arm_r = ("M290 230 Q330 220 338 182" if expr != "wow" else "M290 220 Q330 190 330 150")
    arm_l = ("M110 230 Q76 240 70 270" if expr != "wow" else "M110 220 Q70 190 70 150")
    pop = ""
    if expr == "wow":
        pop = "".join(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{C_RED}" stroke-width="8" stroke-linecap="round"/>' for x1, y1, x2, y2 in ((200, 52, 200, 22), (150, 62, 132, 36), (250, 62, 268, 36)))
    shoe = lambda x: (f'<path d="M{x-34} 366 Q{x-34} 344 {x-12} 344 L{x+6} 344 Q{x+14} 356 {x+36} 358 Q{x+44} 360 {x+44} 370 L{x+44} 374 L{x-34} 374Z" fill="#fff" stroke="{INK}" stroke-width="5" stroke-linejoin="round"/>'
                      f'<rect x="{x-34}" y="372" width="78" height="10" rx="4" fill="{C_RED}" stroke="{INK}" stroke-width="4"/>')
    return f'''
  <path d="M172 308 V346 M228 308 V346" stroke="{INK}" stroke-width="12" stroke-linecap="round"/>
  {shoe(164)}{shoe(232)}
  <path d="{arm_l} M{arm_r[1:]}" stroke="{INK}" stroke-width="11" fill="none" stroke-linecap="round"/>
  <polygon points="290,140 326,116 326,284 290,312" fill="{C_SIDE}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <polygon points="110,140 146,116 326,116 290,140" fill="{C_TOP}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <polygon points="110,140 58,112 96,84 146,116" fill="{C_TOP}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <polygon points="326,116 372,92 344,64 290,92" fill="{C_TOP}" stroke="{INK}" stroke-width="6" stroke-linejoin="round"/>
  <rect x="110" y="140" width="180" height="172" rx="6" fill="{C_BOX}" stroke="{INK}" stroke-width="6"/>
  <rect x="184" y="143" width="32" height="40" fill="{C_TAPE}"/>
  <circle cx="146" cy="248" r="12" fill="#ff6f6f" opacity=".35"/><circle cx="254" cy="248" r="12" fill="#ff6f6f" opacity=".35"/>
  {face}{pop}
  <text x="276" y="300" font-family="Menlo,monospace" font-size="13" text-anchor="end" fill="{C_SIDE}">FRÁGIL ↑</text>'''


# ---------------------------------------------------------------------
# Marcas
# ---------------------------------------------------------------------
BRANDS = [
    dict(
        slug="10-mama-sabe", name="Mamá Sabe", num="G", concept="La que sabe", char=dona, char_name="Doña Ofe",
        a=M_SHIRT, b=M_CRM, c=M_GLS, d=M_GOLD, cover_bg=M_CRM, cover_fg=INK,
        hfont="Futura,'Avenir Next',sans-serif;font-weight:700", hstyle="",
        word=lambda: (f'<text x="300" y="96" font-family="Futura,\'Avenir Next\',sans-serif" font-weight="700" font-size="104" text-anchor="middle" fill="{INK}" letter-spacing="-2">mamá</text>'
                      f'<text x="300" y="196" font-family="Georgia,serif" font-weight="700" font-style="italic" font-size="110" text-anchor="middle" fill="{M_GLS}">sabe.</text>'),
        tagline="Mamá sabe dónde está lo original.",
        alt=["¿Original? Mamá ya lo revisó.", "Mamá no compra cualquier cosa.", "Lo que mamá escoge, se agota."],
        story=("Detrás del negocio hay alguien real: la mamá que recorre las tiendas de saldos, revisa etiqueta por etiqueta y solo se lleva lo que vale la pena. "
               "Todos tenemos una mamá con <b>ojo clínico</b> para las ofertas. La marca convierte eso en su promesa: si Mamá lo escogió, es original y está a buen precio."),
        char_desc=("<b>Doña Ofe</b> (de «oferta»). Gafas grandes, moño alto, aretes dorados. Revisa todo dos veces, no se deja meter cuento y siempre sabe cuánto cuesta en otra parte. "
                   "Cariñosa, pero exigente."),
        poses=[("feliz", "Encontró algo bueno"), ("guino", "«Esto se lo guardé a usted»"), ("sospecha", "Revisando la etiqueta")],
        voice_do=["Hablar como mamá: «mijo», «eso no se deja ahí», «¿vio?»", "Doña Ofe aparece cuando hay hallazgo o consejo", "Humor cariñoso, nunca burla"],
        voice_dont=["Usar la cara de una persona real", "Ponerla en todas las publicaciones", "Regaños pesados o estereotipos"],
        discord=("Doña Ofe", "Mijo, ¡mire esto! 👀", "Air Jordan 1 Low · US$55 (antes US$115, −52 %)<br>Ganancia estimada 35 %. Yo lo pediría ya."),
        post=("Mamá lo encontró", "Chaqueta Columbia · talla M · original"),
        palette=[("Verde Ofe", M_SHIRT, "Color principal"), ("Crema", M_CRM, "Fondo"), ("Fucsia gafas", M_GLS, "Acento, «sabe»"), ("Dorado", M_GOLD, "Detalles"), ("Tinta", INK, "Texto")],
        fonts=[("Títulos", "Futura Bold + Georgia Italic", "Futura,sans-serif;font-weight:700", "mamá <i style='font-family:Georgia;color:#e6337a'>sabe.</i>"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Revisado etiqueta por etiqueta.")],
        fit=["Mejor para: toda la tienda", "Se siente: cálido, confiable, con humor", "Diferencial: nadie en sneakers usa a «la mamá»"],
    ),
    dict(
        slug="11-buen-olfato", name="Buen Olfato", num="H", concept="El radar", char=tobi, char_name="Tobi",
        a=D_NAVY, b="#fbf3e4", c=D_CAP, d=D_MUS, cover_bg=D_NAVY, cover_fg="#fbf3e4",
        hfont="Rockwell,Georgia,serif;font-weight:800", hstyle="text-transform:uppercase",
        word=lambda: (f'<text x="300" y="100" font-family="Rockwell,Georgia,serif" font-weight="800" font-size="92" text-anchor="middle" fill="#fbf3e4" letter-spacing="2">BUEN</text>'
                      f'<text x="300" y="194" font-family="Rockwell,Georgia,serif" font-weight="800" font-size="92" text-anchor="middle" fill="{D_MUS}" letter-spacing="2">OLFATO</text>'),
        tagline="Huele una ganga a kilómetros.",
        alt=["Tobi ya lo olió.", "Olfato para lo original.", "Si huele a réplica, no entra."],
        story=("El negocio tiene un <b>radar</b> que vigila ofertas todo el día y un ojo que descarta lo que no es original. Eso es tener buen olfato. "
               "Tobi, el sabueso, es la cara de ese radar: avisa cuando huele un descuento de verdad y gruñe cuando algo huele a réplica."),
        char_desc=("<b>Tobi</b>, sabueso de orejas largas y gorra al revés. Tranquilo, muy concentrado, y cuando huele algo bueno no se puede quedar quieto. "
                   "Es el bot de Discord: cada alerta la «firma» él."),
        poses=[("olfatea", "Buscando ofertas"), ("alerta", "¡Encontró una!"), ("feliz", "Pedido confirmado")],
        voice_do=["Frases de olfato: «huele bien», «Tobi ya lo olió»", "Tobi firma las alertas del radar", "Gruñido 🐾 para «no compres»"],
        voice_dont=["Comparar con perros de policía o drogas", "Usar razas o logos de otras marcas", "Exagerar los descuentos"],
        discord=("Tobi", "¡Guau! Esto huele bien 🐾", "Air Jordan 1 Low · US$55 (antes US$115, −52 %)<br>Tienda oficial · ganancia estimada 35 %."),
        post=("Tobi lo olió primero", "Nike Dunk Low · talla 9 · original"),
        palette=[("Azul noche", D_NAVY, "Fondo, texto"), ("Crema", "#fbf3e4", "Fondo claro"), ("Rojo gorra", D_CAP, "Acento, alerta"), ("Mostaza", D_MUS, "Títulos, collar"), ("Café Tobi", D_FUR, "Personaje")],
        fonts=[("Títulos", "Rockwell Extra Bold", "Rockwell,Georgia,serif;font-weight:800", "BUEN OLFATO"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Tobi revisa las ofertas todo el día.")],
        fit=["Mejor para: el radar online y los tenis", "Se siente: simpático, confiable, alerta", "Diferencial: el bot tiene cara y personalidad"],
    ),
    dict(
        slug="12-destape", name="Destape", num="I", concept="El unboxing", char=cajo, char_name="Cajo",
        a=INK, b=C_PAPER, c=C_RED, d=C_BLUE, cover_bg=C_RED, cover_fg=C_PAPER,
        hfont="'Arial Black',Impact,sans-serif", hstyle="text-transform:uppercase",
        word=lambda: (f'<text x="300" y="150" font-family="\'Arial Black\',Impact,sans-serif" font-size="118" text-anchor="middle" fill="{INK}" transform="translate(7 7)">DESTAPE</text>'
                      f'<text x="300" y="150" font-family="\'Arial Black\',Impact,sans-serif" font-size="118" text-anchor="middle" fill="{C_PAPER}">DESTAPE</text>'),
        tagline="Lo bueno viene en caja.",
        alt=["¿Ya lo destapaste?", "Cajo llegó.", "Original desde que se abre."],
        story=("Todo lo que vendemos viaja en caja: de la tienda al casillero, del casillero a Colombia, y de ahí a la puerta del cliente. El mejor momento es cuando se <b>destapa</b>. "
               "Además, «destaparse» en Colombia es mostrarse sin pena. La marca vive del unboxing: cada entrega es un pequeño evento."),
        char_desc=("<b>Cajo</b>, una caja de cartón con tenis puestos. Viajero, curioso y muy emocional: se sorprende con cada cosa que trae adentro. "
                   "Perfecto para stickers, videos de unboxing y el seguimiento de pedidos."),
        poses=[("feliz", "Pedido en camino"), ("wow", "¡Destapado!"), ("guino", "Entregado")],
        voice_do=["Contar el viaje del pedido con Cajo: comprado → en camino → destapado", "Pedir a los clientes su video de destape", "Sticker de Cajo en cada caja"],
        voice_dont=["Tenis con rayas, swooshes o logos reales", "Mostrar etiquetas de envío con datos personales", "Abusar del rojo"],
        discord=("Cajo", "¡Hay algo para destapar! 📦", "Air Jordan 1 Low · US$55 (antes US$115, −52 %)<br>Ganancia estimada 35 % · cabe en el paquete de esta semana."),
        post=("¡Destapado!", "Jordan 1 Low · talla 9.5 · original"),
        palette=[("Rojo destape", C_RED, "Color principal"), ("Papel", C_PAPER, "Fondo"), ("Cartón", C_BOX, "Personaje, cajas"), ("Azul", C_BLUE, "Acento raro"), ("Tinta", INK, "Contornos")],
        fonts=[("Títulos", "Arial Black (mayúsculas)", "'Arial Black',sans-serif", "DESTAPE"), ("Seguimiento", "Menlo", "Menlo,monospace", "COMPRADO → EN CAMINO → DESTAPADO")],
        fit=["Mejor para: toda la tienda y redes (video)", "Se siente: divertido, emocionante, joven", "Diferencial: la entrega es parte de la marca"],
    ),
]


def logo(b, pose="feliz"):
    return svg(f'''<g transform="translate(160 0) scale(.7)"><circle cx="200" cy="200" r="196" fill="{b["d"]}"/>
      <clipPath id="cl{b["slug"]}"><circle cx="200" cy="200" r="190"/></clipPath><g clip-path="url(#cl{b["slug"]})">{b["char"](pose)}</g></g>
      <g transform="translate(0 290)">{b["word"]()}</g>''', "0 0 600 510", b["name"])


def icon(b, pose="feliz"):
    return svg(f'<rect width="400" height="400" rx="88" fill="{b["d"]}"/><g transform="translate(0 20)">{b["char"](pose)}</g>', "0 0 400 400", b["name"] + " icono")


CSS = '''
.charsheet{display:grid;grid-template-columns:repeat(3,1fr);gap:5mm}
.charsheet .c{border-radius:4mm;padding:3mm;text-align:center;font-size:11px}
.charsheet .c svg{width:100%;height:auto;display:block}
.post .big{font-size:25px;line-height:1.05}
.stk{width:58mm;height:58mm;border-radius:50%;display:flex;align-items:center;justify-content:center;margin:4mm auto;border:3px solid #1d1a24}
'''


def page(b):
    hf = f'font-family:{b["hfont"]};{b["hstyle"]}'
    pal = "".join(f'<div style="background:{h};color:{"#fff" if sum(int(h[i:i+2], 16) for i in (1, 3, 5)) < 380 else "#111"}">{n}<span>{h.upper()} · {u}</span></div>' for n, h, u in b["palette"])
    fonts = "".join(f'<div class="font"><div class="n">{r} · {n}</div><div class="s" style="font-family:{c}">{s}</div></div>' for r, n, c, s in b["fonts"])
    poses = "".join(f'<div class="c" style="background:{b["b"]};border:2px solid {b["a"]}">{svg(b["char"](p), label=b["char_name"])}<b>{t}</b></div>' for p, t in b["poses"])
    lst = lambda xs, cls="": f'<ul class="l {cls}">' + "".join(f"<li>{x}</li>" for x in xs) + "</ul>"
    ic = icon(b)
    nm, hi, msg = b["discord"]
    handle = b["slug"].split("-", 1)[1].replace("-", "")
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>{b["name"]}: propuesta de marca</title>
<style>{b1.BASE_CSS}{CSS}:root{{--a:{b["a"]};--b:{b["b"]};--c:{b["c"]};--d:{b["d"]}}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}} .h{{{hf}}}</style><body class="body">

<section class="p cover" style="background:{b["cover_bg"]};color:{b["cover_fg"]}">
  <div class="top"><span>Propuesta {b["num"]} · con personaje</span><span>Concepto: {b["concept"]}</span></div>
  <div class="logo">{logo(b)}</div>
  <div class="tg h">{b["tagline"]}</div>
  <div class="sub">Personaje: {b["char_name"]}</div>
</section>

<section class="p">
  <h2 class="sec">La idea</h2>
  <p class="story">{b["story"]}</p>
  <div class="meta" style="margin-top:4mm">{"".join(f"<div>{x}</div>" for x in b["fit"])}</div>
  <h2 class="sec">El personaje: {b["char_name"]}</h2>
  <p style="font-size:13px;margin-bottom:4mm">{b["char_desc"]}</p>
  <div class="charsheet">{poses}</div>
  <h2 class="sec">Frases</h2>
  <div class="taglines"><span class="h" style="background:var(--a);color:var(--b);border-color:var(--a)">{b["tagline"]}</span>{"".join(f"<span>{t}</span>" for t in b["alt"])}</div>
  <h2 class="sec">Paleta</h2><div class="sw">{pal}</div>
  <h2 class="sec">Tipografía</h2>{fonts}
</section>

<section class="p">
  <h2 class="sec">Cómo habla</h2>
  <div class="two"><div><b>Sí</b>{lst(b["voice_do"])}</div><div><b>No</b>{lst(b["voice_dont"], "x")}</div></div>
  <h2 class="sec">En uso (maqueta)</h2>
  <div class="apps">
    <div><div class="note" style="margin:0 0 2mm">Publicación de Instagram</div>
      <div class="post" style="background:{b["d"]};color:{INK}">
        <div class="row"><span class="pill" style="background:{INK};color:#fff">NUEVO</span><span style="font-size:10px">@{handle}</span></div>
        <div style="display:flex;align-items:flex-end;gap:2mm"><div style="flex:1"><div class="big h">{b["post"][0]}</div><div style="font-size:11px;margin-top:2mm">{b["post"][1]}</div></div>
        <div style="width:28mm;flex:none">{svg(b["char"](b["poses"][1][0]))}</div></div>
      </div></div>
    <div><div class="note" style="margin:0 0 2mm">Sticker para la caja</div>
      <div class="stk" style="background:{b["cover_bg"]}"><div style="width:44mm">{logo(b, b["poses"][2][0])}</div></div></div>
  </div>
  <h2 class="sec" style="margin-top:6mm">El bot de Discord habla como el personaje</h2>
  <div class="chat"><div class="r"><div class="av">{ic}</div>
    <div><span class="nm">{nm}</span><span class="bot">APP</span>
    <div style="margin-top:1mm">{hi}</div>
    <div class="em"><b>🟢 COMPRAR</b><br>{msg}</div></div></div></div>
  <h2 class="sec" style="margin-top:6mm">Icono y avatares</h2>
  <div class="av3"><div style="width:30mm">{ic}</div><div class="c" style="width:16mm;height:16mm">{ic}</div><div class="c" style="width:9mm;height:9mm">{ic}</div>
    <div style="font-size:11px;color:#777;margin-left:3mm">El personaje funciona como icono de la app y avatar de Instagram, WhatsApp y Discord.</div></div>
  <p class="note">Boceto en vectores para elegir dirección: el personaje final lo debería dibujar un ilustrador (o pulirlo con IA de imagen) manteniendo esta personalidad. Nombres sin verificar en SIC, Instagram ni dominio.</p>
</section></body></html>'''


for b in BRANDS:
    with open(os.path.join(OUT, f"propuesta-{b['slug']}.html"), "w") as f:
        f.write(page(b))
    with open(os.path.join(OUT, "logos", f"{b['slug']}-logo.svg"), "w") as f:
        f.write(logo(b))
    with open(os.path.join(OUT, "logos", f"{b['slug']}-icono.svg"), "w") as f:
        f.write(icon(b))
    for p, _ in b["poses"]:
        with open(os.path.join(OUT, "logos", f"{b['slug']}-personaje-{p}.svg"), "w") as f:
            f.write(svg(b["char"](p), label=b["char_name"]))
print("ok ronda 4", [b["slug"] for b in BRANDS])
