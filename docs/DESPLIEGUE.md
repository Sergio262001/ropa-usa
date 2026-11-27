# Plan de despliegue del MVP

Dos negocios, un casillero:
1. **Saldos en tienda:** la mamá escanea en Ross/Burlington con su iPhone; ustedes revisan lo amarillo.
2. **Caza ofertas online:** el radar publica en Discord los descuentos reales de nike.com y adidas.com; ustedes compran y envían al casillero.

El negocio 2 arranca primero (semana 1), porque no necesita la app: solo el radar y Discord. El negocio 1 necesita la app iOS (semanas 2–7). Ambos registran sus compras en **Casillero** (tabla `pedidos`) para controlar los US$200 por paquete y medir la ganancia real de cada negocio.

## Arquitectura

```
 iPhone (mamá)                      Nube                                   Equipo
 ─────────────                      ────                                   ──────
 Foto precio + foto prenda          Supabase (Postgres + fotos)            Discord
 RopaCore: lector, motor,   ──►     escaneos, revisiones, paquetes  ──►    #revisar  (amarillos con fotos)
 catálogo guardado (offline)  ◄──   catálogo Colombia, TRM del día         #caza-ofertas
 SwiftData: cola sin señal                                                 App en modo Equipo:
                                    GitHub Actions cada 6 h:                 Comprar / No
                                    radar → Google Shopping → Discord
```

- **Sin señal en la tienda:** el iPhone decide solo con el catálogo y la TRM descargados en la mañana. Escaneos y fotos quedan en cola y suben al tener señal.
- **Lo amarillo** (PENSARLO o marca desconocida) se sube a Supabase. Un *database webhook* lo publica en `#revisar` de Discord con las dos fotos. Ustedes responden en la app (modo Equipo) y la respuesta le llega a la mamá.
- **El radar** corre en GitHub Actions; no hay que mantener un servidor.

## Fases

| Semana | Entregable | Hecho cuando… |
|---|---|---|
| 0 | Cuentas y datos (ver lista abajo) | Hay tarifa real del casillero, respuesta del agente aduanero y 20 precios reales de Colombia |
| 1 | **Negocio 2 en marcha:** radar en producción | `.github/workflows/radar.yml` corre cada 6 h y publica en `#caza-ofertas`; primera compra online registrada |
| 1–2 | Catálogo real | `fixtures/catalogo_co.json` con medianas reales; se edita desde una hoja compartida |
| 2–5 | **App iOS** (proyecto Xcode con `RopaCore`) | Las pantallas de `preview/` funcionan en un iPhone con cámara real |
| 5–6 | Sincronización Supabase (`supabase/schema.sql`) + `#revisar` en Discord + Casillero compartido | Un amarillo escaneado sin señal aparece en Discord al recuperar señal |
| 6–7 | **TestFlight** a los 3 | La mamá instala desde TestFlight y hace una compra de prueba real |
| 8 | Ajuste con datos reales | Umbrales y costos recalibrados con el primer paquete que llegó a Colombia |

### Detalle app iOS (semanas 2–5)
- Cámara: `DataScannerViewController` (VisionKit) para texto y código de barras en vivo; respaldo con `VNRecognizeTextRequest` sobre la foto.
- Texto → `TagParser.parse` → `QuickScan.run`. Ya están verificados en `ios/RopaCore`.
- Tipo de prenda: sugerencia con `VNClassifyImageRequest`, y la mamá confirma con un toque.
- Almacenamiento local: SwiftData (escaneos, fotos comprimidas a ~200 KB, cola de envío).
- Requisito: un Mac con **Xcode completo** (ahora solo están las Command Line Tools) y un iPhone con iOS 17 o posterior.

### Detalle Supabase (semanas 5–6)
- Tablas: `scans` (precio, marca, talla, UPC, categoría, veredicto, fotos), `reviews` (respuesta del equipo), `packages`, `catalog`, `trm`.
- Seguridad: RLS para que solo los 3 usuarios lean y escriban; inicio de sesión con Apple.
- Fotos en Supabase Storage. Webhook de inserción en `scans` con veredicto amarillo → función → webhook de Discord `#revisar`.

## Cuentas que hay que crear (semana 0)

| Cuenta | Para qué | Quién | Costo aprox. |
|---|---|---|---|
| Servidor de Discord + 2 webhooks | `#caza-ofertas` (negocio 2) y `#revisar` (negocio 1) | — | Gratis |
| SerpApi | Radar (Google Shopping) | — | Gratis ~250 búsquedas/mes (1 corrida/día) · ~USD 75/mes para cada 6 h |
| GitHub (repo privado) | Código + radar programado | — | Gratis (≈120 de 2.000 min/mes) |
| Apple Developer | TestFlight / instalar la app | — | USD 99/año |
| Supabase | Sincronización y fotos | — | Gratis al inicio (se pausa tras 7 días sin uso) · USD 25/mes en Pro |

**Total mensual:** de unos USD 10 (radar 1 vez al día) a unos USD 110 (radar cada 6 h + Supabase Pro), dentro del presupuesto de USD 100–300. Verifiquen los precios al contratar, porque cambian.

## Cómo activar el radar hoy (semana 1)
1. **Discord:** Ajustes del canal `#caza-ofertas` › Integraciones › Webhooks › Nuevo webhook › Copiar URL.
2. **SerpApi:** crear la cuenta y copiar la API key.
3. **Repositorio:** subirlo a GitHub (privado). En *Settings › Secrets and variables › Actions*, crear `SERPAPI_KEY` y `DISCORD_WEBHOOK_URL`.
4. **Primera corrida:** en *Actions › radar › Run workflow*, ejecutarlo a mano.
5. **Prueba local antes:** `cd backend && python3 -m radar.run --from-file ../fixtures/serpapi_ejemplo.json --dry-run`

## Medir cuál negocio rinde más
Cada pedido guarda origen (tienda/online), ganancia estimada y, al venderse, el precio real (`precio_venta_cop`). Después del primer paquete:
- Comparar ganancia real contra estimada por negocio y recalibrar el catálogo y los umbrales.
- Registrar lo que cobró de verdad el casillero y la aduana en `paquetes` y reemplazar los supuestos de `Config`.

## Riesgos
- **Aduana:** decide la rentabilidad. Unos Jordan a mitad de precio dejan 35 % con arancel e IVA, y mucho más si el envío es exento. Hay que confirmar con un agente aduanero antes de la semana 7.
- **Catálogo estimado:** hasta tener precios reales, el semáforo es orientativo.
- **Google Shopping:** algunos títulos no dicen la categoría; esas ofertas se descartan, nunca se adivinan.
- **Páginas oficiales:** Nike y Adidas prohíben el raspado automático. Sus ofertas llegan por Google Shopping (solo las que vende la tienda oficial); afiliados (Rakuten/Impact) cuando haya aprobación.
- **Tallas online:** Google Shopping no dice qué tallas quedan; la alerta pide revisarlas antes de comprar.
- **Envío online:** pedidos de nike.com/adidas.com por debajo de ~US$50 pagan envío; juntar varias prendas en un pedido. Verificar las tarifas reales en `fixtures/tiendas_online.json`.
