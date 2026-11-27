"""Ronda 2: tres propuestas SIN referencias a EE. UU. ni a América. Reutiliza la plantilla de build.py.

Uso: python3 build2.py  →  ../propuesta-{4,5,6}-*.html y ../logos/
"""
import os
import build as b1  # genera ronda 1 (inofensivo) y trae page(), OUT, starburst

OUT = b1.OUT

# =====================================================================
# A. PA' ESTRENAR: el ritual de estrenar ropa
# =====================================================================
CH, CR, GR, GD, INK = "#d6203a", "#fff3df", "#0f5b45", "#f2b134", "#2a0f14"
SPARK = lambda x, y, s: f'<path d="M{x} {y-s} Q{x} {y} {x+s} {y} Q{x} {y} {x} {y+s} Q{x} {y} {x-s} {y} Q{x} {y} {x} {y-s}Z" fill="{GD}"/>'

ESTRENAR_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 400" role="img" aria-label="Pa' Estrenar">
  <path d="M110 188 C70 150 40 90 96 64 C150 40 190 120 130 178" fill="none" stroke="{GD}" stroke-width="7" stroke-linecap="round"/>
  <path d="M78 205 L150 92 H650 Q674 92 674 116 V294 Q674 318 650 318 H150 Z" fill="{CH}" transform="translate(9 9)" opacity=".28"/>
  <path d="M78 205 L150 92 H650 Q674 92 674 116 V294 Q674 318 650 318 H150 Z" fill="{CR}" stroke="{CH}" stroke-width="10" stroke-linejoin="round"/>
  <circle cx="148" cy="205" r="17" fill="{GR}" stroke="{CH}" stroke-width="7"/>
  <path d="M190 128 H636" stroke="{GR}" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>
  <text x="414" y="168" font-family="Georgia, serif" font-weight="700" font-size="25" letter-spacing="9" text-anchor="middle" fill="{GR}">ALGO NUEVO</text>
  <text x="414" y="250" font-family="Georgia, serif" font-weight="700" font-style="italic" font-size="82" text-anchor="middle" fill="{CH}" letter-spacing="-1">pa' estrenar</text>
  <path d="M190 292 H636" stroke="{GR}" stroke-width="3" stroke-dasharray="3 9" stroke-linecap="round"/>
  {SPARK(640, 76, 22)}{SPARK(682, 128, 12)}{SPARK(60, 300, 16)}
</svg>'''

ESTRENAR_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Pa' Estrenar icono">
  <rect width="512" height="512" rx="112" fill="{CH}"/>
  <g transform="rotate(-12 256 270)">
    <path d="M120 270 L200 120 H400 Q424 120 424 144 V396 Q424 420 400 420 H200 Z" fill="{CR}"/>
    <circle cx="206" cy="170" r="17" fill="{CH}"/>
    <text x="316" y="378" font-family="Georgia, serif" font-weight="700" font-style="italic" font-size="250" text-anchor="middle" fill="{GR}">e</text>
  </g>
  {SPARK(404, 112, 34)}{SPARK(448, 176, 16)}
</svg>'''

ESTRENAR_CSS = f'''
:root{{--a:{CH};--b:{CR};--c:{GR};--d:{GD};}}
.cover{{background:{GR};color:{CR}}}
.h{{font-family:Georgia,serif;font-weight:700;font-style:italic}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}}
.tag{{background:{CR};color:{INK};border:3px solid {CH};border-radius:4mm 4mm 4mm 12mm}}
.tag .price{{font-family:Georgia,serif;font-weight:700;font-style:italic;font-size:34px;color:{CH}}}
.post{{background:{CH};color:{CR}}}
.post .big{{font-family:Georgia,serif;font-weight:700;font-style:italic;font-size:46px;line-height:1.02}}
.post .pill{{background:{GD};color:{INK};font-weight:700}}
'''

# =====================================================================
# B. CROMO: el par como figurita de álbum
# =====================================================================
EB, MG, YL, WH, DK = "#2338ff", "#ff2d87", "#ffd400", "#ffffff", "#0b0b2b"

CROMO_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 560 700" role="img" aria-label="Cromo">
  <defs>
    <linearGradient id="foil" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="{MG}"/><stop offset=".35" stop-color="{YL}"/><stop offset=".65" stop-color="#2ee6c5"/><stop offset="1" stop-color="{EB}"/>
    </linearGradient>
  </defs>
  <rect x="44" y="44" width="480" height="630" rx="34" fill="{DK}" transform="translate(0 0)" opacity=".25"/>
  <rect x="28" y="28" width="480" height="630" rx="34" fill="url(#foil)"/>
  <rect x="52" y="52" width="432" height="582" rx="20" fill="{WH}"/>
  <rect x="76" y="76" width="384" height="360" rx="12" fill="{EB}"/>
  <g stroke="{WH}" stroke-opacity=".16" stroke-width="3">
    <path d="M76 140 L460 76M76 220 L460 140M76 300 L460 204M76 380 L460 268M76 436 L460 332"/>
  </g>
  <g transform="skewX(-8) translate(44 0)">
    <text x="258" y="300" font-family="'Arial Black', Impact, sans-serif" font-size="98" text-anchor="middle" fill="{DK}" transform="translate(6 6)">CROMO</text>
    <text x="258" y="300" font-family="'Arial Black', Impact, sans-serif" font-size="98" text-anchor="middle" fill="{YL}">CROMO</text>
  </g>
  <rect x="76" y="352" width="384" height="46" fill="{MG}"/>
  <text x="268" y="386" font-family="'Arial Black', Impact, sans-serif" font-size="22" letter-spacing="4" text-anchor="middle" fill="{WH}">PARES ORIGINALES</text>
  <circle cx="404" cy="124" r="40" fill="{YL}" stroke="{DK}" stroke-width="6"/>
  <path d="M404 96 L412 116 L433 117 L417 130 L422 151 L404 139 L386 151 L391 130 L375 117 L396 116Z" fill="{MG}"/>
  <text x="96" y="124" font-family="'Arial Black', Impact, sans-serif" font-size="30" fill="{WH}">N.º 001</text>
  <text x="268" y="500" font-family="'Arial Black', Impact, sans-serif" font-size="33" text-anchor="middle" fill="{DK}">PEGA, COLECCIONA,</text>
  <text x="268" y="548" font-family="'Arial Black', Impact, sans-serif" font-size="40" text-anchor="middle" fill="{MG}">ESTRÉNALO</text>
  <path d="M96 590 H440" stroke="{DK}" stroke-width="4" stroke-dasharray="2 9" stroke-linecap="round"/>
  <text x="268" y="618" font-family="'Helvetica Neue', Arial, sans-serif" font-weight="700" font-size="18" letter-spacing="6" text-anchor="middle" fill="{DK}">EDICIÓN NUMERADA</text>
</svg>'''

CROMO_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Cromo icono">
  <defs><linearGradient id="f" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{MG}"/><stop offset=".4" stop-color="{YL}"/><stop offset="1" stop-color="{EB}"/></linearGradient></defs>
  <rect width="512" height="512" rx="112" fill="{DK}"/>
  <g transform="rotate(-8 256 256)">
    <rect x="116" y="70" width="280" height="372" rx="26" fill="url(#f)"/>
    <rect x="136" y="90" width="240" height="332" rx="14" fill="{EB}"/>
    <text x="256" y="330" font-family="'Arial Black', Impact, sans-serif" font-size="230" text-anchor="middle" fill="{DK}" transform="translate(6 6)">C</text>
    <text x="256" y="330" font-family="'Arial Black', Impact, sans-serif" font-size="230" text-anchor="middle" fill="{YL}">C</text>
    <circle cx="340" cy="146" r="28" fill="{MG}"/>
  </g>
</svg>'''

CROMO_CSS = f'''
:root{{--a:{EB};--b:{YL};--c:{MG};--d:{DK};}}
.cover{{background:{EB};color:{WH}}}
.h{{font-family:"Arial Black",Impact,sans-serif;font-weight:900;text-transform:uppercase;letter-spacing:-.01em}}
.body{{font-family:"Helvetica Neue",Arial,sans-serif}}
.tag{{background:{WH};color:{DK};border:3px solid {DK};border-radius:4mm;box-shadow:6px 6px 0 {MG}}}
.tag .price{{font-family:"Arial Black",sans-serif;font-size:30px;color:{EB}}}
.post{{background:{EB};color:{WH}}}
.post .big{{font-family:"Arial Black",sans-serif;font-size:40px;line-height:1;text-transform:uppercase;color:{YL};text-shadow:4px 4px 0 {DK}}}
.post .pill{{background:{MG};color:{WH};font-weight:700}}
'''

# =====================================================================
# C. ESQUINA 90: la placa de la calle, el parche de la esquina
# =====================================================================
PL, PW, PY, PR, PI = "#0b4fa8", "#ffffff", "#ffc928", "#d92b2b", "#0a1f44"

ESQUINA_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 720 360" role="img" aria-label="Esquina 90">
  <rect x="26" y="40" width="680" height="290" rx="30" fill="{PI}" opacity=".3"/>
  <rect x="14" y="26" width="680" height="290" rx="30" fill="{PL}"/>
  <rect x="34" y="46" width="640" height="250" rx="18" fill="none" stroke="{PW}" stroke-width="7"/>
  <circle cx="54" cy="66" r="6" fill="{PW}"/><circle cx="654" cy="66" r="6" fill="{PW}"/><circle cx="54" cy="276" r="6" fill="{PW}"/><circle cx="654" cy="276" r="6" fill="{PW}"/>
  <text x="62" y="150" font-family="'Helvetica Neue', Arial, sans-serif" font-weight="700" font-size="30" letter-spacing="12" fill="{PY}">TENIS · ROPA</text>
  <text x="62" y="248" font-family="'Arial Black', Impact, sans-serif" font-size="86" letter-spacing="0" fill="{PW}">ESQUINA</text>
  <circle cx="582" cy="150" r="78" fill="{PY}" stroke="{PI}" stroke-width="8"/>
  <text x="582" y="188" font-family="'Arial Black', Impact, sans-serif" font-size="100" text-anchor="middle" fill="{PR}" letter-spacing="-4">90</text>
  <path d="M62 274 H300" stroke="{PY}" stroke-width="5" stroke-linecap="round"/>
  <text x="582" y="274" font-family="'Helvetica Neue', Arial, sans-serif" font-weight="700" font-size="18" letter-spacing="6" text-anchor="middle" fill="{PW}">ORIGINAL</text>
</svg>'''

ESQUINA_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Esquina 90 icono">
  <rect width="512" height="512" rx="112" fill="{PL}"/>
  <rect x="44" y="44" width="424" height="424" rx="76" fill="none" stroke="{PW}" stroke-width="12"/>
  <text x="256" y="190" font-family="'Helvetica Neue', Arial, sans-serif" font-weight="700" font-size="54" letter-spacing="10" text-anchor="middle" fill="{PY}">ESQ.</text>
  <circle cx="256" cy="310" r="132" fill="{PY}"/>
  <text x="256" y="364" font-family="'Arial Black', Impact, sans-serif" font-size="150" text-anchor="middle" fill="{PR}" letter-spacing="-6">90</text>
</svg>'''

ESQUINA_CSS = f'''
:root{{--a:{PL};--b:{PW};--c:{PR};--d:{PY};}}
.cover{{background:{PL};color:{PW}}}
.h{{font-family:"Arial Black",Impact,sans-serif;font-weight:900;text-transform:uppercase;letter-spacing:-.01em}}
.body{{font-family:"Helvetica Neue",Arial,sans-serif}}
.tag{{background:{PW};color:{PI};border:3px solid {PL};border-radius:3mm}}
.tag .price{{font-family:"Arial Black",sans-serif;font-size:30px;color:{PR}}}
.post{{background:{PL};color:{PW}}}
.post .big{{font-family:"Arial Black",sans-serif;font-size:38px;line-height:1.02;text-transform:uppercase}}
.post .pill{{background:{PY};color:{PI};font-weight:700}}
'''

BRANDS = [
    dict(
        slug="4-pa-estrenar", name="Pa' Estrenar", short="estrenar", num="A", logo=ESTRENAR_LOGO, icon=ESTRENAR_ICON, css=ESTRENAR_CSS,
        concept="Ritual", tagline="Algo original pa' estrenar.",
        alt_taglines=["Estrena de verdad.", "Original, recién sacado de la caja.", "Pa' el 31, pa' hoy, pa' ya."],
        story=("En Colombia <b>estrenar</b> es casi un ritual: ropa nueva para diciembre, para un cumpleaños, para el primer día de algo. "
               "La marca vende esa emoción: el momento de quitarle la etiqueta y ponérselo. "
               "Todo es original, y todo se siente como regalo."),
        refs=["Etiquetas colgantes y papel de regalo de los 90", "Catálogos de fin de año y tarjetas con confeti",
              "Colores de navidad bien colombiana: rojo cereza, verde botella, dorado"],
        fit=["Mejor para: toda la tienda, y regalos", "Se siente: cálido, emocionante, de familia", "Cuidado: no verse solo navideño; que funcione todo el año"],
        palette=[("Rojo cereza", CH, "Color principal, precio"), ("Crema", CR, "Papel, etiqueta"), ("Verde botella", GR, "Fondo, texto"), ("Dorado", GD, "Brillos, detalles")],
        fonts=[("Títulos", "Georgia Bold Italic", "Georgia,serif;font-weight:700;font-style:italic", "pa' estrenar"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Quítale la etiqueta y póntelo.")],
        do=["Hablar del momento: «estréna(lo) hoy»", "Mostrar la etiqueta colgante en las fotos", "Usar brillitos dorados con moderación"],
        dont=["Llenar todo de adornos navideños", "Sonar a rebaja o liquidación", "Más de un brillo por pieza"],
        post_title="para estrenar este fin de semana", post_sub="Chaqueta Columbia · talla M · original",
        orig="100 % ORIGINAL", tag_item="Tenis Nike Air Force 1 · talla 9", cover_sub="Ritual · regalo · 90s", icon_bg=CH, avatar_bg=CH,
    ),
    dict(
        slug="5-cromo", name="Cromo", short="CROMO", num="B", logo=CROMO_LOGO, icon=CROMO_ICON, css=CROMO_CSS,
        concept="Colección", tagline="Cada par, un cromo.",
        alt_taglines=["Me falta ese par.", "Pega, colecciona, estrénalo.", "Edición numerada. Original."],
        story=("En los 90 todos andábamos con el álbum de cromos y el «me falta, me falta». "
               "<b>Cromo</b> convierte cada par y cada prenda en una figurita para coleccionar: cada drop lleva número, y cuando se acaba, se acaba. "
               "Es divertido, compartible y le da valor a lo original."),
        refs=["Álbumes y figuritas de los 90, bordes foil y brillo", "Colores eléctricos: azul, magenta, amarillo",
              "Numeración tipo «N.º 001» y sellos de edición"],
        fit=["Mejor para: tenis, drops y ediciones limitadas", "Se siente: juguetón, coleccionable, muy compartible", "Cuidado: no copiar álbumes ni logos de editoriales reales"],
        palette=[("Azul eléctrico", EB, "Color principal"), ("Amarillo", YL, "Títulos"), ("Magenta", MG, "Acento, sellos"), ("Tinta", DK, "Texto, sombras")],
        fonts=[("Títulos", "Arial Black (mayúsculas)", '"Arial Black",sans-serif', "CROMO"), ("Texto", "Helvetica Neue", '"Helvetica Neue",Arial,sans-serif', "Cada par lleva su número.")],
        do=["Numerar cada drop: «N.º 014»", "Fotografiar el par como una carta de colección", "Usar el brillo foil solo en el borde"],
        dont=["Imitar el diseño de álbumes o marcas reales", "Todo con degradado arcoíris", "Textos largos sobre fondos de color"],
        post_title="N.º 014: ya salió", post_sub="Zapatillas Adidas · talla 9 · original",
        orig="N.º 014 · ORIGINAL", tag_item="Adidas Samba · talla 9", cover_sub="Colección · cromos · 90s", icon_bg=DK, avatar_bg=DK,
    ),
    dict(
        slug="6-esquina-90", name="Esquina 90", short="ESQUINA", num="C", logo=ESQUINA_LOGO, icon=ESQUINA_ICON, css=ESQUINA_CSS,
        concept="Barrio", tagline="Nos vemos en la esquina.",
        alt_taglines=["Lo original llegó a la esquina.", "De la esquina pa' tus pies.", "Esquina 90: aquí se estrena."],
        story=("La esquina es donde se junta el parche, donde estaba la tienda del barrio. «90» tiene doble sentido: los años 90 y el número de una calle, como en cualquier dirección colombiana. "
               "La marca se siente de barrio, cercana, con una placa de nomenclatura como símbolo. Nada de gringo: es de aquí."),
        refs=["Placas de nomenclatura urbana (calle y carrera)", "Rótulos de tiendas de barrio de los 90", "Azul, blanco, amarillo y rojo, planos y fuertes"],
        fit=["Mejor para: toda la tienda", "Se siente: cercano, de barrio, con humor", "Cuidado: no copiar las placas oficiales de ninguna ciudad"],
        palette=[("Azul placa", PL, "Fondo, color principal"), ("Blanco", PW, "Texto, borde"), ("Amarillo", PY, "Sello 90, detalles"), ("Rojo", PR, "Número, precio")],
        fonts=[("Títulos", "Arial Black (mayúsculas)", '"Arial Black",sans-serif', "ESQUINA 90"), ("Texto", "Helvetica Neue", '"Helvetica Neue",Arial,sans-serif', "Nos vemos en la esquina.")],
        do=["Hablar de barrio: «parce», «a la orden»", "Usar la placa como marco de las fotos", "Dar direcciones divertidas: «Esquina 90 con ofertas»"],
        dont=["Copiar placas oficiales de una ciudad", "Más de dos colores fuertes por pieza", "Sonar corporativo"],
        post_title="llegó a la esquina", post_sub="Buzo Tommy Hilfiger · talla L · original",
        orig="100 % ORIGINAL", tag_item="Nike Dunk Low · talla 9", cover_sub="Barrio · placa · 90s", icon_bg=PL, avatar_bg=PL,
    ),
]

for b in BRANDS:
    with open(os.path.join(OUT, f"propuesta-{b['slug']}.html"), "w") as f:
        f.write(b1.page(b))
    with open(os.path.join(OUT, "logos", f"{b['slug']}-logo.svg"), "w") as f:
        f.write(b["logo"])
    with open(os.path.join(OUT, "logos", f"{b['slug']}-icono.svg"), "w") as f:
        f.write(b["icon"])
print("ok ronda 2", [b["slug"] for b in BRANDS])
