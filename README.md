# Ropa USA – escáner de gangas (MVP)

Dos negocios que terminan en el mismo casillero:

1. **Saldos en tienda (Ross/Burlington):** la mamá toma foto del precio y de la prenda; la app dice COMPRAR / PENSARLO (va al equipo) / NO COMPRAR, sin internet.
2. **Caza ofertas online (nike.com/adidas.com):** el radar avisa en Discord cuando la tienda oficial tiene ≥40 % de descuento real y deja margen; el equipo compra en la web y lo envía al casillero.

Los dos comparten motor de costos (`engine.py` / `RopaCore`), catálogo de precios en Colombia y el control del paquete de US$200.

## Estado
| Pieza | Estado |
|---|---|
| `preview/index.html` – maqueta clicable: vista Mamá (2 fotos → color) y vista Equipo (revisar, promos, paquete, ajustes) | Hecha; mismas fórmulas |
| `fixtures/catalogo_co.json` – precios de referencia en Colombia por marca y prenda, para decidir sin internet | Valores **estimados**: reemplazar por medianas reales |
| `ios/RopaCore` `Catalog` + `QuickScan` – flujo foto precio + foto prenda → COMPRAR / PENSARLO (va al equipo) / otra foto | Verificado con `RopaCoreCheck` |
| `backend/radar` – negocio 2: solo tiendas oficiales (Google Shopping/SerpApi) → descuento ≥40 % y señales de descuento real (precio original, mínimo de 30 días) → margen con envío a casillero y TRM oficial → Discord | Probado con `fixtures/serpapi_ejemplo.json`; falta probar con la API real y el webhook |
| `fixtures/tiendas_online.json` – envío nike.com/adidas.com al casillero y sales tax | Valores a verificar |
| `supabase/schema.sql` – escaneos, revisiones, pedidos de ambos negocios, paquetes | Escrito, sin probar en una instancia real |
| `.github/workflows/radar.yml` – radar cada 6 h sin servidor | Listo para activar (ver `docs/DESPLIEGUE.md`) |
| `backend/app/engine.py` – costo puesto (peso volumétrico, colchón TRM, modo aduana), 3 escenarios, semáforo, mediana, control USD 200 | Pruebas pasan (`cd backend && python3 -m unittest discover -s tests`) |
| `backend/app/main.py` – FastAPI (`/evaluate`, `/package`, `/health`) | Escrito, sin ejecutar (falta `pip install -r requirements.txt`) |
| `ios/RopaCore` – mismo motor + lector de etiquetas (precio vs. compare at, UPC con dígito de control, talla, marca) | Verificado: `cd ios/RopaCore && swift run RopaCoreCheck ../../fixtures/casos.json` |
| `fixtures/casos.json` – casos que Python y Swift deben resolver igual | En uso por ambos |
| App SwiftUI, cámara, Vision/Live Text, almacenamiento local, sync, Supabase | Pendiente (este equipo solo tiene Command Line Tools, no Xcode) |
| Comparador colombiano (Mercado Libre, Dafiti, Falabella) | Pendiente, después del MVP móvil |

## Supuestos provisionales (en `Config`)
Sales tax 7 %, flete USD 6/lb sobre max(peso real, volumétrico ÷166), seguro 2 %, colchón TRM +1.5 %, arancel 15 %, IVA 19 % (modo `exento` solo si se confirma), comisión 12 %, pasarela 3.5 %, retención 1.5 %, reserva 3 %, envío nacional $12.000 COP.
Margen = ganancia / costo puesto. Verde ≥ 20 %, amarillo 15–20 %, rojo < 15 %. Se baja de COMPRAR a PENSARLO si el escenario conservador pierde dinero o hay menos de 3 precios comparables.
**Ninguno está validado.** Arancel, IVA y el tratamiento de USD 200 los debe confirmar un agente aduanero o contador antes de usar el cálculo.

El PDF propone verde desde 35 %; se mantiene 20 % del documento consolidado, ajustable en `Config`.

## Radar de promos
```
cd backend
python3 -m radar.run --from-file ../fixtures/serpapi_ejemplo.json --dry-run   # prueba sin internet
SERPAPI_KEY=... DISCORD_WEBHOOK_URL=... python3 -m radar.run   # real; TRM oficial automática
```
Seis búsquedas por corrida (≈6 créditos de SerpApi). Cada 6 h ≈ 720 búsquedas al mes. Guarda historial en `radar.db` para detectar caídas frente al promedio de 30 días y no repite alertas (solo si baja otro 5 % o pasan 7 días).

## Fuera de alcance a propósito
Proxies residenciales, Playwright Stealth, falsear huellas del navegador y buscar cupones "acumulados por error" (nivel 3 del PDF): evaden controles de las tiendas y van contra sus términos. El radar online se hará solo con APIs oficiales y afiliados.

## Pendientes para afinar
Costo real por libra y casillero, valor promedio de venta, modelo de iPhone/iOS, marcas frecuentes, tiendas locales a consultar, quién aprueba lo fiscal y canal de revisión.

## Despliegue
Ver [docs/DESPLIEGUE.md](docs/DESPLIEGUE.md).

## Siguiente paso
Crear el proyecto SwiftUI en Xcode que importe `ios/RopaCore`: pantalla de cámara, OCR de etiqueta (precio, marca, talla, UPC), corrección manual y semáforo.
