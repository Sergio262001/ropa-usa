"""Ronda 3: tres propuestas pegadas al modelo de negocio (saldos de marca, descuento real, original comprobado).
Sin referencias a EE. UU. ni a los 90. Uso: python3 build3.py
"""
import os
import build as b1

OUT = b1.OUT

# =====================================================================
# D. CAZADO: lo cazamos por ti
# =====================================================================
OR, OL, BO, NG = "#ff6a13", "#2f3b1f", "#f3efe4", "#151515"

def cross(cx, cy, r, col, w):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{col}" stroke-width="{w}"/>'
            f'<path d="M{cx} {cy-r-22}V{cy-r+26}M{cx} {cy+r-26}V{cy+r+22}M{cx-r-22} {cy}H{cx-r+26}M{cx+r-26} {cy}H{cx+r+22}" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>')

TAG = lambda x, y, s, col: (f'<g transform="translate({x} {y}) scale({s})"><path d="M-40 -52 H22 L52 -22 V40 Q52 52 40 52 H-40 Q-52 52 -52 40 V-40 Q-52 -52 -40 -52Z" fill="{col}"/>'
                            f'<circle cx="24" cy="-24" r="9" fill="{BO}"/></g>')

CAZADO_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 300" role="img" aria-label="Cazado">
  {cross(150, 150, 100, OL, 14)}
  {TAG(150, 150, 1.0, OR)}
  <text x="290" y="178" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="118" letter-spacing="2" fill="{OL}">CAZADO</text>
  <rect x="292" y="198" width="530" height="40" fill="{OR}"/>
  <text x="557" y="226" font-family="Futura, 'Avenir Next', sans-serif" font-weight="700" font-size="17" letter-spacing="5" text-anchor="middle" fill="{BO}">MARCA ORIGINAL · BIEN CAZADA</text>
</svg>'''

CAZADO_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Cazado icono">
  <rect width="512" height="512" rx="112" fill="{OL}"/>
  {cross(256, 256, 150, BO, 20)}
  {TAG(256, 256, 1.7, OR)}
</svg>'''

CAZADO_CSS = f'''
:root{{--a:{OL};--b:{BO};--c:{OR};--d:{NG};}}
.cover{{background:{BO};color:{OL}}}
.h{{font-family:Futura,"Avenir Next",sans-serif;font-weight:700;text-transform:uppercase;letter-spacing:.01em}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}}
.tag{{background:{BO};color:{NG};border:3px solid {OL};border-radius:3mm}}
.tag .price{{font-family:Futura,sans-serif;font-weight:700;font-size:32px;color:{OR}}}
.post{{background:{OL};color:{BO}}}
.post .big{{font-family:Futura,sans-serif;font-weight:700;font-size:40px;line-height:1.02;text-transform:uppercase;color:{BO}}}
.post .pill{{background:{OR};color:{BO};font-weight:700}}
'''

# =====================================================================
# E. SALDO FINO: precio de saldo, marca fina
# =====================================================================
SK, SC, SR, SG = "#111111", "#f5efe3", "#e0262b", "#8a8378"

SALDO_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 700 360" role="img" aria-label="Saldo Fino">
  <text x="350" y="80" font-family="Didot, 'Bodoni 72', Georgia, serif" font-size="34" letter-spacing="4" text-anchor="middle" fill="{SG}">antes $389.900</text>
  <path d="M222 70 L478 62" stroke="{SR}" stroke-width="6" stroke-linecap="round"/>
  <text x="350" y="214" font-family="Didot, 'Bodoni 72', Georgia, serif" font-style="italic" font-size="128" text-anchor="middle" fill="{SK}">Saldo</text>
  <text x="350" y="300" font-family="Didot, 'Bodoni 72', Georgia, serif" font-weight="700" font-size="76" letter-spacing="34" text-anchor="middle" fill="{SK}" transform="translate(17 0)">FINO</text>
  <rect x="150" y="318" width="400" height="8" fill="{SR}"/>
</svg>'''

SALDO_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Saldo Fino icono">
  <rect width="512" height="512" rx="112" fill="{SK}"/>
  <text x="256" y="338" font-family="Didot, 'Bodoni 72', Georgia, serif" font-style="italic" font-size="250" text-anchor="middle" fill="{SC}">Sf</text>
  <rect x="120" y="390" width="272" height="16" fill="{SR}"/>
</svg>'''

SALDO_CSS = f'''
:root{{--a:{SK};--b:{SC};--c:{SR};--d:{SG};}}
.cover{{background:{SC};color:{SK}}}
.h{{font-family:Didot,"Bodoni 72",Georgia,serif;font-style:italic}}
.body{{font-family:"Avenir Next","Helvetica Neue",sans-serif}}
.tag{{background:{SC};color:{SK};border:1.5px solid {SK}}}
.tag .price{{font-family:Didot,Georgia,serif;font-weight:700;font-size:32px;color:{SR}}}
.post{{background:{SK};color:{SC}}}
.post .big{{font-family:Didot,Georgia,serif;font-style:italic;font-size:44px;line-height:1.02}}
.post .pill{{background:{SR};color:{SC};font-weight:600}}
'''

# =====================================================================
# F. SIN CUENTO: te mostramos la factura
# =====================================================================
PA, TI, VE, AZ = "#fbfaf5", "#1b1b1b", "#1a8a4a", "#2350c8"

def zig(x0, x1, y, h, n):
    w = (x1 - x0) / n
    return " ".join(f"L{x0 + w*i + w/2:.1f} {y+h} L{x0 + w*(i+1):.1f} {y}" for i in range(n))

SC_LOGO = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 540 640" role="img" aria-label="Sin Cuento">
  <path d="M70 40 H450 V560 {zig(450, 70, 560, 22, 14).replace('L', 'L')} Z" fill="{TI}" opacity=".18" transform="translate(12 12)"/>
  <path d="M70 40 H450 V560 {zig(450, 70, 560, 22, 14)} Z" fill="{PA}" stroke="{TI}" stroke-width="5" stroke-linejoin="round"/>
  <text x="260" y="104" font-family="Menlo, Courier, monospace" font-size="20" letter-spacing="3" text-anchor="middle" fill="{TI}">*** TENIS Y ROPA ***</text>
  <text x="260" y="200" font-family="'Arial Black', Impact, sans-serif" font-size="74" text-anchor="middle" fill="{TI}">SIN</text>
  <text x="260" y="276" font-family="'Arial Black', Impact, sans-serif" font-size="74" text-anchor="middle" fill="{TI}">CUENTO</text>
  <path d="M100 306 H420" stroke="{TI}" stroke-width="3" stroke-dasharray="6 6"/>
  <g font-family="Menlo, Courier, monospace" font-size="21" fill="{TI}">
    <text x="104" y="350">ORIGINAL ..... SÍ</text>
    <text x="104" y="386">FACTURA ...... SÍ</text>
    <text x="104" y="422">DESCUENTO .... SÍ</text>
    <text x="104" y="458">CUENTO ....... NO</text>
  </g>
  <path d="M100 484 H420" stroke="{TI}" stroke-width="3" stroke-dasharray="6 6"/>
  <text x="260" y="526" font-family="Menlo, Courier, monospace" font-size="18" letter-spacing="2" text-anchor="middle" fill="{TI}">GRACIAS POR NO COMER CUENTO</text>
  <g transform="rotate(-14 440 470)">
    <circle cx="440" cy="470" r="62" fill="none" stroke="{VE}" stroke-width="7"/>
    <circle cx="440" cy="470" r="50" fill="none" stroke="{VE}" stroke-width="2.5"/>
    <text x="440" y="460" font-family="'Arial Black', Impact, sans-serif" font-size="14" letter-spacing="1" text-anchor="middle" fill="{VE}">VERIFICADO</text>
    <path d="M420 476 l14 14 l28 -28" fill="none" stroke="{VE}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"/>
  </g>
</svg>'''

SC_ICON = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Sin Cuento icono">
  <rect width="512" height="512" rx="112" fill="{VE}"/>
  <path d="M136 70 H376 V400 {zig(376, 136, 400, 20, 8)} Z" fill="{PA}"/>
  <path d="M170 130 H342 M170 175 H310 M170 220 H330" stroke="{TI}" stroke-width="14" stroke-linecap="round"/>
  <circle cx="256" cy="316" r="62" fill="none" stroke="{VE}" stroke-width="12"/>
  <path d="M226 318 l20 20 l38 -40" fill="none" stroke="{VE}" stroke-width="16" stroke-linecap="round" stroke-linejoin="round"/>
</svg>'''

SC_CSS = f'''
:root{{--a:{TI};--b:{PA};--c:{VE};--d:{AZ};}}
.cover{{background:#e9e6dc;color:{TI}}}
.h{{font-family:"Arial Black",Impact,sans-serif;text-transform:uppercase}}
.body{{font-family:"Helvetica Neue",Arial,sans-serif}}
.tag{{background:{PA};color:{TI};border:2px dashed {TI};font-family:Menlo,monospace}}
.tag .price{{font-family:Menlo,monospace;font-weight:700;font-size:28px;color:{TI}}}
.post{{background:{PA};color:{TI};border:2px solid {TI}}}
.post .big{{font-family:"Arial Black",sans-serif;font-size:38px;line-height:1.02;text-transform:uppercase}}
.post .sub{{font-family:Menlo,monospace}}
.post .pill{{background:{VE};color:#fff;font-weight:700}}
'''

BRANDS = [
    dict(
        slug="7-cazado", name="Cazado", short="CAZADO", num="D", logo=CAZADO_LOGO, icon=CAZADO_ICON, css=CAZADO_CSS,
        concept="La cacería", tagline="Marca original, bien cazada.",
        alt_taglines=["Lo cazamos por ti.", "Recién cazado.", "Si está aquí, es porque valía la pena."],
        story=("El negocio es exactamente eso: <b>cazar</b>. Recorrer tiendas de saldos y vigilar ofertas hasta encontrar la prenda de marca a un precio que casi nadie consigue. "
               "La marca convierte ese trabajo en la promesa: aquí no hay de todo, hay lo que vale la pena. Cada pieza es un hallazgo."),
        refs=["Mira y etiqueta de precio como símbolo", "Naranja de cacería y verde oliva, como ropa outdoor", "Sellos de «recién cazado» en cada publicación"],
        fit=["Mejor para: toda la tienda", "Se siente: activo, astuto, confiable", "Cuidado: no sonar agresivo ni a armas"],
        palette=[("Verde oliva", OL, "Color principal, texto"), ("Hueso", BO, "Fondo"), ("Naranja caza", OR, "Etiqueta, precio"), ("Negro", NG, "Detalles")],
        fonts=[("Títulos", "Futura Bold (mayúsculas)", "Futura,sans-serif;font-weight:700", "RECIÉN CAZADO"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Lo encontramos, lo revisamos y te lo traemos.")],
        do=["Contar el hallazgo: «lo encontramos en saldo»", "Mostrar cuánto ahorras frente al precio normal", "Sello «recién cazado» en cada producto nuevo"],
        dont=["Imágenes de armas o animales", "Prometer lo que no hay", "Llenar de naranja: es solo acento"],
        post_title="recién cazado", post_sub="Chaqueta Columbia · talla M · original",
        orig="ORIGINAL · BIEN CAZADO", tag_item="Nike Air Force 1 · talla 9", cover_sub="Cacería · hallazgo · marca original", icon_bg=OL, avatar_bg=OL,
    ),
    dict(
        slug="8-saldo-fino", name="Saldo Fino", short="FINO", num="E", logo=SALDO_LOGO, icon=SALDO_ICON, css=SALDO_CSS,
        concept="Lujo accesible", tagline="Marca fina, precio de saldo.",
        alt_taglines=["Fino, pero en saldo.", "Lo fino también se rebaja.", "Antes $389.900. Ahora, fino."],
        story=("Lo que vendemos son <b>saldos</b>: prendas de marca que salen de temporada y bajan de precio. Pero la marca es <b>fina</b>: Tommy, Calvin Klein, Nike, Columbia. "
               "El nombre dice las dos cosas sin pena. Se ve como boutique, no como outlet, y siempre muestra el precio tachado para que el ahorro se note."),
        refs=["Revistas de moda: tipografía Didot, mucho blanco", "El precio tachado en rojo como firma", "Negro, crema y un solo rojo"],
        fit=["Mejor para: ropa de marca (Tommy, CK, Polo)", "Se siente: elegante, confiable, de buen gusto", "Cuidado: que no se vea caro e inalcanzable"],
        palette=[("Negro", SK, "Texto, fondo"), ("Crema", SC, "Fondo"), ("Rojo tachado", SR, "Precio, raya"), ("Gris", SG, "Precio anterior")],
        fonts=[("Títulos", "Didot Italic", "Didot,Georgia,serif;font-style:italic", "Saldo Fino"), ("Texto", "Avenir Next", '"Avenir Next",sans-serif', "Antes $389.900 · Ahora $219.900")],
        do=["Mostrar siempre el precio anterior tachado", "Fotos limpias con fondo claro", "Pocas palabras, mucho espacio"],
        dont=["Gritar «¡LIQUIDACIÓN!»", "Colores neón o muchos adornos", "Inventar precios anteriores: solo los reales de la etiqueta"],
        post_title="Fino, pero en saldo.", post_sub="Buzo Calvin Klein · talla L · antes $329.900",
        orig="ORIGINAL · ANTES $389.900", tag_item="Chaqueta Tommy Hilfiger · talla M", cover_sub="Boutique · precio tachado · marca original", icon_bg=SK, avatar_bg=SK,
    ),
    dict(
        slug="9-sin-cuento", name="Sin Cuento", short="SIN CUENTO", num="F", logo=SC_LOGO, icon=SC_ICON, css=SC_CSS,
        concept="Confianza", tagline="Original, con factura y sin cuento.",
        alt_taglines=["Te mostramos la factura.", "Original o te devolvemos.", "Descuento real. Sin cuento."],
        story=("El miedo número uno de quien compra marca en Colombia es que sea réplica. «<b>Sin cuento</b>» es decirlo de frente: original, con la factura de compra a la vista y con un descuento real, no inflado. "
               "El símbolo es un recibo con un sello de verificado: la prueba es la marca."),
        refs=["Tirilla de caja registradora y letra de máquina", "Sello de tinta «verificado»", "Papel blanco, tinta negra y verde de sello"],
        fit=["Mejor para: toda la tienda, sobre todo tenis", "Se siente: honesto, directo, con humor", "Cuidado: cumplir siempre: mostrar la factura de verdad"],
        palette=[("Tinta", TI, "Texto"), ("Papel", PA, "Fondo"), ("Verde sello", VE, "Verificado, botones"), ("Azul bolígrafo", AZ, "Notas a mano")],
        fonts=[("Títulos", "Arial Black (mayúsculas)", '"Arial Black",sans-serif', "SIN CUENTO"), ("Recibo", "Menlo", "Menlo,monospace", "ORIGINAL ........ SÍ")],
        do=["Publicar la foto de la factura con cada producto (tapando datos personales)", "Hablar claro: precio, talla, estado", "Sello verde de «verificado» en las fotos"],
        dont=["Decir «original» sin poder probarlo", "Descuentos inflados", "Exponer datos de la tarjeta o del comprador en la factura"],
        post_title="con factura y todo", post_sub="Nike Dunk Low · talla 9 · original",
        orig="FACTURA ✓ ORIGINAL ✓", tag_item="Nike Dunk Low · talla 9", cover_sub="Confianza · factura · marca original", icon_bg=VE, avatar_bg=VE,
    ),
]

for b in BRANDS:
    with open(os.path.join(OUT, f"propuesta-{b['slug']}.html"), "w") as f:
        f.write(b1.page(b))
    with open(os.path.join(OUT, "logos", f"{b['slug']}-logo.svg"), "w") as f:
        f.write(b["logo"])
    with open(os.path.join(OUT, "logos", f"{b['slug']}-icono.svg"), "w") as f:
        f.write(b["icon"])
print("ok ronda 3", [b["slug"] for b in BRANDS])
