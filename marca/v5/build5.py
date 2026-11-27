"""Ronda 5: tres conceptos con investigación + moodboard + sistema + aplicaciones (A4 horizontal).
Uso: python3 build5.py  → v5/*.html ; luego Chrome → PDF.
"""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))
CRED = json.load(open(os.path.join(HERE, "img", "creditos.json")))


def credit(keys):
    return " · ".join(f'{CRED[k]["artist"] or "autor"} ({CRED[k]["lic"]}, Wikimedia Commons)' for k in keys)


BASE = r'''
@page{size:297mm 210mm;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Inter,"Helvetica Neue",sans-serif;color:#141414;font-size:11.5px;line-height:1.45}
.pg{width:297mm;height:210mm;position:relative;overflow:hidden;page-break-after:always}
.pg:last-child{page-break-after:auto}
.pad{padding:12mm 14mm}
.kick{font-size:9px;letter-spacing:.22em;text-transform:uppercase;font-weight:700;opacity:.7}
.foot{position:absolute;left:14mm;right:14mm;bottom:7mm;display:flex;justify-content:space-between;font-size:8px;letter-spacing:.16em;text-transform:uppercase;opacity:.6}
h3{font-size:9px;letter-spacing:.2em;text-transform:uppercase;margin:0 0 2mm;opacity:.65}
.cols{display:grid;gap:8mm}
.lead{font-size:19px;line-height:1.3;font-weight:700}
p{margin-bottom:2.5mm}
.mb{display:grid;grid-template-columns:repeat(6,1fr);grid-template-rows:repeat(4,1fr);gap:2.5mm;height:168mm}
.mb>div{border-radius:2mm;overflow:hidden;position:relative}
.mb img{width:100%;height:100%;object-fit:cover;display:block}
.chip{display:flex;flex-direction:column;justify-content:flex-end;padding:2mm;font-size:8px;font-weight:700}
.svgfit svg{width:100%;height:100%;display:block}
.cred{position:absolute;left:14mm;right:14mm;bottom:4mm;font-size:6.5px;opacity:.55}
.disc{background:#2b2d31;color:#dbdee1;border-radius:3mm;padding:4mm;font-size:10px;font-family:Inter,sans-serif}
.disc .r{display:flex;gap:3mm}.disc .av{width:10mm;height:10mm;border-radius:50%;overflow:hidden;flex:none}
.disc .nm{color:#fff;font-weight:700}.disc .bt{background:#5865f2;color:#fff;font-size:7px;padding:0 1mm;border-radius:1mm;margin-left:1mm}
.disc .em{background:#1e1f22;border-left:1.2mm solid #3ba55c;border-radius:1mm;padding:2.5mm;margin-top:1.5mm}.disc b{color:#fff}
.lbl{font-size:8px;letter-spacing:.16em;text-transform:uppercase;opacity:.6;margin-bottom:1.5mm}
'''


def page_doc(title, css, pages):
    return f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>{title}</title>
<link rel="stylesheet" href="fonts.css"><style>{BASE}{css}</style><body>{"".join(pages)}</body></html>'''


# =====================================================================
# 1. EL EXCLUSIVO — gráfica picotera (Caribe)
# =====================================================================
X = dict(blk="#0b0b0f", mag="#ff2bd6", cya="#00e5ff", yel="#ffe500", org="#ff6a00", grn="#3dff6e", pur="#5b1bd6")


def ex_logo(w=None):
    ext = "".join(f'<text x="600" y="300" transform="translate({i*1.6:.1f} {i*1.6:.1f})" fill="#5c0050">EXCLUSIVO</text>' for i in range(1, 11))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 470" role="img" aria-label="El Exclusivo">
<defs><linearGradient id="chrome" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffbd0"/><stop offset=".42" stop-color="{X['yel']}"/><stop offset=".5" stop-color="#ffb300"/><stop offset="1" stop-color="{X['org']}"/></linearGradient>
<linearGradient id="chr2" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset=".5" stop-color="#9ff6ff"/><stop offset=".52" stop-color="{X['cya']}"/><stop offset="1" stop-color="#0077ff"/></linearGradient></defs>
<g transform="rotate(-5 600 92)"><rect x="500" y="40" width="200" height="98" rx="16" fill="{X['blk']}" stroke="{X['mag']}" stroke-width="8"/>
<text x="600" y="120" font-family="Bungee" font-size="80" text-anchor="middle" fill="url(#chr2)" stroke="{X['blk']}" stroke-width="3">EL</text></g>
<g font-family="Bungee" font-size="150" text-anchor="middle" stroke-linejoin="round">
<text x="600" y="300" transform="translate(16 16)" stroke="{X['blk']}" stroke-width="34" fill="{X['blk']}">EXCLUSIVO</text>
{ext}
<text x="600" y="300" stroke="{X['blk']}" stroke-width="30" fill="none">EXCLUSIVO</text>
<text x="600" y="300" stroke="{X['mag']}" stroke-width="18" fill="none">EXCLUSIVO</text>
<text x="600" y="300" stroke="{X['blk']}" stroke-width="6" fill="url(#chrome)">EXCLUSIVO</text>
</g>
<path d="M120 352 H1080 L1050 384 L1080 416 H120 L150 384Z" fill="{X['blk']}" stroke="{X['cya']}" stroke-width="5"/>
<text x="600" y="398" font-family="Bungee" font-size="34" text-anchor="middle" fill="{X['cya']}" letter-spacing="4">★ ORIGINALES · EL Nº 1 ★</text>
<path d="M60 170 L100 170 L80 210 L112 210 L56 290 L70 226 L44 226Z" fill="{X['yel']}" stroke="{X['blk']}" stroke-width="5"/>
<path d="M1140 170 L1100 170 L1120 210 L1088 210 L1144 290 L1130 226 L1156 226Z" fill="{X['yel']}" stroke="{X['blk']}" stroke-width="5"/>
</svg>'''


def ex_icon():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="El Exclusivo icono">
<defs><radialGradient id="cone" cx=".5" cy=".5" r=".5"><stop offset="0" stop-color="#2a2a33"/><stop offset=".7" stop-color="#0b0b0f"/><stop offset="1" stop-color="#3a3a46"/></radialGradient>
<linearGradient id="chI" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#fffbd0"/><stop offset=".45" stop-color="{X['yel']}"/><stop offset=".55" stop-color="#ffb300"/><stop offset="1" stop-color="{X['org']}"/></linearGradient></defs>
<rect width="512" height="512" rx="110" fill="{X['blk']}"/>
<circle cx="256" cy="256" r="214" fill="none" stroke="{X['mag']}" stroke-width="20"/>
<circle cx="256" cy="256" r="186" fill="url(#cone)" stroke="{X['cya']}" stroke-width="6" stroke-dasharray="4 12" stroke-linecap="round"/>
<circle cx="256" cy="256" r="150" fill="none" stroke="#2c2c38" stroke-width="10"/>
<text x="256" y="332" font-family="Bungee" font-size="230" text-anchor="middle" stroke="{X['mag']}" stroke-width="22" stroke-linejoin="round" fill="none">E</text>
<text x="256" y="332" font-family="Bungee" font-size="230" text-anchor="middle" stroke="{X['blk']}" stroke-width="6" fill="url(#chI)">E</text>
</svg>'''


EX_CSS = r'''
.ex{background:#0b0b0f;color:#fff}
.rays{background:repeating-conic-gradient(from 0deg at 50% 58%, #ff2bd6 0 6deg, #0b0b0f 6deg 15deg)}
.checker{background:conic-gradient(#ffe500 25%,#0b0b0f 0 50%,#ffe500 0 75%,#0b0b0f 0) 0 0/10mm 10mm}
.exh{font-family:Bungee;line-height:.95}
.neon{color:#00e5ff;text-shadow:0 0 6px #00e5ff99}
'''


def exclusivo():
    L, I = ex_logo(), ex_icon()
    p1 = f'''<section class="pg ex rays"><div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 58%,transparent 0 30%,#0b0b0fdd 70%)"></div>
<div class="pad" style="position:relative;height:100%;display:flex;flex-direction:column">
<div style="display:flex;justify-content:space-between" class="kick"><span>Propuesta 01 · Ronda 5</span><span>Gráfica picotera · Caribe colombiano</span></div>
<div style="flex:1;display:flex;align-items:center;justify-content:center"><div style="width:215mm">{L}</div></div>
<div class="exh neon" style="text-align:center;font-size:20px">EL QUE LO TIENE, LO TIENE.</div></div>
<div class="checker" style="position:absolute;left:0;right:0;bottom:0;height:5mm"></div></section>'''

    p2 = f'''<section class="pg" style="background:#fff7fd"><div class="pad cols" style="grid-template-columns:1.15fr 1fr;height:100%">
<div><div class="kick" style="color:#c4009e">01 · Investigación → concepto</div>
<h1 class="exh" style="font-size:46px;margin:3mm 0 5mm;color:#0b0b0f">EL<br><span style="color:#ff2bd6">EXCLUSIVO</span></h1>
<h3>Lo que encontramos</h3>
<p>En Barranquilla y Cartagena los <b>picós</b> (sistemas de sonido) se pintan a mano con tipografías voluminosas, colores fosforescentes y purpurina. La pintura no es adorno: es lo que <b>diferencia a un picó de otro</b>. Cada uno se presenta a lo grande («SOY EL Nº 1», «EL ROJO», «EL CHUKY»).</p>
<p>Y compiten por tener <b>el exclusivo</b>: el disco que solo suena en ese picó.</p>
<h3 style="margin-top:4mm">Insight</h3>
<p class="lead">Quien compra tenis originales a buen precio quiere lo mismo: tener el par que nadie más tiene.</p>
<h3 style="margin-top:4mm">Concepto</h3>
<p>La tienda es un picó: cada drop es <b>«el exclusivo de la semana»</b>, se anuncia a todo volumen y se va rápido. Voz orgullosa y con humor costeño, como la de un animador de picó.</p>
<h3 style="margin-top:3mm">Así habla</h3>
<p>«¡Llegó el exclusivo!» · «Soy el Nº 1 en originales» · «Este par no lo tiene nadie, mi llave» · «El que lo tiene, lo tiene».</p></div>
<div style="display:grid;grid-template-rows:88mm 88mm;gap:3mm"><img src="img/pico1.jpg" style="width:100%;height:100%;object-fit:cover;border-radius:2mm">
<img src="img/pico5.jpg" style="width:100%;height:100%;object-fit:cover;border-radius:2mm"></div></div>
<div class="cred">Fotos: {credit(["pico1", "pico5"])}. Fuentes: El Heraldo («Arte picoteril»), Mixmag («Picó sound systems»).</div></section>'''

    pal = "".join(f'<div class="chip" style="background:{c};color:{"#000" if c in (X["yel"], X["cya"], X["grn"]) else "#fff"}">{n}<br>{c.upper()}</div>' for n, c in (("Negro picó", X["blk"]), ("Fucsia", X["mag"]), ("Cian", X["cya"]), ("Amarillo", X["yel"]), ("Naranja", X["org"]), ("Verde fosfo", X["grn"])))
    p3 = f'''<section class="pg ex"><div class="pad" style="padding-bottom:10mm"><div class="kick" style="margin-bottom:3mm;color:#00e5ff">02 · Moodboard</div>
<div class="mb">
<div style="grid-column:1/3;grid-row:1/5"><img src="img/pico1.jpg"></div>
<div style="grid-column:3/5;grid-row:1/3"><img src="img/pico2.jpg" style="object-position:50% 70%"></div>
<div style="grid-column:5/7;grid-row:1/2;background:#ff2bd6;display:flex;align-items:center;justify-content:center"><span class="exh" style="font-size:40px;color:#ffe500;-webkit-text-stroke:2px #0b0b0f;text-shadow:4px 4px 0 #0b0b0f">¡LLEGÓ!</span></div>
<div style="grid-column:5/6;grid-row:2/3" class="checker"></div>
<div style="grid-column:6/7;grid-row:2/4" class="rays"></div>
<div style="grid-column:3/4;grid-row:3/5"><img src="img/pico3.jpg" style="object-position:50% 80%"></div>
<div style="grid-column:4/6;grid-row:3/4;display:grid;grid-template-columns:repeat(3,1fr);gap:1.5mm;background:transparent">{pal}</div>
<div style="grid-column:4/6;grid-row:4/5;background:#141418;padding:3mm"><div style="font-family:Bungee;font-size:22px;color:#fff">Bungee</div><div style="font-family:'Bungee Shade';font-size:22px;color:#ff2bd6">SHADE</div><div style="font-family:Inter;font-size:9px;color:#aaa;margin-top:1mm">Inter · texto y precios</div></div>
<div style="grid-column:6/7;grid-row:4/5;background:#ffe500;color:#0b0b0f;padding:3mm;font-weight:800;font-size:10px;line-height:1.3">volumen · orgullo · neón · purpurina · rayos · «soy el Nº 1»</div>
</div></div>
<div class="cred" style="color:#fff">Fotos: {credit(["pico1", "pico2", "pico3"])}.</div></section>'''

    p4 = f'''<section class="pg" style="background:#f3f0f7"><div class="pad" style="height:100%;display:grid;grid-template-columns:1.6fr 1fr;grid-template-rows:auto 1fr 1fr;gap:5mm">
<div class="kick" style="grid-column:1/3;color:#c4009e">03 · Sistema de marca</div>
<div style="grid-row:2/4;background:#0b0b0f;border-radius:3mm;display:flex;flex-direction:column;justify-content:center;padding:8mm"><div class="lbl" style="color:#fff">Logo principal</div>{L}
<div style="display:flex;gap:6mm;margin-top:6mm;align-items:center"><div style="width:30mm">{I}</div><div style="width:16mm">{I}</div><div style="width:9mm">{I}</div><div style="color:#aaa;font-size:9px">Icono: el cono del parlante con la «E» cromada. App, Discord, Instagram.</div></div></div>
<div style="background:#fff;border-radius:3mm;padding:5mm"><div class="lbl">Versión a una tinta (sellos, cajas)</div>
<div style="font-family:Bungee;font-size:44px;color:#0b0b0f;line-height:1">EL<br>EXCLUSIVO</div></div>
<div style="background:#fff;border-radius:3mm;padding:5mm"><div class="lbl">Reglas</div>
<p>• Fondo negro o rayos fucsia: el neón solo brilla sobre oscuro.<br>• Máximo 3 colores neón por pieza.<br>• Precios y tallas en Inter, siempre legibles.<br>• Nada de logos de Nike/Adidas en el diseño: el producto habla solo.</p></div>
</div></section>'''

    p5 = f'''<section class="pg ex"><div class="pad" style="height:100%;display:grid;grid-template-columns:1fr 1fr 1fr;gap:6mm;align-content:start">
<div class="kick" style="grid-column:1/4;color:#00e5ff">04 · En uso</div>
<div><div class="lbl">Post de Instagram · drop</div>
<div class="rays" style="aspect-ratio:1;border-radius:2mm;position:relative;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;padding:5mm">
<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 55%,transparent 20%,#0b0b0fee 75%)"></div>
<div style="position:relative;font-family:Bungee;color:#00e5ff;font-size:12px">EL EXCLUSIVO DE LA SEMANA</div>
<div style="position:relative;text-align:center"><div style="font-family:Bungee;font-size:38px;line-height:.95;color:#ffe500;-webkit-text-stroke:1.5px #0b0b0f;text-shadow:3px 3px 0 #ff2bd6">JORDAN<br>1 LOW</div>
<div style="font-family:Inter;font-weight:800;color:#fff;margin-top:2mm">Talla 9.5 · original · $389.900</div></div>
<div style="position:relative;display:flex;justify-content:space-between;align-items:end"><span style="background:#ff2bd6;color:#fff;font-family:Bungee;font-size:10px;padding:1mm 2.5mm;border-radius:10mm">QUEDA 1</span><div style="width:11mm">{I}</div></div></div></div>
<div><div class="lbl">Sticker para la caja</div>
<div style="aspect-ratio:1;display:flex;align-items:center;justify-content:center"><div style="width:62mm;height:62mm;border-radius:50%;background:#ffe500;border:3mm solid #0b0b0f;display:flex;align-items:center;justify-content:center;transform:rotate(-8deg);box-shadow:0 0 0 1.5mm #ff2bd6">
<div style="text-align:center;font-family:Bungee;color:#0b0b0f;line-height:.95"><div style="font-size:14px">ESTE PAR ES</div><div style="font-size:30px;color:#ff2bd6;-webkit-text-stroke:1px #0b0b0f">EXCLUSIVO</div><div style="font-size:11px;margin-top:1mm">100 % ORIGINAL</div></div></div></div></div>
<div><div class="lbl">Etiqueta colgante</div>
<div style="width:52mm;margin:0 auto;background:#0b0b0f;border:1mm solid #ff2bd6;border-radius:3mm;padding:6mm 5mm;text-align:center;position:relative">
<div style="width:4mm;height:4mm;border-radius:50%;background:#fff;margin:0 auto 4mm"></div><div style="width:24mm;margin:0 auto">{I}</div>
<div style="font-family:Inter;color:#ccc;font-size:9px;margin-top:3mm">Nike Dunk Low · talla 9</div>
<div style="font-family:Bungee;color:#ffe500;font-size:24px">$329.900</div>
<div style="font-family:Bungee;color:#00e5ff;font-size:8px;letter-spacing:.1em">EL Nº 1 EN ORIGINALES</div></div></div>
<div style="grid-column:1/4"><div class="lbl">El radar en Discord habla como animador de picó</div>
<div class="disc"><div class="r"><div class="av">{I}</div><div><span class="nm">El Exclusivo</span><span class="bt">APP</span>
<div style="margin-top:1mm">¡Atención, atención! Llegó el exclusivo 🔊</div>
<div class="em"><b>🟢 COMPRAR · Air Jordan 1 Low</b><br>US$55 (antes US$115, −52 %) · tienda oficial · ganancia estimada 35 %</div></div></div></div></div>
</div></section>'''
    return page_doc("El Exclusivo: propuesta de marca", EX_CSS, [p1, p2, p3, p4, p5]), L, I


# =====================================================================
# 2. LA CONSENTIDA — chiva / bus escalera (Andes)
# =====================================================================
C = dict(yel="#ffcf00", red="#e4202a", grn="#0a9a4a", blu="#1f4fd8", wht="#fffaf0", ink="#141414", pnk="#ff5fa2")


def bands(y, h=14, order=("red", "grn", "blu")):
    return "".join(f'<rect x="40" y="{y + i*h}" width="1120" height="{h}" fill="{C[c]}"/>' for i, c in enumerate(order))


def rombos(y, x0=70, x1=1130, n=22):
    w = (x1 - x0) / n
    cols = [C["red"], C["blu"], C["grn"], C["pnk"]]
    return "".join(f'<path d="M{x0+w*i+w/2:.1f} {y-14} L{x0+w*i+w-4:.1f} {y} L{x0+w*i+w/2:.1f} {y+14} L{x0+w*i+4:.1f} {y}Z" fill="{cols[i%4]}" stroke="{C["ink"]}" stroke-width="3"/>' for i in range(n))


def co_logo():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 560" role="img" aria-label="La Consentida">
<rect x="52" y="72" width="1120" height="440" rx="34" fill="{C['ink']}"/>
<rect x="40" y="60" width="1120" height="440" rx="34" fill="{C['yel']}" stroke="{C['ink']}" stroke-width="7"/>
<clipPath id="cb"><rect x="40" y="60" width="1120" height="440" rx="34"/></clipPath>
<g clip-path="url(#cb)">{bands(60, 16)}{bands(452, 16, ("blu", "grn", "red"))}</g>
<rect x="40" y="60" width="1120" height="440" rx="34" fill="none" stroke="{C['ink']}" stroke-width="7"/>
<path d="M120 196 q40 -46 90 -10 q-30 -50 -78 -24 M1080 196 q-40 -46 -90 -10 q30 -50 78 -24" fill="none" stroke="{C['blu']}" stroke-width="7" stroke-linecap="round"/>
<g font-family="Lobster" text-anchor="middle" stroke-linejoin="round">
<text x="600" y="200" font-size="92" stroke="{C['ink']}" stroke-width="16" fill="{C['ink']}" transform="translate(5 5)">La</text>
<text x="600" y="200" font-size="92" stroke="{C['wht']}" stroke-width="12" fill="{C['blu']}" paint-order="stroke">La</text>
<text x="600" y="372" font-size="196" stroke="{C['ink']}" stroke-width="26" fill="{C['ink']}" transform="translate(9 9)">Consentida</text>
<text x="600" y="372" font-size="196" stroke="{C['wht']}" stroke-width="20" fill="{C['red']}" paint-order="stroke">Consentida</text>
</g>
<path d="M300 400 H900" stroke="{C['ink']}" stroke-width="4" stroke-dasharray="1 12" stroke-linecap="round"/>
<text x="600" y="432" font-family="'Alfa Slab One'" font-size="26" text-anchor="middle" letter-spacing="6" fill="{C['ink']}">ORIGINAL · ÚNICA · PA' CONSENTIRSE</text>
</svg>'''


def co_icon():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="La Consentida icono">
<rect width="512" height="512" rx="110" fill="{C['yel']}"/>
<clipPath id="ci"><rect width="512" height="512" rx="110"/></clipPath>
<g clip-path="url(#ci)"><rect y="0" width="512" height="26" fill="{C['red']}"/><rect y="26" width="512" height="22" fill="{C['grn']}"/><rect y="48" width="512" height="20" fill="{C['blu']}"/>
<rect y="444" width="512" height="20" fill="{C['blu']}"/><rect y="464" width="512" height="22" fill="{C['grn']}"/><rect y="486" width="512" height="26" fill="{C['red']}"/></g>
<text x="256" y="378" font-family="Lobster" font-size="330" text-anchor="middle" stroke="{C['ink']}" stroke-width="24" stroke-linejoin="round" fill="{C['ink']}" transform="translate(9 9)">C</text>
<text x="256" y="378" font-family="Lobster" font-size="330" text-anchor="middle" stroke="{C['wht']}" stroke-width="18" stroke-linejoin="round" fill="{C['red']}" paint-order="stroke">C</text>
<path d="M386 120 L404 142 L386 164 L368 142Z" fill="{C['blu']}" stroke="{C['ink']}" stroke-width="4"/>
</svg>'''


CO_CSS = r'''
.co{background:#ffcf00}
.stripes{background:linear-gradient(#e4202a 0 33%,#0a9a4a 0 66%,#1f4fd8 0)}
.rombo{background:conic-gradient(from 45deg,#e4202a 25%,#ffcf00 0 50%,#1f4fd8 0 75%,#ffcf00 0) 0 0/9mm 9mm}
.coh{font-family:Lobster;line-height:1}
.slab{font-family:'Alfa Slab One'}
'''


def consentida():
    L, I = co_logo(), co_icon()
    p1 = f'''<section class="pg co"><div class="stripes" style="position:absolute;left:0;right:0;top:0;height:9mm"></div><div class="stripes" style="position:absolute;left:0;right:0;bottom:0;height:9mm;transform:scaleY(-1)"></div>
<div class="pad" style="height:100%;display:flex;flex-direction:column;padding-top:16mm;padding-bottom:16mm">
<div style="display:flex;justify-content:space-between" class="kick"><span>Propuesta 02 · Ronda 5</span><span>Chivas y buses escalera · Andes colombianos</span></div>
<div style="flex:1;display:flex;align-items:center;justify-content:center"><div style="width:220mm">{L}</div></div>
<div class="slab" style="text-align:center;font-size:18px;color:#141414">Lo original, pa' consentirse.</div></div></section>'''

    p2 = f'''<section class="pg" style="background:#fffaf0"><div class="pad cols" style="grid-template-columns:1.15fr 1fr;height:100%">
<div><div class="kick" style="color:#e4202a">01 · Investigación → concepto</div>
<h1 class="coh" style="font-size:54px;margin:3mm 0 5mm;color:#e4202a">La Consentida</h1>
<h3>Lo que encontramos</h3>
<p>Las <b>chivas</b> (buses escalera) de Antioquia, Caldas y el Eje Cafetero se pintan a mano: franjas de colores, rombos, filetes y letras con sombra. Los estudios lo dicen claro: cada una expresa los gustos de su dueño, de su conductor y de su pintor, así que <b>no hay dos iguales</b>. Llevan nombres cariñosos pintados al frente, y cargan de todo de un pueblo a otro.</p>
<h3 style="margin-top:4mm">Insight</h3>
<p class="lead">En los saldos pasa lo mismo: casi todo es pieza única. Una talla, un color, una sola vez.</p>
<h3 style="margin-top:4mm">Concepto</h3>
<p><b>La Consentida</b> es el nombre que tendría la chiva más querida del pueblo. La tienda trata cada prenda como pieza única y al cliente como alguien que se merece darse un gusto: <b>consentirse con lo original sin pagar de más</b>. Funciona para tenis y para ropa, para hombre y para mujer.</p>
<h3 style="margin-top:3mm">Así habla</h3>
<p>«Pieza única, como las chivas» · «Consiéntase, que esto no se repite» · «Llegó cargadita» · «Súbase que se va».</p></div>
<div style="display:grid;grid-template-rows:88mm 88mm;gap:3mm"><img src="img/chiva4.jpg" style="width:100%;height:100%;object-fit:cover;border-radius:2mm">
<img src="img/chiva2.jpg" style="width:100%;height:100%;object-fit:cover;border-radius:2mm"></div></div>
<div class="cred">Fotos: {credit(["chiva4", "chiva2"])}. Fuentes: La Tadeo DeArte, Universidad del Valle (Nexus), Universidad de Medellín.</div></section>'''

    pal = "".join(f'<div class="chip" style="background:{c};color:{"#141414" if c in (C["yel"], C["wht"]) else "#fff"};border:1px solid #14141422">{n}<br>{c.upper()}</div>' for n, c in (("Amarillo chiva", C["yel"]), ("Rojo", C["red"]), ("Verde", C["grn"]), ("Azul", C["blu"]), ("Rosado", C["pnk"]), ("Hueso", C["wht"])))
    p3 = f'''<section class="pg" style="background:#141414"><div class="pad" style="padding-bottom:10mm"><div class="kick" style="margin-bottom:3mm;color:#ffcf00">02 · Moodboard</div>
<div class="mb">
<div style="grid-column:1/3;grid-row:1/3"><img src="img/chiva1.jpg"></div>
<div style="grid-column:3/5;grid-row:1/4"><img src="img/chiva3.jpg"></div>
<div style="grid-column:5/7;grid-row:1/2;background:#ffcf00;display:flex;align-items:center;justify-content:center"><span class="coh" style="font-size:44px;color:#e4202a;-webkit-text-stroke:1.5px #fffaf0;text-shadow:3px 3px 0 #141414">Súbase</span></div>
<div style="grid-column:5/6;grid-row:2/3" class="rombo"></div>
<div style="grid-column:6/7;grid-row:2/3" class="stripes"></div>
<div style="grid-column:1/3;grid-row:3/5"><img src="img/chiva5.jpg"></div>
<div style="grid-column:5/7;grid-row:3/4;display:grid;grid-template-columns:repeat(3,1fr);gap:1.5mm">{pal}</div>
<div style="grid-column:3/5;grid-row:4/5;background:#fffaf0;padding:3mm"><div class="coh" style="font-size:26px;color:#e4202a">Lobster</div><div class="slab" style="font-size:16px">ALFA SLAB ONE</div><div style="font-size:9px;color:#666">Inter · texto y precios</div></div>
<div style="grid-column:5/7;grid-row:4/5;background:#1f4fd8;color:#fff;padding:3mm;font-weight:800;font-size:11px;line-height:1.3">hecho a mano · pieza única · franjas · rombos · cariño · viaje</div>
</div></div>
<div class="cred" style="color:#fff">Fotos: {credit(["chiva1", "chiva3", "chiva5"])}.</div></section>'''

    p4 = f'''<section class="pg" style="background:#fffaf0"><div class="pad" style="height:100%;display:grid;grid-template-columns:1.6fr 1fr;grid-template-rows:auto 1fr 1fr;gap:5mm">
<div class="kick" style="grid-column:1/3;color:#e4202a">03 · Sistema de marca</div>
<div style="grid-row:2/4;background:#fff;border:1px solid #eee;border-radius:3mm;display:flex;flex-direction:column;justify-content:center;padding:8mm"><div class="lbl">Logo principal: el tablero de la chiva</div>{L}
<div style="display:flex;gap:6mm;margin-top:6mm;align-items:center"><div style="width:30mm">{I}</div><div style="width:16mm">{I}</div><div style="width:9mm">{I}</div><div style="color:#777;font-size:9px">Icono: la «C» pintada con sombra, entre franjas.</div></div></div>
<div style="background:#e4202a;border-radius:3mm;padding:5mm;color:#fffaf0"><div class="lbl" style="color:#fff">Versión a una tinta</div><div class="coh" style="font-size:52px">La Consentida</div></div>
<div style="background:#fff;border:1px solid #eee;border-radius:3mm;padding:5mm"><div class="lbl">Reglas</div>
<p>• Franjas siempre en el orden rojo · verde · azul.<br>• La letra pintada (Lobster) solo para el nombre y frases cortas.<br>• Fotos con fondo de color plano, nunca gris.<br>• Rombos como separador, no como fondo de texto.</p></div>
</div></section>'''

    p5 = f'''<section class="pg co"><div class="pad" style="height:100%;display:grid;grid-template-columns:1fr 1fr 1fr;gap:6mm;align-content:start">
<div class="kick" style="grid-column:1/4">04 · En uso</div>
<div><div class="lbl">Post de Instagram · pieza única</div>
<div style="aspect-ratio:1;border-radius:2mm;background:#fffaf0;border:2mm solid #141414;position:relative;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between">
<div class="stripes" style="height:7mm"></div>
<div style="text-align:center;padding:0 4mm"><div class="slab" style="font-size:10px;letter-spacing:.2em">PIEZA ÚNICA · TALLA M</div>
<div class="coh" style="font-size:40px;color:#e4202a;-webkit-text-stroke:1px #141414;margin:1mm 0">Consiéntase</div>
<div style="font-weight:700">Chaqueta Columbia · original · $259.900</div></div>
<div style="display:flex;justify-content:space-between;align-items:end;padding:0 4mm 3mm"><div class="rombo" style="width:24mm;height:5mm"></div><div style="width:11mm">{I}</div></div></div></div>
<div><div class="lbl">Sticker para la caja</div>
<div style="aspect-ratio:1;display:flex;align-items:center;justify-content:center"><div style="width:70mm;height:46mm;background:#fffaf0;border:1.2mm solid #141414;border-radius:4mm;transform:rotate(-6deg);overflow:hidden;box-shadow:2mm 2mm 0 #141414;display:flex;flex-direction:column">
<div class="stripes" style="height:5mm"></div><div style="flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center"><div class="coh" style="font-size:30px;color:#e4202a">¡Llegó cargadita!</div><div class="slab" style="font-size:9px;letter-spacing:.18em">ORIGINAL · LA CONSENTIDA</div></div></div></div></div>
<div><div class="lbl">Etiqueta colgante</div>
<div style="width:52mm;margin:0 auto;background:#fffaf0;border:1mm solid #141414;border-radius:3mm;overflow:hidden;text-align:center">
<div class="stripes" style="height:5mm"></div><div style="padding:4mm 5mm 5mm"><div style="width:4mm;height:4mm;border-radius:50%;border:1px solid #141414;margin:0 auto 3mm"></div><div style="width:22mm;margin:0 auto">{I}</div>
<div style="font-size:9px;margin-top:3mm">Tommy Hilfiger · buzo · L</div><div class="slab" style="font-size:24px;color:#e4202a">$199.900</div><div class="slab" style="font-size:7.5px;letter-spacing:.14em">PIEZA ÚNICA · ORIGINAL</div></div></div></div>
<div style="grid-column:1/4"><div class="lbl">El radar en Discord habla como conductor de chiva</div>
<div class="disc"><div class="r"><div class="av">{I}</div><div><span class="nm">La Consentida</span><span class="bt">APP</span>
<div style="margin-top:1mm">¡Súbase que se va! Esta oferta no espera 🚌</div>
<div class="em"><b>🟢 COMPRAR · Air Jordan 1 Low</b><br>US$55 (antes US$115, −52 %) · tienda oficial · ganancia estimada 35 %</div></div></div></div></div>
</div></section>'''
    return page_doc("La Consentida: propuesta de marca", CO_CSS, [p1, p2, p3, p4, p5]), L, I


# =====================================================================
# 3. HAY — letreros de cartón y marcador de la tienda de barrio
# =====================================================================
H = dict(kraft="#c99a5e", kraft2="#b8864a", ink="#151515", red="#e11d2a", fluo="#ff7a00", lime="#c6ff00", paper="#f5efe3")

KRAFT_FILTER = f'''<filter id="kf" x="0" y="0" width="100%" height="100%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="3" seed="4"/>
<feColorMatrix values="0 0 0 0 .35  0 0 0 0 .22  0 0 0 0 .1  0 0 0 .45 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>'''


def cardboard(points, fid="kf"):
    return (f'<polygon points="{points}" fill="{H["ink"]}" opacity=".25" transform="translate(10 12)"/>'
            f'<polygon points="{points}" fill="{H["kraft"]}"/><polygon points="{points}" fill="{H["kraft"]}" filter="url(#{fid})"/>')


def hay_logo():
    pts = "70,70 260,58 420,74 600,60 780,72 960,62 1010,90 1000,250 1012,420 990,500 800,490 600,504 400,492 200,506 60,494 74,300 58,160"
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 580" role="img" aria-label="Hay">
<defs>{KRAFT_FILTER}</defs>
{cardboard(pts)}
<rect x="40" y="40" width="190" height="56" fill="#f3ecd6" opacity=".85" transform="rotate(-24 135 68)"/>
<rect x="860" y="40" width="190" height="56" fill="#f3ecd6" opacity=".85" transform="rotate(20 955 68)"/>
<text x="500" y="360" font-family="'Permanent Marker'" font-size="300" text-anchor="middle" fill="{H['ink']}" transform="rotate(-4 500 300)">HAY</text>
<path d="M210 400 C340 380 520 392 700 376 S820 372 860 380" stroke="{H['red']}" stroke-width="20" fill="none" stroke-linecap="round" transform="rotate(-4 500 300)"/>
<text x="470" y="466" font-family="'Permanent Marker'" font-size="58" text-anchor="middle" fill="{H['ink']}" transform="rotate(-3 470 466)">originales</text>
<g transform="rotate(12 880 420)"><circle cx="880" cy="420" r="78" fill="{H['lime']}" stroke="{H['ink']}" stroke-width="6"/>
<text x="880" y="410" font-family="'Archivo Black'" font-size="36" text-anchor="middle" fill="{H['ink']}">SÍ</text>
<text x="880" y="450" font-family="'Archivo Black'" font-size="36" text-anchor="middle" fill="{H['ink']}">HAY</text></g>
</svg>'''


def hay_icon():
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Hay icono">
<defs>{KRAFT_FILTER.replace('id="kf"', 'id="kfi"')}</defs>
<rect width="512" height="512" rx="110" fill="{H['kraft']}"/><rect width="512" height="512" rx="110" fill="{H['kraft']}" filter="url(#kfi)"/>
<text x="256" y="318" font-family="'Permanent Marker'" font-size="200" text-anchor="middle" fill="{H['ink']}" transform="rotate(-5 256 280)">HAY</text>
<path d="M92 360 C190 344 300 352 420 336" stroke="{H['red']}" stroke-width="22" fill="none" stroke-linecap="round" transform="rotate(-5 256 280)"/>
</svg>'''


HAY_CSS = r'''
.kraft{background-color:#c99a5e;background-image:url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='300' height='300'><filter id='n'><feTurbulence type='fractalNoise' baseFrequency='.8' numOctaves='3'/><feColorMatrix values='0 0 0 0 .35  0 0 0 0 .22  0 0 0 0 .1  0 0 0 .45 0'/></filter><rect width='300' height='300' filter='url(%23n)'/></svg>")}
.mk{font-family:'Permanent Marker';line-height:1}
.ab{font-family:'Archivo Black'}
.sm{font-family:'Space Mono',monospace}
.sign{background:#f5efe3;border-radius:1mm;box-shadow:1mm 1.5mm 0 #0003;display:flex;align-items:center;justify-content:center;text-align:center}
.tape{position:absolute;width:22mm;height:6mm;background:#f3ecd6d9}
'''


def hay():
    L, I = hay_logo(), hay_icon()
    p1 = f'''<section class="pg" style="background:#f5efe3"><div class="pad" style="height:100%;display:flex;flex-direction:column">
<div style="display:flex;justify-content:space-between" class="kick"><span>Propuesta 03 · Ronda 5</span><span>Letreros de cartón de la tienda de barrio</span></div>
<div style="flex:1;display:flex;align-items:center;justify-content:center"><div style="width:205mm">{L}</div></div>
<div class="mk" style="text-align:center;font-size:22px">Hay Jordan. Hay talla 9. Hay descuento.</div></div></section>'''

    p2 = f'''<section class="pg" style="background:#fff"><div class="pad cols" style="grid-template-columns:1.15fr 1fr;height:100%">
<div><div class="kick" style="color:#e11d2a">01 · Investigación → concepto</div>
<h1 class="mk" style="font-size:64px;margin:3mm 0 4mm">HAY</h1>
<h3>Lo que encontramos</h3>
<p>La <b>rotulación popular</b> colombiana (letras hechas a mano, fuera del canon del diseño académico) tiene su versión más honesta en la puerta de la tienda: un cartón y un marcador. «HAY PAN». «HAY MINUTOS». «SE VENDE HIELO». No promete nada: dice exactamente lo que hay.</p>
<h3 style="margin-top:4mm">Insight</h3>
<p class="lead">La pregunta número uno de quien compra tenis por Instagram es «¿hay en mi talla?». La segunda: «¿sí es original?».</p>
<h3 style="margin-top:4mm">Concepto</h3>
<p><b>HAY</b> responde las dos con una palabra. Es la marca más directa posible, hecha con el material que más manejamos: <b>el cartón de las cajas de tenis</b>. Marcador negro, subrayado rojo y stickers fosforescentes de precio, como en el mercado. Barata de producir, imposible de olvidar.</p>
<h3 style="margin-top:3mm">Así habla</h3>
<p>«Hay Jordan 1. Talla 9.5. Original.» · «Ya no hay» (cuando se agota) · «¿Hay? Sí hay.» · «Hay descuento de verdad».</p></div>
<div style="display:grid;grid-template-columns:1fr 1fr;grid-template-rows:88mm 88mm;gap:3mm" class="">
<div class="kraft" style="position:relative;border-radius:1mm;display:flex;align-items:center;justify-content:center"><span class="mk" style="font-size:40px;transform:rotate(-4deg)">HAY<br>PAN</span></div>
<div class="kraft" style="position:relative;border-radius:1mm;display:flex;align-items:center;justify-content:center"><span class="mk" style="font-size:30px;color:#1d3fbf;transform:rotate(3deg)">SE VENDE<br>HIELO</span></div>
<div style="position:relative;border-radius:1mm;background:#fff;border:1px solid #ddd;display:flex;align-items:center;justify-content:center"><span class="mk" style="font-size:32px;color:#e11d2a;transform:rotate(-2deg)">HAY<br>MINUTOS</span></div>
<div class="kraft" style="position:relative;border-radius:1mm;display:flex;flex-direction:column;align-items:center;justify-content:center"><span class="mk" style="font-size:30px;transform:rotate(-3deg)">HAY<br>TALLA 9</span><span class="ab" style="background:#c6ff00;border-radius:50%;width:16mm;height:16mm;display:flex;align-items:center;justify-content:center;font-size:10px;margin-top:2mm;border:1px solid #151515">ORIGINAL</span></div>
</div></div>
<div class="cred">Letreros recreados por nosotros como referencia (no hay fotos libres buenas de este tema: recomendamos tomar fotos propias en el barrio). Fuente: «La rotulación popular», Universidad Nacional (Dialnet); «La ciudad que se lee a mano», Diario del Sur.</div></section>'''

    pal = "".join(f'<div class="chip" style="background:{c};color:{"#151515" if c in (H["kraft"], H["lime"], H["paper"], H["fluo"]) else "#fff"};border:1px solid #15151522">{n}<br>{c.upper()}</div>' for n, c in (("Cartón", H["kraft"]), ("Marcador", H["ink"]), ("Rojo", H["red"]), ("Naranja fluo", H["fluo"]), ("Lima fluo", H["lime"]), ("Papel", H["paper"])))
    p3 = f'''<section class="pg" style="background:#151515"><div class="pad" style="padding-bottom:10mm"><div class="kick" style="margin-bottom:3mm;color:#c6ff00">02 · Moodboard</div>
<div class="mb">
<div style="grid-column:1/3;grid-row:1/3" class="kraft"><div style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center"><span class="mk" style="font-size:52px;transform:rotate(-5deg)">YA NO<br>HAY</span></div><div class="tape" style="top:2mm;left:4mm;transform:rotate(-20deg)"></div></div>
<div style="grid-column:3/5;grid-row:1/2;background:#f5efe3;display:flex;align-items:center;justify-content:center"><span class="sm" style="font-size:11px;letter-spacing:.1em">TALLA 9 · 9.5 · 10 · 10.5 · M · L</span></div>
<div style="grid-column:5/6;grid-row:1/2;background:#ff7a00;border-radius:50%;display:flex;align-items:center;justify-content:center"><span class="ab" style="font-size:20px">$199</span></div>
<div style="grid-column:6/7;grid-row:1/2;background:#c6ff00;border-radius:50%;display:flex;align-items:center;justify-content:center"><span class="ab" style="font-size:16px">−50%</span></div>
<div style="grid-column:3/5;grid-row:2/4" class="kraft"><div style="position:absolute;inset:0;display:grid;grid-template-columns:1fr 1fr;gap:2mm;padding:4mm">
<div class="sign"><span class="mk" style="font-size:22px">HAY<br>DUNK</span></div><div class="sign"><span class="mk" style="font-size:22px;color:#e11d2a">HAY<br>TOMMY</span></div>
<div class="sign"><span class="mk" style="font-size:22px">HAY<br>SAMBA</span></div><div class="sign"><span class="mk" style="font-size:22px;color:#1d3fbf">HAY<br>CK</span></div></div></div>
<div style="grid-column:5/7;grid-row:2/3;display:grid;grid-template-columns:repeat(3,1fr);gap:1.5mm">{pal}</div>
<div style="grid-column:1/3;grid-row:3/5;background:#f5efe3;padding:4mm"><div class="mk" style="font-size:30px">Permanent Marker</div><div class="ab" style="font-size:20px;margin-top:2mm">ARCHIVO BLACK</div><div class="sm" style="font-size:12px;margin-top:2mm">Space Mono · tallas, precios</div></div>
<div style="grid-column:5/7;grid-row:3/5" class="kraft"><div style="position:absolute;inset:8mm 10mm;background:#151515;border-radius:1mm;display:flex;align-items:center;justify-content:center"><span class="ab" style="color:#f5efe3;font-size:13px;line-height:1.4;text-align:center">honesto · directo · cartón · marcador · fosforescente · de barrio</span></div></div>
<div style="grid-column:3/5;grid-row:4/5;background:#e11d2a;display:flex;align-items:center;justify-content:center"><span class="mk" style="font-size:30px;color:#fff">¿Hay? Sí hay.</span></div>
</div></div>
<div class="cred" style="color:#fff">Moodboard construido con piezas recreadas; complementar con fotos propias de letreros reales del barrio.</div></section>'''

    p4 = f'''<section class="pg" style="background:#f5efe3"><div class="pad" style="height:100%;display:grid;grid-template-columns:1.6fr 1fr;grid-template-rows:auto 1fr 1fr;gap:5mm">
<div class="kick" style="grid-column:1/3;color:#e11d2a">03 · Sistema de marca</div>
<div style="grid-row:2/4;background:#fff;border-radius:3mm;display:flex;flex-direction:column;justify-content:center;padding:8mm"><div class="lbl">Logo principal: el letrero de cartón</div>{L}
<div style="display:flex;gap:6mm;margin-top:4mm;align-items:center"><div style="width:30mm">{I}</div><div style="width:16mm">{I}</div><div style="width:9mm">{I}</div><div style="color:#777;font-size:9px">Icono: «HAY» con el subrayado rojo.</div></div></div>
<div style="background:#151515;border-radius:3mm;padding:5mm;color:#f5efe3"><div class="lbl" style="color:#fff">Sistema infinito</div>
<div class="mk" style="font-size:26px;line-height:1.15">HAY <span style="color:#c6ff00">Jordan</span><br>HAY <span style="color:#ff7a00">talla 9</span><br>YA NO HAY</div></div>
<div style="background:#fff;border-radius:3mm;padding:5mm"><div class="lbl">Reglas</div>
<p>• Siempre escrito a mano: el marcador es la marca (luego, letras dibujadas por una persona real).<br>• Un solo subrayado rojo por pieza.<br>• Stickers fluo solo para precio y descuento.<br>• Fotos de producto sobre cartón real.</p></div>
</div></section>'''

    p5 = f'''<section class="pg kraft"><div class="pad" style="height:100%;display:grid;grid-template-columns:1fr 1fr 1fr;gap:6mm;align-content:start">
<div class="kick" style="grid-column:1/4">04 · En uso</div>
<div><div class="lbl">Post de Instagram · stock</div>
<div style="aspect-ratio:1;border-radius:2mm;background:#f5efe3;position:relative;overflow:hidden;padding:5mm;display:flex;flex-direction:column;justify-content:space-between;box-shadow:1mm 1.5mm 0 #0003">
<div class="tape" style="top:-1mm;left:30%;transform:rotate(-4deg)"></div>
<div class="mk" style="font-size:40px;line-height:1.05;margin-top:4mm">HAY<br>JORDAN 1<br><span style="color:#e11d2a">TALLA 9.5</span></div>
<div style="display:flex;justify-content:space-between;align-items:end"><span class="sm" style="font-size:10px">original · factura a la vista</span>
<span class="ab" style="background:#ff7a00;border-radius:50%;width:20mm;height:20mm;display:flex;align-items:center;justify-content:center;font-size:12px;transform:rotate(10deg);border:1px solid #151515">$389</span></div></div></div>
<div><div class="lbl">Sticker de la caja · agotado</div>
<div style="aspect-ratio:1;display:flex;align-items:center;justify-content:center"><div class="sign" style="width:62mm;height:40mm;transform:rotate(-7deg);position:relative"><div class="tape" style="top:-3mm;left:20mm"></div><span class="mk" style="font-size:40px">YA NO<br><span style="color:#e11d2a">HAY</span></span></div></div></div>
<div><div class="lbl">Etiqueta colgante</div>
<div style="width:52mm;margin:0 auto;background:#f5efe3;border-radius:2mm;padding:5mm;text-align:center;box-shadow:1mm 1.5mm 0 #0003">
<div style="width:4mm;height:4mm;border-radius:50%;border:1px solid #151515;margin:0 auto 3mm"></div><div style="width:24mm;margin:0 auto">{I}</div>
<div class="sm" style="font-size:9px;margin-top:3mm">NIKE DUNK LOW · T. 9</div><div class="mk" style="font-size:30px;color:#e11d2a">$329.900</div><div class="sm" style="font-size:8px">ORIGINAL ✓</div></div></div>
<div style="grid-column:1/4"><div class="lbl">El radar en Discord: una palabra</div>
<div class="disc"><div class="r"><div class="av">{I}</div><div><span class="nm">HAY</span><span class="bt">APP</span>
<div style="margin-top:1mm">HAY. 🟢</div>
<div class="em"><b>🟢 COMPRAR · Air Jordan 1 Low</b><br>US$55 (antes US$115, −52 %) · tienda oficial · ganancia estimada 35 %</div></div></div></div></div>
</div></section>'''
    return page_doc("HAY: propuesta de marca", HAY_CSS, [p1, p2, p3, p4, p5]), L, I


os.makedirs(os.path.join(HERE, "logos"), exist_ok=True)
for slug, fn in (("1-el-exclusivo", exclusivo), ("2-la-consentida", consentida), ("3-hay", hay)):
    html, L, I = fn()
    open(os.path.join(HERE, f"{slug}.html"), "w").write(html)
    open(os.path.join(HERE, "logos", f"{slug}-logo.svg"), "w").write(L)
    open(os.path.join(HERE, "logos", f"{slug}-icono.svg"), "w").write(I)
print("ok")
