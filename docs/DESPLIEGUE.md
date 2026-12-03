# Plan de despliegue del MVP

Dos canales separados, una bodega en **Anna, TX (75409)**:
1. **App Móvil (Saldos en tienda física):** la compradora escanea en Ross/Burlington; **todo candidato** entra a la Bandeja de Aprobación de los 2 admins para fijar precio competitivo bajo tienda oficial CO.
2. **Bot Discord Caza Ofertas (Tenis online):** el scraper sano gratuito escanea rebajas de Nike, Jordan y Adidas en tiendas oficiales, valida el precio en Colombia y publica en Discord únicamente los pares **100% rentables** ($\ge \$120.000$ COP libres por par).

## Arquitectura

```
 iPhone (1 compradora)              Nube                                   2 Admins
 ─────────────────────              ────                                   ────────
 Ross / Burlington                  Supabase (Postgres + fotos)            App en modo Aprobación:
 Foto precio + prenda       ──►     escaneos (todos pendientes),    ──►    Slider % bajo oficial CO,
 RopaCore (offline)         ◄──     revisiones, paquetes Anna TX           comisión vendedor y aprobar
                                    
                                    GitHub Actions cada 6 h:               Discord (#caza-ofertas-tenis):
                                    scraper sano Nike/Adidas + Meli CO ─►  Solo tenis ≥ $120k COP libres
```

## Cómo activar el Bot de Discord hoy (sin pagar APIs)
1. **Discord:** Ajustes del canal `#caza-ofertas-tenis` › Integraciones › Webhooks › Nuevo webhook › Copiar URL.
2. **Configuración:** Ajustar porcentajes, ganancia mínima libre (`min_profit_cop`) o datos de Anna, TX en `fixtures/radar_config.json`.
3. **GitHub Actions:** En *Settings › Secrets and variables › Actions*, crear `DISCORD_WEBHOOK_URL`.
4. **Prueba local antes:** `cd backend && python -m radar.run --from-file ../fixtures/ofertas_tenis_ejemplo.json --dry-run`.
5. **Primera corrida en vivo:** en *Actions › radar › Run workflow*, ejecutarlo manualmente.
