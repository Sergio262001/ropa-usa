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
    public let n_por_defecto: Int

    public static func load(_ data: Data) throws -> Catalog { try JSONDecoder().decode(Catalog.self, from: data) }

    public var brands: [String] { precios.keys.sorted() }

    /// Categorías con precio para esa marca (lo que la mamá elige con un toque).
    public func categories(for brand: String) -> [String] { (precios[brand] ?? [:]).keys.sorted() }

    /// Arma el ítem listo para `Engine.evaluate`. nil si no hay referencia.
    public func item(brand: String, category: String, priceUSD: Double, trm: Double) -> Item? {
        guard let sale = precios[brand]?[category], let c = categorias[category] else { return nil }
        return Item(priceUSD: priceUSD, weightLb: c.peso_lb, trm: trm, salePriceCOP: sale,
                    comparables: n_por_defecto, dimsIn: c.caja_in)
    }
}

/// Flujo de la mamá: foto de etiqueta + foto de prenda → semáforo.
public enum QuickScan {
    public enum Outcome: Sendable {
        case decided(Evaluation, sendToTeam: Bool)  // PENSARLO se manda al equipo
        case needPricePhoto                          // no se leyó el precio
        case needCategory(brand: String?)            // falta saber qué prenda es
        case unknownBrand(String?)                   // sin referencia: lo decide el equipo
    }

    public static func run(tag: TagReading, category: String?, catalog: Catalog, trm: Double,
                           config: Config = Config()) -> Outcome {
        guard let price = tag.priceUSD else { return .needPricePhoto }
        guard let category else { return .needCategory(brand: tag.brand) }
        guard let brand = tag.brand,
              let item = catalog.item(brand: brand, category: category, priceUSD: price, trm: trm),
              let ev = Engine.evaluate(item, config) else { return .unknownBrand(tag.brand) }
        return .decided(ev, sendToTeam: ev.verdict == .pensarlo)
    }
}
