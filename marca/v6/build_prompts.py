"""PDF de briefs + prompts para ChatGPT (imágenes). Uso: python3 build_prompts.py → prompts-chatgpt.html"""
import html, os

HERE = os.path.dirname(os.path.abspath(__file__))

REGLA = "Sin logos de marcas reales (nada de Nike, Adidas, Jordan). Sin morado ni fucsia."

DIRS = [
    dict(
        key="A", name="TERAPIA", font="Bungee", bg="#0b0b0b", fg="#ffd400", acc="#e3261b",
        idea="En la champeta, «la terapia» es el momento más fuerte del baile en el picó. Y comprarse algo bueno también es terapia. La tienda es un picó y cada drop suena a todo volumen.",
        insight="Quien compra tenis originales a buen precio quiere tener el par que nadie más tiene, como el picó que suena el disco que nadie más tiene.",
        colors=[("Negro", "#0B0B0B"), ("Amarillo picó", "#FFD400"), ("Rojo fuego", "#E3261B"), ("Verde champeta", "#00A651"), ("Cromo", "#C9CED6")],
        recurso="Letras cromadas con contorno grueso + llamas y rayos + el cono del parlante.",
        voz="«Hoy hay terapia» · «Terapia: originales a buen precio» · «Súbale el volumen a sus pies».",
        prompts=[
            ("Logo", "Diseña el logo de una tienda de tenis y ropa original llamada «TERAPIA». Estilo de las letras pintadas a mano de los picós (sistemas de sonido) de Barranquilla y Cartagena: letras gruesas en 3D, cromadas, con contorno negro grueso y sombra roja, con pequeñas llamas. Colores: amarillo, rojo y verde sobre fondo negro, acabado de esmalte brillante. Logo centrado, limpio, fondo plano. " + REGLA),
            ("Logo tipo sello", "Crea una versión circular tipo sello del logo «TERAPIA»: un cono de parlante en el centro y alrededor el texto «ORIGINALES · HOY HAY TERAPIA». Estilo pintura de picó colombiano, cromado, rojo, amarillo y verde sobre negro. Que también funcione en una sola tinta. " + REGLA),
            ("Icono de la app", "Crea un icono de app cuadrado con esquinas redondeadas: fondo negro, un cono de parlante cromado y en el centro una letra «T» gruesa con degradado de amarillo a rojo. Estilo picó colombiano, simple y legible en tamaño pequeño. Solo la letra T, sin más texto. " + REGLA),
            ("Moodboard", "Haz un moodboard en cuadrícula, formato horizontal, sobre la cultura de los picós del Caribe colombiano: paredes de parlantes pintadas a mano, letras cromadas, llamas, afiches de fiestas de champeta y tenis blancos sobre piso negro brillante. Paleta rojo, amarillo, verde y negro, fotos con flash y alto contraste, estilo editorial. " + REGLA),
            ("Post de Instagram", "Diseña un post cuadrado de Instagram que anuncie un lanzamiento: título grande «¡HOY HAY TERAPIA!» en letras cromadas 3D estilo picó, un par de tenis blancos sin logos sobre piso negro brillante, rayos rojos y amarillos detrás, y un texto pequeño «Talla 9.5 · Original». Alto contraste. " + REGLA),
            ("Caja y sticker", "Foto de producto: una caja de zapatos negra lisa con un sticker redondo amarillo que dice «TERAPIA» en letras rojas cromadas, sobre piso de concreto, con luz de flash, ambiente de tienda streetwear caribeña. Formato vertical. " + REGLA),
            ("Tienda / pop-up", "Foto de una pequeña tienda pop-up de tenis en Barranquilla decorada como un picó pintado a mano: letrero cromado «TERAPIA», una pared de parlantes usada como estantería con tenis exhibidos, de noche, con luces rojas y amarillas. Estilo foto documental, formato horizontal. " + REGLA),
        ],
    ),
    dict(
        key="B", name="La Chiva", font="Lobster", bg="#ffcf00", fg="#e4202a", acc="#1f4fd8",
        idea="Doble sentido: la chiva es el bus pintado a mano, y en Colombia «tener la chiva» es tener la primicia, lo que nadie más tiene. Eso es el negocio: llegar primero a la oferta.",
        insight="En los saldos y las ofertas gana el que llega primero: casi todo es una talla, un color, una sola vez. Como las chivas, no hay dos iguales.",
        colors=[("Amarillo chiva", "#FFCF00"), ("Rojo", "#E4202A"), ("Verde", "#0A9A4A"), ("Azul", "#1F4FD8"), ("Hueso", "#FFFAF0")],
        recurso="Franjas rojo-verde-azul + rombos + letra pintada a mano con sombra negra.",
        voz="«La Chiva: primero que nadie» · «Tenemos la chiva» · «¡Súbase que se va!» · «Pieza única».",
        prompts=[
            ("Logo", "Diseña el logo de una tienda de ropa y tenis llamada «La Chiva», con el estilo de las letras pintadas a mano en las chivas (buses escalera) de Colombia: letra cursiva roja con contorno blanco y sombra negra, sobre un tablero amarillo con franjas roja, verde y azul y pequeños rombos de adorno. Estilo de rotulista, nítido y centrado, fondo plano. " + REGLA),
            ("Icono de la app", "Crea un icono de app cuadrado con esquinas redondeadas: fondo amarillo con franjas roja, verde y azul arriba y abajo, y en el centro una letra «Ch» cursiva grande, roja, con contorno blanco y sombra negra, estilo chiva colombiana. Simple y legible en tamaño pequeño. " + REGLA),
            ("Patrón", "Crea un patrón repetible inspirado en la pintura de las chivas colombianas: rombos, franjas y florecitas en rojo, amarillo, verde y azul sobre fondo crema. Estilo vectorial plano, arte popular, simétrico. Sirve para bolsas y papel de seda. " + REGLA),
            ("Moodboard", "Haz un moodboard en cuadrícula, formato horizontal: chivas colombianas, tableros de madera pintados a mano, franjas y rombos, letras de rotulista, pueblos de montaña coloridos, y ropa y tenis exhibidos en estantes de madera de colores. Luz cálida de día, estilo editorial. " + REGLA),
            ("Post de Instagram", "Diseña un post cuadrado de Instagram: fondo crema con franjas roja, verde y azul arriba, el texto «¡Tenemos la chiva!» pintado a mano en cursiva roja con sombra, una chaqueta doblada sin logos, y un texto pequeño «Talla M · Original». Estilo de rótulo de chiva colombiana, composición limpia. " + REGLA),
            ("Bolsa", "Foto de una bolsa de compras de papel kraft con una etiqueta amarilla que dice «La Chiva» en cursiva roja pintada a mano y franjas roja, verde y azul, sostenida por una persona en una calle colorida de un pueblo colombiano, luz natural, formato vertical. " + REGLA),
        ],
    ),
    dict(
        key="C", name="LA CUADRA", font="Archivo Black", bg="#0b4fa8", fg="#ffffff", acc="#ffc928",
        idea="«La cuadra» es tu barrio, tu gente. La tienda es el lugar de la cuadra donde se consigue lo original.",
        insight="La gente confía en el de la cuadra que siempre consigue las cosas: la marca es ese lugar fijo y conocido.",
        colors=[("Azul placa", "#0B4FA8"), ("Blanco", "#FFFFFF"), ("Amarillo", "#FFC928"), ("Rojo", "#D92B2B"), ("Negro", "#111111")],
        recurso="La placa de calle (marco blanco con remaches) como contenedor de todo: títulos, precios y tallas.",
        voz="«Lo original llegó a la cuadra» · «Toda la cuadra lo quiere» · «Cra. Original # 1».",
        prompts=[
            ("Logo", "Diseña el logo de una tienda de tenis y ropa llamada «LA CUADRA», con forma de placa de nomenclatura de calle colombiana: placa azul esmaltada con borde blanco y remaches, las palabras «LA CUADRA» en letras blancas gruesas y condensadas, y un círculo amarillo con una flecha roja. Logo limpio, plano y centrado. " + REGLA),
            ("Icono de la app", "Crea un icono de app cuadrado con esquinas redondeadas, como una placa de calle azul esmaltada con borde blanco interior y remaches, con un círculo amarillo y las letras «LC» grandes en rojo. Simple, plano y legible en tamaño pequeño. " + REGLA),
            ("Moodboard", "Haz un moodboard en cuadrícula, formato horizontal: esquinas de barrios colombianos, placas de calle esmaltadas, tiendas de esquina, letreros pintados a mano, tenis sobre un andén y jóvenes en la esquina. Paleta azul, amarillo y rojo, estilo foto documental y editorial. " + REGLA),
            ("Post de Instagram", "Diseña un post cuadrado de Instagram con forma de placa de calle azul esmaltada: texto «LLEGÓ A LA CUADRA» en letras blancas gruesas, debajo un par de tenis blancos sin logos y una etiqueta de precio amarilla «$329.900». Diseño plano y limpio. " + REGLA),
            ("Caja y sticker", "Foto de una caja de zapatos blanca lisa con un sticker azul estilo placa de calle con remaches que dice «LA CUADRA», sobre un andén junto a una placa de calle real, con luz de flash, formato vertical. " + REGLA),
        ],
    ),
]

TIPS = [
    "Pega un prompt a la vez en ChatGPT y pídele <b>«dame 2 versiones más»</b> si no te convence.",
    "Para corregir, háblale normal: <b>«igual pero con letras más gruesas»</b>, <b>«quita las llamas»</b>, <b>«más rojo, menos amarillo»</b>.",
    "Si escribe mal una letra, dile: <b>«el texto debe decir exactamente: LA CHIVA»</b>.",
    "Para el logo pide al final <b>«fondo transparente»</b> o <b>«sobre fondo blanco»</b>.",
    "Guarda las mejores y mándamelas aquí con una frase de qué te gusta. Yo las convierto en el sistema final (vector, paleta, reglas, PDF).",
]


def esc(s):
    return html.escape(s)


def dir_pages(d):
    sw = "".join(f'<div class="sw"><div class="c" style="background:{h}"></div><b>{n}</b><span>{h}</span></div>' for n, h in d["colors"])
    head = f'''<section class="pg">
<div class="band" style="background:{d["bg"]};color:{d["fg"]}"><div class="k">Dirección {d["key"]}</div><div class="t" style="font-family:'{d["font"]}'">{esc(d["name"])}</div></div>
<div class="pad">
<div class="grid2"><div><h3>La idea</h3><p class="big">{esc(d["idea"])}</p><h3>Insight</h3><p>{esc(d["insight"])}</p></div>
<div><h3>Lo que se repite en todo</h3><p>{esc(d["recurso"])}</p><h3>Cómo habla</h3><p>{esc(d["voz"])}</p></div></div>
<h3>Paleta</h3><div class="sws">{sw}</div>
<h3 style="margin-top:6mm">Prompts para ChatGPT</h3>'''
    boxes = "".join(f'<div class="pr"><div class="pl" style="background:{d["acc"]};color:{"#111" if d["acc"] in ("#ffd400", "#ffc928") else "#fff"}">{i}. {esc(t)}</div><div class="pt">{esc(p)}</div></div>' for i, (t, p) in enumerate(d["prompts"], 1))
    return head + boxes + "</div></section>"


CSS = '''
@page{size:A4;margin:0}
*{box-sizing:border-box;margin:0;padding:0}
html{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-family:Inter,"Helvetica Neue",sans-serif;font-size:10.5px;line-height:1.45;color:#141414}
.pg{width:210mm;min-height:297mm;page-break-after:always}
.band{padding:12mm 14mm 9mm}
.band .k{font-size:9px;letter-spacing:.22em;text-transform:uppercase;font-weight:700;opacity:.8}
.band .t{font-size:40px;line-height:1.05;margin-top:2mm}
.pad{padding:7mm 14mm 10mm}
h3{font-size:8.5px;letter-spacing:.2em;text-transform:uppercase;color:#777;margin:4mm 0 1.5mm}
.big{font-size:14px;font-weight:700;line-height:1.3}
.grid2{display:grid;grid-template-columns:1fr 1fr;gap:8mm}
.sws{display:flex;gap:3mm}.sw{flex:1;font-size:9px}.sw .c{height:12mm;border-radius:2mm;border:1px solid #0002;margin-bottom:1mm}.sw span{display:block;color:#777;font-family:"Space Mono",monospace}
.pr{border:1px solid #ddd;border-radius:2.5mm;margin-bottom:3mm;overflow:hidden;break-inside:avoid}
.pl{font-weight:800;font-size:10px;padding:1.5mm 3mm}
.pt{padding:2.5mm 3mm;font-family:"Space Mono",monospace;font-size:9.2px;line-height:1.5;background:#fafafa}
.cover{background:#0b0b0b;color:#fff;height:297mm;padding:18mm 16mm;display:flex;flex-direction:column}
.cover h1{font-family:Bungee;font-size:44px;line-height:1;color:#ffd400}
.cover .sub{font-size:14px;margin-top:5mm;max-width:150mm;color:#ddd}
.row3{display:grid;grid-template-columns:repeat(3,1fr);gap:4mm;margin-top:10mm}
.row3 div{border-radius:3mm;padding:5mm;min-height:40mm;display:flex;flex-direction:column;justify-content:flex-end}
.row3 b{font-size:20px;line-height:1.05}
.tips{margin-top:auto;background:#1c1c1c;border-radius:3mm;padding:6mm}
.tips li{margin:0 0 2mm 4mm;font-size:11px;color:#ddd}
.tips h3{color:#ffd400}
'''

ALT = """<section class="pg"><div class="band" style="background:#141414;color:#fff"><div class="k">Anexo</div><div class="t" style="font-family:Bungee">OTROS NOMBRES</div></div>
<div class="pad">
<h3>Picó (dirección A)</h3><p><b>Terapia</b> ⭐: la terapia de la champeta y la «terapia de compras». · <b>El Rey del Par</b>: juega con nombres de picós como El Rey de Rocha. · <b>Mastodonte</b>: nombre real de picó, suena a «gigante».</p>
<h3>Chiva (dirección B)</h3><p><b>La Chiva</b> ⭐: el bus pintado + «tener la chiva» (la primicia). · <b>Escalera</b>: de «bus escalera», sugiere subir de nivel; más sobria.</p>
<h3>Barrio (dirección C)</h3><p><b>La Cuadra</b> ⭐: tu barrio, tu gente. · <b>El de la Esquina</b>: el que siempre consigue las cosas. · <b>Esquina 90</b>: la versión anterior.</p>
<h3>Recomendación</h3><p class="big">La Chiva: el doble sentido más fuerte, 100 % colombiano y fácil de entender. Segunda opción: Terapia.</p>
<h3>Antes de decidir</h3><p>Ninguno está verificado. «Terapia» y «La Chiva» son palabras comunes: probablemente ya existan negocios con esos nombres. Revisar en sipi.sic.gov.co (registro de marcas), Instagram y dominios .co / .com antes de enamorarse.</p>
</div></section>"""


def build():
    cover = f'''<section class="pg cover">
<div style="font-size:9px;letter-spacing:.22em;text-transform:uppercase;opacity:.7">Marca · briefs y prompts</div>
<h1 style="margin-top:8mm">TRES DIRECCIONES<br>PARA CHATGPT</h1>
<p class="sub">Nombres nuevos, más claros y con doble sentido. Rescatamos de la propuesta del picó lo que funcionó: una línea gráfica sólida, donde logo, post, sticker y etiqueta se ven del mismo conjunto. Quitamos morados y fucsias, y descartamos HAY. Aquí van tres direcciones con su idea, su paleta y prompts listos para copiar y pegar en ChatGPT.</p>
<div class="row3">
<div style="background:#0b0b0b;border:1.5px solid #ffd400;color:#ffd400"><span style="font-size:9px;opacity:.8">A</span><b style="font-family:Bungee">TERAPIA</b><span style="font-size:9px;color:#ddd;margin-top:1mm">Picó y champeta · rojo, amarillo, verde</span></div>
<div style="background:#ffcf00;color:#e4202a"><span style="font-size:9px;color:#141414">B</span><b style="font-family:Lobster;font-size:26px">La Chiva</b><span style="font-size:9px;color:#141414;margin-top:1mm">Bus pintado + «tener la chiva» ⭐</span></div>
<div style="background:#0b4fa8;color:#fff"><span style="font-size:9px;opacity:.8">C</span><b style="font-family:'Archivo Black'">LA CUADRA</b><span style="font-size:9px;margin-top:1mm;opacity:.85">Placa de calle · barrio</span></div>
</div>
<div class="tips"><h3>Cómo usarlo en ChatGPT</h3><ul>{"".join(f"<li>{t}</li>" for t in TIPS)}</ul>
<p style="font-size:9.5px;color:#999;margin-top:2mm">Lo que salga de ChatGPT es dirección, no arte final: el logo elegido se redibuja en vector para poder imprimirlo. Nombres sin verificar en la SIC, Instagram ni dominio.</p></div>
</section>'''
    doc = f'''<!doctype html><html lang="es"><meta charset="utf-8"><title>Briefs y prompts para ChatGPT</title>
<link rel="stylesheet" href="../v5/fonts.css"><style>{CSS}</style><body>{cover}{"".join(dir_pages(d) for d in DIRS)}{ALT}</body></html>'''
    open(os.path.join(HERE, "prompts-chatgpt.html"), "w").write(doc.replace('href="../v5/fonts.css"', 'href="../v5/fonts.css"'))


build()
print("ok")
