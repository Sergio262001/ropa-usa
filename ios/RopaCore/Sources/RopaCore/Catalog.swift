import Foundation

/// Precios de referencia en Colombia para decidir SIN internet (fixtures/catalogo_co.json,
/// se descarga cuando hay señal y se guarda en el teléfono).
public struct Catalog: Decodable, Sendable {
    public struct Category: Decodable, Sendable {
        public let peso_lb: Double
        public let caja_in: [Double]?
    }
    public let actualizado: String
    public let categorias: [String: Category]
    public let precios: [String: [String: Double]]
    public let modelos_oficiales_co: [String: [String: Double]]?
    public let n_por_defecto: Int

    public static func load(_ data: Data) throws -> Catalog { try JSONDecoder().decode(Catalog.self, from: data) }

    public var brands: [String] { precios.keys.sorted() }

    /// Categorías con precio para esa marca (lo que la compradora elige con un toque).
    public func categories(for brand: String) -> [String] { (precios[brand] ?? [:]).keys.sorted() }

    /// Busca primero el modelo oficial exacto en Colombia y luego la referencia base por categoría.
    public func officialPrice(brand: String, category: String, title: String? = nil) -> Double? {
        if let title, let models = modelos_oficiales_co?[brand] {
            let low = title.lowercased()
            for key in models.keys.sorted(by: { $0.count > $1.count }) {
                if low.contains(key.lowercased()), let p = models[key] {
                    return p
                }
            }
        }
        return precios[brand]?[category]
    }

    /// Arma el ítem listo para `Engine.evaluate` usando precio oficial CO y descuento competitivo.
    public func item(brand: String, category: String, priceUSD: Double, trm: Double,
                     title: String? = nil, discountVsOfficial: Double? = nil,
                     config: Config = Config()) -> Item? {
        guard let official = officialPrice(brand: brand, category: category, title: title),
              let c = categorias[category] else { return nil }
        let disc = discountVsOfficial ?? config.defaultDiscountVsOfficial
        return Item(priceUSD: priceUSD, weightLb: c.peso_lb, trm: trm, salePriceCOP: 0,
                    comparables: n_por_defecto, dimsIn: c.caja_in,
                    officialPriceCOP: official, discountVsOfficial: disc)
    }

    public func priceBand(brand: String, category: String, priceUSD: Double, trm: Double,
                          title: String? = nil, config: Config = Config()) -> PriceBand? {
        guard let it = item(brand: brand, category: category, priceUSD: priceUSD, trm: trm,
                            title: title, config: config) else { return nil }
        return Engine.priceBand(it, config)
    }
}

/// Flujo de la compradora en tienda física: foto de etiqueta + foto de prenda → pre-cálculo y envío al equipo.
public enum QuickScan {
    public enum Outcome: Sendable {
        case decided(Evaluation, sendToTeam: Bool)  // Todo candidato físico pasa a Bandeja de Aprobación
        case needPricePhoto                          // no se leyó el precio
        case needCategory(brand: String?)            // falta saber qué prenda es
        case unknownBrand(String?)                   // sin referencia local: lo decide el equipo
    }

    public static func run(tag: TagReading, category: String?, catalog: Catalog, trm: Double,
                           title: String? = nil, config: Config = Config()) -> Outcome {
        guard let price = tag.priceUSD else { return .needPricePhoto }
        guard let category else { return .needCategory(brand: tag.brand) }
        guard let brand = tag.brand,
              let item = catalog.item(brand: brand, category: category, priceUSD: price, trm: trm,
                                      title: title, config: config),
              let ev = Engine.evaluate(item, config) else { return .unknownBrand(tag.brand) }
        return .decided(ev, sendToTeam: true)
    }
}
