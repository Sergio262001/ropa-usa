"""Genera las 3 propuestas de marca (HTML) y los logos (SVG). Luego se imprimen a PDF con Chrome.

Uso: python3 build.py   →   ../propuesta-*.html y ../logos/*.svg
"""
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, ".."))
os.makedirs(os.path.join(OUT, "logos"), exist_ok=True)


def starburst(cx, cy, r1, r2, n, sx=1.0):
    pts = []
    for i in range(n * 2):
        r = r1 if i % 2 == 0 else r2
        a = math.pi * i / n - math.pi / 2
        pts.append(f"{cx + r * math.cos(a) * sx:.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


# =====================================================================
# 1. PARCHE USA: parche bordado varsity
# =====================================================================
NAVY, CREAM, RED, MUSTARD = "#14284b", "#f4ead2", "#c8102e", "#e8a317"

PARCHE_PATCH = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" role="img" aria-label="Parche USA">
  <defs>
    <path id="top" d="M 76 300 A 224 224 0 0 1 524 300"/>
    <path id="bot" d="M 38 300 A 262 262 0 0 0 562 300"/>
  </defs>
  <circle cx="300" cy="300" r="292" fill="{NAVY}"/>
  <circle cx="300" cy="300" r="276" fill="none" stroke="{CREAM}" stroke-width="6" stroke-dasharray="16 11"/>
  <circle cx="300" cy="300" r="212" fill="none" stroke="{CREAM}" stroke-width="3"/>
  <text font-family="Rockwell, Georgia, serif" font-weight="700" font-size="46" letter-spacing="9" fill="{CREAM}" text-anchor="middle">
    <textPath href="#top" startOffset="50%">PARCHE ORIGINAL</textPath></text>
  <text font-family="Rockwell, Georgia, serif" font-weight="700" font-size="40" letter-spacing="8" fill="{MUSTARD}" text-anchor="middle">
    <textPath href="#bot" startOffset="50%">★ DEL NORTE AL PARCHE ★</textPath></text>
  <circle cx="300" cy="300" r="196" fill="{CREAM}"/>
  <text x="300" y="400" font-family="Rockwell, Georgia, serif" font-weight="800" font-size="330" text-anchor="middle"
        fill="{RED}" stroke="{NAVY}" stroke-width="10" paint-order="stroke">P</text>
  <g transform="rotate(-9 300 410)">
    <rect x="170" y="372" width="260" height="62" fill="{NAVY}"/>
    <rect x="178" y="380" width="244" height="46" fill="none" stroke="{CREAM}" stroke-width="2" stroke-dasharray="6 5"/>
    <text x="300" y="418" font-family="Rockwell, Georgia, serif" font-weight="800" font-size="44" letter-spacing="14" text-anchor="middle" fill="{CREAM}">USA</text>
  </g>
</svg>'''

PARCHE_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Parche USA icono">
  <rect width="512" height="512" rx="112" fill="{NAVY}"/>
  <circle cx="256" cy="256" r="196" fill="none" stroke="{CREAM}" stroke-width="9" stroke-dasharray="26 17"/>
  <text x="256" y="350" font-family="Rockwell, Georgia, serif" font-weight="800" font-size="300" text-anchor="middle"
        fill="{CREAM}" stroke="{RED}" stroke-width="14" paint-order="stroke">P</text>
</svg>'''

PARCHE_CSS = f'''
:root{{--a:{NAVY};--b:{CREAM};--c:{RED};--d:{MUSTARD};}}
.cover{{background:{NAVY};color:{CREAM}}}
.h{{font-family:Rockwell,Georgia,serif;font-weight:800}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}}
.chip{{background:{CREAM};color:{NAVY}}}
.acc{{color:{RED}}}
.tag{{background:{CREAM};color:{NAVY};border:3px dashed {NAVY}}}
.tag .price{{font-family:Rockwell,Georgia,serif;font-weight:800;font-size:34px;color:{RED}}}
.post{{background:{NAVY};color:{CREAM}}}
.post .big{{font-family:Rockwell,Georgia,serif;font-weight:800;font-size:54px;line-height:1}}
.post .pill{{background:{MUSTARD};color:{NAVY};font-weight:800}}
'''

# =====================================================================
# 2. DURO KICKS: sticker de calle 90s
# =====================================================================
BLK, YEL, ORG, BLU = "#111111", "#ffe600", "#ff3d2e", "#2b50ff"
BURST = starburst(350, 210, 204, 172, 18, 1.62)

DURO_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 420" role="img" aria-label="Duro Kicks">
  <defs>
    <pattern id="dots" width="16" height="16" patternUnits="userSpaceOnUse"><circle cx="8" cy="8" r="4" fill="{ORG}"/></pattern>
    <clipPath id="clip"><polygon points="{BURST}"/></clipPath>
  </defs>
  <polygon points="{BURST}" transform="translate(14 14)" fill="{BLK}"/>
  <polygon points="{BURST}" fill="{YEL}" stroke="{BLK}" stroke-width="12" stroke-linejoin="round"/>
  <g clip-path="url(#clip)"><rect x="420" y="300" width="300" height="160" fill="url(#dots)"/></g>
  <text x="350" y="92" font-family="Impact, 'Arial Black', sans-serif" font-size="26" letter-spacing="7" text-anchor="middle" fill="{BLK}">★ ORIGINALES USA ★</text>
  <g transform="skewX(-8) translate(32 0)">
    <text x="352" y="268" font-family="Impact, 'Arial Black', sans-serif" font-size="176" text-anchor="middle" fill="{ORG}" transform="translate(8 8)">DURO</text>
    <text x="352" y="268" font-family="Impact, 'Arial Black', sans-serif" font-size="176" text-anchor="middle" fill="{BLK}" stroke="{BLK}" stroke-width="2">DURO</text>
  </g>
  <g transform="rotate(-4 400 316)">
    <rect x="318" y="286" width="224" height="62" rx="8" fill="{BLK}"/>
    <text x="430" y="335" font-family="Impact, 'Arial Black', sans-serif" font-size="52" letter-spacing="10" text-anchor="middle" fill="{YEL}">KICKS</text>
  </g>
</svg>'''

DURO_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Duro Kicks icono">
  <rect width="512" height="512" rx="112" fill="{BLK}"/>
  <polygon points="{starburst(256, 256, 226, 186, 14)}" fill="{YEL}"/>
  <text x="270" y="352" font-family="Impact, 'Arial Black', sans-serif" font-size="280" text-anchor="middle" fill="{ORG}">D</text>
  <text x="256" y="340" font-family="Impact, 'Arial Black', sans-serif" font-size="280" text-anchor="middle" fill="{BLK}">D</text>
</svg>'''

DURO_CSS = f'''
:root{{--a:{BLK};--b:{YEL};--c:{ORG};--d:{BLU};}}
.cover{{background:{BLK};color:{YEL}}}
.h{{font-family:Impact,"Arial Black",sans-serif;font-weight:400;letter-spacing:.02em;text-transform:uppercase}}
.body{{font-family:"Helvetica Neue",Arial,sans-serif}}
.chip{{background:{YEL};color:{BLK}}}
.acc{{color:{ORG}}}
.tag{{background:{YEL};color:{BLK};border:4px solid {BLK};box-shadow:8px 8px 0 {BLK}}}
.tag .price{{font-family:Impact,sans-serif;font-size:42px;color:{ORG}}}
.post{{background:{YEL};color:{BLK};background-image:radial-gradient({ORG} 12%,transparent 14%);background-size:16px 16px}}
.post .sub{{background:{YEL};display:inline-block;padding:1mm 2mm;font-weight:700}}
.post .big{{font-family:Impact,sans-serif;font-size:64px;line-height:.95;text-transform:uppercase;text-shadow:5px 5px 0 {ORG}}}
.post .pill{{background:{BLK};color:{YEL};font-family:Impact,sans-serif;letter-spacing:.06em}}
'''

# =====================================================================
# 3. PA'L NORTE: brújula, catálogo retro de Miami
# =====================================================================
PUR, TEAL, CORAL, SUN, CRM = "#2d1b69", "#00b3a4", "#ff6b6b", "#ffd23f", "#fff6e5"
STAR = "M350 20 L380 120 L480 150 L380 180 L350 280 L320 180 L220 150 L320 120 Z"

NORTE_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 -26 700 486" role="img" aria-label="Pa'l Norte">
  <defs>
    <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{SUN}"/><stop offset=".55" stop-color="{CORAL}"/><stop offset="1" stop-color="{PUR}"/></linearGradient>
  </defs>
  <g opacity=".95">
    <polygon points="70,60 110,60 90,98" fill="{TEAL}"/>
    <circle cx="610" cy="70" r="16" fill="{CORAL}"/>
    <path d="M560 250 q14 -22 28 0 t28 0 t28 0" fill="none" stroke="{TEAL}" stroke-width="8" stroke-linecap="round"/>
    <path d="M60 250 q14 -22 28 0 t28 0" fill="none" stroke="{SUN}" stroke-width="8" stroke-linecap="round"/>
    <rect x="600" y="140" width="34" height="34" fill="none" stroke="{PUR}" stroke-width="7" transform="rotate(18 617 157)"/>
    <circle cx="90" cy="170" r="12" fill="none" stroke="{CORAL}" stroke-width="7"/>
  </g>
  <circle cx="350" cy="150" r="128" fill="{CRM}" stroke="{PUR}" stroke-width="10"/>
  <circle cx="350" cy="150" r="104" fill="none" stroke="{TEAL}" stroke-width="5" stroke-dasharray="3 10" stroke-linecap="round"/>
  <path d="{STAR}" fill="url(#sun)" stroke="{PUR}" stroke-width="7" stroke-linejoin="round"/>
  <circle cx="350" cy="150" r="14" fill="{CRM}" stroke="{PUR}" stroke-width="6"/>
  <text x="350" y="10" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="30" text-anchor="middle" fill="{PUR}">N</text>
  <text x="350" y="388" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="124" text-anchor="middle" fill="{CORAL}" transform="translate(6 6)" letter-spacing="-3">pa'l norte</text>
  <text x="350" y="388" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="124" text-anchor="middle" fill="{PUR}" letter-spacing="-3">pa'l norte</text>
  <path d="M168 418 q18 -18 36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0 t36 0" fill="none" stroke="{TEAL}" stroke-width="7" stroke-linecap="round"/>
  <text x="350" y="452" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="22" letter-spacing="9" text-anchor="middle" fill="{PUR}">ORIGINALES DE EE. UU.</text>
</svg>'''

NORTE_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Pa'l Norte icono">
  <defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{CORAL}"/><stop offset="1" stop-color="{PUR}"/></linearGradient></defs>
  <rect width="512" height="512" rx="112" fill="url(#g)"/>
  <circle cx="256" cy="256" r="178" fill="none" stroke="{TEAL}" stroke-width="9" stroke-dasharray="3 22" stroke-linecap="round"/>
  <path d="M256 70 L287 215 L432 256 L287 297 L256 442 L225 297 L80 256 L225 215 Z" fill="{CRM}"/>
  <circle cx="256" cy="256" r="22" fill="{SUN}"/>
</svg>'''

NORTE_CSS = f'''
:root{{--a:{PUR};--b:{CRM};--c:{CORAL};--d:{TEAL};}}
.cover{{background:linear-gradient(180deg,{CRM} 0%,#ffe2c9 55%,#ffc2b4 100%);color:{PUR}}}
.h{{font-family:Futura,"Avenir Next",sans-serif;font-weight:700;letter-spacing:-.01em}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}}
.chip{{background:{PUR};color:{CRM}}}
.acc{{color:{CORAL}}}
.tag{{background:{CRM};color:{PUR};border:3px solid {PUR};border-radius:14px;box-shadow:6px 6px 0 {TEAL}}}
.tag .price{{font-family:Futura,sans-serif;font-weight:700;font-size:34px;color:{CORAL}}}
.post{{background:linear-gradient(180deg,{SUN},{CORAL} 55%,{PUR});color:{CRM}}}
.post .big{{font-family:Futura,sans-serif;font-weight:700;font-size:48px;line-height:1.02}}
.post .pill{{background:{CRM};color:{PUR};font-weight:700}}
'''

BRANDS = [
    dict(
        slug="1-parche-usa", name="Parche USA", short="PARCHE", num="01", logo=PARCHE_PATCH, icon=PARCHE_ICON, css=PARCHE_CSS,
        concept="Comunidad", tagline="Lo original, del norte al parche.",
        alt_taglines=["Entra al parche.", "Original. Del parche.", "Tu parche, con lo de allá."],
        story=("En Colombia, el <b>parche</b> es tu gente: los panas, el plan, el grupo con el que andas. "
               "Y un <b>parche</b> bordado es la insignia que llevaban las chaquetas universitarias de los 90. "
               "La marca une las dos ideas: comprar aquí es entrar al parche, y lo que llevas es auténtico, del norte."),
        refs=["Chaquetas <i>letterman</i> y parches bordados de los 90", "Tipografía slab (tipo Rockwell), puntadas y cintas",
              "Equipos escolares y universitarios de EE. UU. (en general, sin copiar ninguno)"],
        fit=["Mejor para: chaquetas, buzos, polos", "Se siente: confiable, familiar, con historia", "Cuidado: puede verse clásico para tenis"],
        palette=[("Azul marino", NAVY, "Fondo y texto"), ("Crema", CREAM, "Papel, parche"), ("Rojo parche", RED, "Acento, precio"), ("Mostaza", MUSTARD, "Detalle, estrellas")],
        fonts=[("Títulos", "Rockwell Extra Bold", "Rockwell,Georgia,serif;font-weight:800", "PARCHE USA"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Originales del norte, a precio de parche.")],
        do=["Hablar como un pana: «parce», «de una», «a la orden»", "Mostrar la gente y la prenda juntas", "Usar el parche como sello de «verificado original»"],
        dont=["Copiar escudos o letras de universidades reales", "Sonar a outlet barato", "Mezclar con colores neón"],
        post_title="NUEVO EN EL PARCHE", post_sub="Chaqueta Tommy Hilfiger · talla M",
        cover_sub="Comunidad · varsity · 90s", icon_bg=NAVY, avatar_bg=NAVY,
    ),
    dict(
        slug="2-duro-kicks", name="Duro Kicks", short="DURO", num="02", logo=DURO_LOGO, icon=DURO_ICON, css=DURO_CSS,
        concept="Actitud", tagline="Pares duros. Originales. Sin cuento.",
        alt_taglines=["Qué tenis tan duro.", "Duros de verdad.", "Original o nada."],
        story=("<b>«Duro»</b> es «qué cool, qué bueno» en Colombia: «ese tenis está duro». <b>Kicks</b> es como la cultura sneaker llama a los tenis. "
               "La marca habla como se habla en la calle: directa, con humor y sin pena. Es para quien sabe distinguir un buen par y quiere que sea original."),
        refs=["Hip-hop, skate y grafiti de los 90", "Stickers pegados en todo, sombras duras y medios tonos (<i>halftone</i>)",
              "Colores de lata de aerosol: amarillo neón, rojo, negro"],
        fit=["Mejor para: tenis y drops limitados", "Se siente: joven, con energía, muy compartible", "Cuidado: puede alejar a quien busca ropa sobria"],
        palette=[("Negro calle", BLK, "Fondo, contornos"), ("Amarillo neón", YEL, "Color principal"), ("Rojo aerosol", ORG, "Sombras, precio"), ("Azul eléctrico", BLU, "Acento raro")],
        fonts=[("Títulos", "Impact (mayúsculas)", "Impact,sans-serif", "DURO KICKS"), ("Texto", "Helvetica Neue", '"Helvetica Neue",Arial,sans-serif', "Originales de EE. UU. Sin cuento.")],
        do=["Frases cortas y en mayúsculas para los títulos", "Fotos del par de frente, fondo liso", "Sticker de «100 % ORIGINAL» en cada publicación"],
        dont=["Usar swooshes ni rayas de otras marcas", "Textos largos", "Degradados suaves: aquí todo es plano y fuerte"],
        post_title="PAR DURO", post_sub="Jordan 1 Low · US 9.5 · original",
        cover_sub="Actitud · calle · 90s", icon_bg=BLK, avatar_bg=BLK,
    ),
    dict(
        slug="3-pal-norte", name="Pa'l Norte", short="norte", num="03", logo=NORTE_LOGO, icon=NORTE_ICON, css=NORTE_CSS,
        concept="Viaje", tagline="Del norte, original.",
        alt_taglines=["Lo traje del norte.", "Viajó pa' ti.", "Maleta del norte, llena de originales."],
        story=("<b>«Pa'l norte»</b> es como se dice ir a EE. UU. La marca cuenta la historia real del negocio: alguien viaja al norte y trae lo original. "
               "Como el tío que volvía de Miami con la maleta llena. Es optimista, cálida y un poco nostálgica, con la ilusión del viaje."),
        refs=["Catálogos y centros comerciales de Miami, años 90", "Formas Memphis: triángulos, ondas, confeti", "Atardecer en degradado (amarillo → coral → morado) y estrella de brújula"],
        fit=["Mejor para: toda la tienda (tenis y ropa)", "Se siente: cálido, aspiracional, nostálgico", "Cuidado: no pasarse de colorido para no verse infantil"],
        palette=[("Morado noche", PUR, "Texto, contornos"), ("Crema", CRM, "Fondo"), ("Coral", CORAL, "Acento, precio"), ("Verde agua", TEAL, "Detalles"), ("Sol", SUN, "Degradado")],
        fonts=[("Títulos", "Futura Bold (minúsculas)", "Futura,sans-serif;font-weight:700", "pa'l norte"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Lo original viajó pa' que tú lo estrenes.")],
        do=["Contar el viaje: «recién llegado del norte»", "Minúsculas y tono cálido", "Una sola forma Memphis por pieza, no todas"],
        dont=["Banderas ni símbolos nacionales de EE. UU.", "Llenar de confeti", "Promesas de «el mejor precio» sin respaldo"],
        post_title="recién llegado del norte", post_sub="Nike Air Force 1 · US 9 · original",
        cover_sub="Viaje · Miami retro · 90s", icon_bg=PUR, avatar_bg=PUR,
    ),
]

BASE_CSS = '''
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{width:210mm;color:#1a1a1a;background:#fff;font-size:13px;line-height:1.45}
.p{width:210mm;height:297mm;padding:16mm 15mm;page-break-after:always;overflow:hidden;position:relative}
.p:last-child{page-break-after:auto}
.cover{display:flex;flex-direction:column;justify-content:space-between}
.cover .top{display:flex;justify-content:space-between;font-size:12px;letter-spacing:.14em;text-transform:uppercase;opacity:.8}
.cover .logo{flex:1;display:flex;align-items:center;justify-content:center;padding:6mm 0}
.cover .logo svg{max-width:150mm;max-height:150mm;width:100%;height:auto}
.cover .tg{font-size:30px;line-height:1.1;text-align:center;margin-bottom:6mm}
.cover .sub{text-align:center;letter-spacing:.2em;text-transform:uppercase;font-size:12px;opacity:.85}
h2.sec{font-family:"Helvetica Neue",Arial,sans-serif;font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:#777;margin:7mm 0 3mm;border-bottom:1px solid #ddd;padding-bottom:2mm}
h2.sec:first-child{margin-top:0}
.story{font-size:15px;line-height:1.5}
.two{display:grid;grid-template-columns:1fr 1fr;gap:8mm}
.three{display:grid;grid-template-columns:repeat(3,1fr);gap:6mm}
ul.l{list-style:none} ul.l li{padding:1.4mm 0 1.4mm 5mm;position:relative} ul.l li::before{content:"";position:absolute;left:0;top:3.4mm;width:2mm;height:2mm;border-radius:50%;background:var(--c)}
ul.x li::before{background:#999;border-radius:0;transform:rotate(45deg)}
.sw{display:flex;gap:3mm}
.sw div{flex:1;border-radius:3mm;padding:14mm 3mm 3mm;font-size:11px;font-weight:700;border:1px solid rgba(0,0,0,.12)}
.sw span{display:block;font-weight:400;font-size:10px;opacity:.8}
.font{border:1px solid #e3e3e3;border-radius:3mm;padding:4mm 5mm;margin-bottom:3mm}
.font .n{font-size:10px;color:#888;letter-spacing:.1em;text-transform:uppercase}
.font .s{font-size:26px;line-height:1.1;margin-top:1.5mm}
.icons{display:flex;align-items:flex-end;gap:5mm}
.icons svg{display:block}
.taglines{display:flex;flex-wrap:wrap;gap:2.5mm}
.taglines span{border:1.5px solid var(--a);border-radius:20px;padding:1.5mm 4mm;font-size:12px}
.meta{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;font-size:12px}
.meta div{background:#f6f6f6;border-radius:3mm;padding:3mm 4mm}
.apps{display:grid;grid-template-columns:1fr 1fr;gap:9mm;align-items:start}
.tag{width:58mm;padding:5mm 5mm 6mm;position:relative;margin:4mm auto}
.tag::before{content:"";position:absolute;top:2.5mm;left:50%;margin-left:-2mm;width:4mm;height:4mm;border-radius:50%;background:#fff;border:1.5px solid currentColor}
.tag .ic{width:20mm;margin:6mm auto 2mm;display:block}
.tag .it{text-align:center;font-size:11px}
.tag .price{text-align:center;margin-top:2mm}
.tag .orig{text-align:center;font-size:9px;letter-spacing:.14em;margin-top:1mm}
.post{width:78mm;height:78mm;padding:6mm;display:flex;flex-direction:column;justify-content:space-between;border-radius:2mm}
.post .row{display:flex;justify-content:space-between;align-items:center}
.post .pill{display:inline-block;padding:1mm 3mm;border-radius:20px;font-size:10px}
.post img,.post svg.lg{width:11mm;height:11mm}
.chat{background:#2b2d31;color:#dbdee1;border-radius:3mm;padding:4mm;font-family:"Helvetica Neue",Arial,sans-serif;font-size:11px;width:100%}
.chat .r{display:flex;gap:3mm;align-items:flex-start}
.chat .av{width:11mm;height:11mm;border-radius:50%;overflow:hidden;flex:none}
.chat .nm{color:#fff;font-weight:700}.chat .bot{background:#5865f2;color:#fff;font-size:8px;padding:0 1.2mm;border-radius:1mm;margin-left:1.5mm;vertical-align:1px}
.chat .em{background:#1e1f22;border-left:1.2mm solid var(--c);border-radius:1mm;padding:2.5mm;margin-top:1.5mm}
.chat .em b{color:#fff}
.av3{display:flex;gap:4mm;align-items:center;margin-top:4mm}
.av3 .c{border-radius:50%;overflow:hidden}
.note{font-size:10px;color:#999;margin-top:6mm}
'''


def page(b):
    pal = "".join(
        f'<div style="background:{h};color:{"#fff" if sum(int(h[i:i+2], 16) for i in (1, 3, 5)) < 380 else "#111"}">{n}<span>{h.upper()} · {u}</span></div>'
        for n, h, u in b["palette"])
    fonts = "".join(
        f'<div class="font"><div class="n">{r} · {n}</div><div class="s" style="font-family:{css}">{sample}</div></div>'
        for r, n, css, sample in b["fonts"])
    icons = "".join(f'<div style="width:{s}px;height:{s}px">{b["icon"]}</div>' for s in (120, 64, 36))
    def lst(items, cls=""):
        return '<ul class="l %s">' % cls + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>{b["name"]}: propuesta de marca</title>
<style>{BASE_CSS}{b["css"]}</style><body class="body">

<section class="p cover">
  <div class="top"><span>Propuesta {b["num"]}</span><span>Concepto: {b["concept"]}</span></div>
  <div class="logo">{b["logo"]}</div>
  <div class="tg h">{b["tagline"]}</div>
  <div class="sub">{b["cover_sub"]}</div>
</section>

<section class="p">
  <h2 class="sec">La idea</h2>
  <p class="story">{b["story"]}</p>
  <div class="meta" style="margin-top:5mm">{"".join(f"<div>{x}</div>" for x in b["fit"])}</div>

  <h2 class="sec">Referencias</h2>
  {lst(b["refs"])}

  <h2 class="sec">Frases (tagline)</h2>
  <div class="taglines"><span class="h" style="background:var(--a);color:var(--b);border-color:var(--a)">{b["tagline"]}</span>{"".join(f"<span>{t}</span>" for t in b["alt_taglines"])}</div>

  <h2 class="sec">Paleta</h2>
  <div class="sw">{pal}</div>

  <h2 class="sec">Tipografía</h2>
  {fonts}

  <h2 class="sec">Icono (app, Discord, Instagram)</h2>
  <div class="icons">{icons}</div>

</section>

<section class="p">
  <h2 class="sec">Cómo hablar</h2>
  <div class="two"><div><b>Sí</b>{lst(b["do"])}</div><div><b>No</b>{lst(b["dont"], "x")}</div></div>

  <h2 class="sec">En uso (maqueta)</h2>
  <div class="apps">
    <div>
      <div class="note" style="margin:0 0 2mm">Etiqueta colgante</div>
      <div class="tag"><div class="ic">{b["icon"]}</div>
        <div class="it">{b.get("tag_item","Nike Air Force 1 · US 9")}</div>
        <div class="price">$289.900</div>
        <div class="orig">{b.get("orig","100 % ORIGINAL · EE. UU.")}</div></div>
    </div>
    <div>
      <div class="note" style="margin:0 0 2mm">Publicación de Instagram</div>
      <div class="post"><div class="row"><div style="width:11mm;height:11mm">{b["icon"]}</div><span class="pill">NUEVO</span></div>
        <div><div class="big">{b["post_title"]}</div><div class="sub" style="font-size:11px;margin-top:2mm">{b["post_sub"]}</div></div>
        <div class="row"><span class="pill">Quedan 3 pares</span><span style="font-size:10px">@{b["slug"].split("-",1)[1].replace("-","")}</span></div></div>
    </div>
  </div>

  <h2 class="sec" style="margin-top:9mm">Alertas en Discord (el radar de ofertas)</h2>
  <div class="chat"><div class="r"><div class="av" style="background:{b["avatar_bg"]}">{b["icon"]}</div>
    <div><span class="nm">{b["name"]} · Radar</span><span class="bot">APP</span>
    <div class="em"><b>🟢 COMPRAR · Air Jordan 1 Low</b><br>US$55 (antes US$115, −52 %) · envío gratis<br>Ganancia estimada $143.182 COP (35 %)</div></div></div></div>

  <h2 class="sec" style="margin-top:9mm">Avatares</h2>
  <div class="av3">
    <div class="c" style="width:22mm;height:22mm">{b["icon"]}</div>
    <div class="c" style="width:14mm;height:14mm">{b["icon"]}</div>
    <div class="c" style="width:9mm;height:9mm">{b["icon"]}</div>
    <div style="font-size:11px;color:#777;margin-left:3mm">Se recorta en círculo para Instagram, WhatsApp y Discord.</div>
  </div>

  <p class="note">Propuesta inicial en vectores, hecha para elegir dirección: no es arte final. Antes de usar el nombre en público, revisar el registro de marcas (SIC), el usuario de Instagram y el dominio. No copia símbolos de marcas existentes.</p>
</section>
</body></html>'''


for b in BRANDS:
    with open(os.path.join(OUT, f"propuesta-{b['slug']}.html"), "w") as f:
        f.write(page(b))
    with open(os.path.join(OUT, "logos", f"{b['slug']}-logo.svg"), "w") as f:
        f.write(b["logo"])
    with open(os.path.join(OUT, "logos", f"{b['slug']}-icono.svg"), "w") as f:
        f.write(b["icon"])
print("ok", [b["slug"] for b in BRANDS])
