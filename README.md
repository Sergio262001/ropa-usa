# Ropa USA – Escáner de Tiendas y Bot Caza Ofertas (MVP)

Dos canales separados que consolidan mercancía en la misma bodega en **Anna, TX (75409)** antes de viajar a Colombia:

1. **App Móvil (1 compradora + 2 admins) — Saldos en tienda física (Ross / Burlington):**
   - La compradora toma foto del precio y de la prenda.
   - **Todo candidato** entra a la **Bandeja de Aprobación del Equipo**, donde los 2 admins ven el precio oficial en Colombia (buscado automáticamente), ajustan el % competitivo por debajo de la tienda oficial en la **Banda de Precio Rentable**, revisan embalaje + comisión del vendedor + ganancia libre, y aprueban o rechazan la compra.
2. **Bot de Discord Configurable — Caza Ofertas de Tenis (`nike.com` / `adidas.com` oficiales):**
   - Para no saturar la bandeja de la app, las ofertas online llegan únicamente a un canal de **Discord**.
   - Funciona con un **scraper sano y gratuito** (sin pagar APIs como SerpApi) que escanea descuentos reales en tenis **Nike, Jordan y Adidas** en tiendas oficiales, consulta el precio oficial del modelo en Colombia y filtra estrictamente los pares **100% rentables** (por defecto $\ge 35\%$ OFF en EE. UU. y $\ge \$120.000$ COP libres por par después de envío a Anna TX, envío a Colombia, embalaje y ganancia del vendedor).
   - Si los admins compran un par visto en Discord, lo suman manualmente en la App desde **Anna TX → `+ Registrar tenis comprado en Discord`** para controlar el tope de US\$200 por paquete.

## Estado actual de las piezas
| Pieza | Estado |
|---|---|
| `backend/app/engine.py` & `ios/RopaCore/Engine.swift` | Actualizados: tramos separados (Anna TX 8.25% vs Colombia), embalaje (\$5.000 COP), ganancia del vendedor (% o fija), modo venta directa sin marketplace y banda competitiva `price_band()` |
| `backend/app/colombia_market.py` | Nuevo: buscador sano y gratuito en MercadoLibre Colombia (`api.mercadolibre.com/sites/MCO/search`) con caché SQLite 24h y respaldo en `modelos_oficiales_co` de `fixtures/catalogo_co.json` |
| `backend/radar/official_scrapers.py` | Nuevo: scraper sano sin APIs de pago para rebajas de tenis en `nike.com` y `adidas.com` (con pausas y deduplicación) |
| `fixtures/radar_config.json` | Nuevo: configuración del Bot de Discord (filtros $\ge 35\%$ OFF, $\ge \$120.000$ COP libres, Bodega Anna TX, embalaje, comisión vendedor) |
| `backend/radar/evaluate.py`, `notify.py`, `run.py` | Actualizados: filtro 100% rentable y tarjeta Discord completa con foto grande, link directo, SKU, precio puesto en Anna TX, precio puesto en Colombia, Oficial CO vs Nuestro precio y ganancia libre + vendedor |
| `backend/app/main.py` | Actualizado: `/evaluate` (con banda de precios y búsqueda automática CO), `/market-price`, `/package`, `/health` |
| `supabase/schema.sql` | Actualizado: Bandeja de Aprobación unificada (`estado_aprobacion`), precio oficial CO, comisión vendedor, embalaje y bodega Anna TX |
| `preview/index.html` | Refactorizada: App Compradora, Bandeja de Aprobación con slider bajo tienda oficial, Paquete Anna TX y simulador separado del Bot Discord |
| `.github/workflows/radar.yml` | Actualizado para correr el scraper sano gratuito cada 6 h sin requerir `SERPAPI_KEY` |
| App SwiftUI (Xcode) | Pendiente compilar en Mac importando `ios/RopaCore` (cámara VisionKit + SwiftData + Supabase) |

## Supuestos provisionales Etapa 1 (en `Config` y `fixtures/radar_config.json`)
- **Bodega EE. UU.:** Anna, TX (75409) · Sales tax `8.25%` · Envío tienda→Anna TX según tienda (`nike.com` / `adidas.com` gratis $\ge$ US\$50, si no US\$7).
- **Importación a Colombia:** Flete US\$6/lb sobre `max(peso real, volumétrico ÷166)`, seguro `2%`, colchón TRM `+1.5%`, arancel `15%`, IVA `19%` (modo `exento` solo si un agente aduanero lo confirma).
- **Venta directa en Colombia (sin Marketplace):** Embalaje `\$5.000 COP`, ganancia del vendedor `10%` sobre precio final (o monto fijo configurable), envío nacional `\$12.000 COP`. Gastos de marketplace (`12%` plataforma, `3.5%` pasarela, etc.) desactivados por defecto hasta que exista marketplace.
- **Filtro Bot Discord Tenis:** Descuento en EE. UU. $\ge 35\%$, precio nuestro `-20%` por debajo de tienda oficial en Colombia y ganancia neta libre $\ge \$120.000\text{ COP}$ por par.

## Radar de tenis (Bot Discord)
```bash
cd backend
python -m unittest discover -s tests
python -m radar.run --from-file ../fixtures/ofertas_tenis_ejemplo.json --dry-run
DISCORD_WEBHOOK_URL=... python -m radar.run
```

## Fuera de alcance a propósito
Proxies residenciales, Playwright Stealth, falsear huellas del navegador y bots de checkout automático: la compra final siempre la ejecutan manualmente la compradora en tienda o los admins en la web oficial tras validar los números.
