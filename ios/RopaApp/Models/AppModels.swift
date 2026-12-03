import Foundation

struct PriceBandDTO: Codable, Equatable {
    let landed_cost_cop: Double
    let break_even_price_cop: Double
    let min_viable_price_cop: Double
    let min_profit_target_price_cop: Double
    let suggested_sale_price_cop: Double
    let official_store_price_cop: Double?
    let suggested_discount_vs_official: Double?
    let max_discount_viable: Double?
}

struct ScanDTO: Codable, Identifiable, Equatable {
    let id: String
    let creado_en: String
    let tienda: String
    let marca: String?
    let categoria: String?
    let modelo: String?
    let talla: String?
    let upc: String?
    let ross_sku: String?
    let style_code: String?
    let is_clearance: Bool?
    let precio_usd: Double
    let compare_at_usd: Double?
    let weight_lb: Double
    let trm: Double
    let veredicto: String
    let estado_aprobacion: String
    let precio_oficial_co_cop: Double?
    let descuento_vs_oficial: Double?
    let precio_venta_aprobado_cop: Double?
    let embalaje_cop: Double
    let comision_vendedor_cop: Double?
    let ganancia_neta_cop: Double?
    let margen: Double?
    let anna_tx_usd: Double?
    let landed_cost_cop: Double?
    let market_source: String?
    let foto_etiqueta_url: String?
    let foto_prenda_url: String?
    let google_shopping_url: String?
    let google_images_url: String?
    let mercadolibre_url: String?
    let analysis_mode: String?
    let nota_equipo: String?
    let price_band: PriceBandDTO?
}

struct ScanCreatePayload: Codable {
    let id: String
    let tienda: String
    let marca: String?
    let categoria: String
    let modelo: String?
    let talla: String?
    let upc: String?
    let ross_sku: String?
    let style_code: String?
    let is_clearance: Bool
    let precio_usd: Double
    let compare_at_usd: Double?
    let trm: Double
    let live_market: Bool
}

struct ScanReviewPayload: Codable {
    let decision: String
    let official_price_cop: Double?
    let discount_vs_official: Double?
    let approved_sale_price_cop: Double?
    let nota_equipo: String?
}

struct ScansResponse: Codable {
    let scans: [ScanDTO]
}

struct PackageDTO: Codable, Equatable {
    let id: Int
    let ciudad_origen: String
    let codigo_postal: String
    let estado: String
    let creado_en: String
}

struct OrderDTO: Codable, Identifiable, Equatable {
    let id: String
    let origen: String
    let escaneo_id: String?
    let oferta_url: String?
    let sku: String?
    let tienda: String
    let marca: String
    let modelo: String?
    let categoria: String?
    let talla: String?
    let precio_usd: Double
    let envio_eeuu_usd: Double
    let precio_oficial_co_cop: Double?
    let precio_venta_objetivo_cop: Double?
    let embalaje_cop: Double
    let comision_vendedor_cop: Double?
    let ganancia_estimada_cop: Double?
    let estado: String
}

struct PackageStatusDTO: Codable, Equatable {
    let total_usd: Double
    let restante_usd: Double
    let nivel: String
    let mensaje: String
}

struct CurrentPackageResponse: Codable {
    let package: PackageDTO
    let orders: [OrderDTO]
    let package_status: PackageStatusDTO
}

struct OrderCreatePayload: Codable {
    let origen: String
    let escaneo_id: String?
    let oferta_url: String?
    let sku: String?
    let tienda: String
    let marca: String
    let modelo: String?
    let categoria: String
    let talla: String?
    let precio_usd: Double
    let envio_eeuu_usd: Double
    let precio_oficial_co_cop: Double?
    let precio_venta_objetivo_cop: Double?
    let trm: Double
}
