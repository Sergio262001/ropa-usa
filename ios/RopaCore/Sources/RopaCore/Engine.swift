import Foundation

public enum CustomsMode: String, Sendable, Codable {
    case impuestos   // cobra arancel + IVA (por defecto, conservador)
    case exento      // solo si un agente aduanero lo confirmó
}

/// Parámetros PROVISIONALES. Deben coincidir con backend/app/engine.py.
public struct Config: Sendable {
    public var salesTaxRate = 0.0825              // Texas 8.25% (Anna, TX)
    public var shippingPerLbUSD = 6.0
    public var volumetricDivisor = 166.0
    public var insuranceRate = 0.02
    public var fxBuffer = 0.015
    public var customsMode: CustomsMode = .impuestos
    public var dutyRate = 0.15
    public var vatRate = 0.19
    // Etapa 1: Venta directa con embalaje y comisión de vendedor
    public var packagingCostCOP = 5_000.0
    public var sellerCommissionPct = 0.10
    public var sellerCommissionFixedCOP = 0.0
    public var nationalShippingCOP = 12_000.0
    // Etapa futura: Marketplace (desactivado por defecto en Etapa 1)
    public var useMarketplaceFees = false
    public var platformFeeRate = 0.12
    public var gatewayRate = 0.035
    public var withholdingRate = 0.015
    public var returnReserveRate = 0.03
    // Competitividad vs tienda oficial en Colombia
    public var defaultDiscountVsOfficial = 0.20
    public var minProfitCOP = 120_000.0
    public var conservativeFactor = 0.90
    public var optimisticFactor = 1.10
    public var conservativeExtraReserve = 0.03
    public var greenMin = 0.20
    public var yellowMin = 0.15
    public var minComparables = 3
    public var packageLimitUSD = 200.0
    public var packageWarnRatio = 0.80
    public init() {}
}

public struct Item: Sendable {
    public var priceUSD, weightLb, trm, salePriceCOP: Double
    public var comparables: Int
    /// Largo, ancho, alto en pulgadas (opcional).
    public var dimsIn: [Double]?
    /// Envío tienda online -> bodega Anna, TX (0 en tienda física).
    public var usShippingUSD: Double
    /// Precio en tienda oficial de Colombia (opcional).
    public var officialPriceCOP: Double?
    /// Descuento competitivo frente a tienda oficial (opcional).
    public var discountVsOfficial: Double?

    public init(priceUSD: Double, weightLb: Double, trm: Double, salePriceCOP: Double = 0,
                comparables: Int = 0, dimsIn: [Double]? = nil, usShippingUSD: Double = 0,
                officialPriceCOP: Double? = nil, discountVsOfficial: Double? = nil) {
        self.priceUSD = priceUSD; self.weightLb = weightLb; self.trm = trm
        self.salePriceCOP = salePriceCOP; self.comparables = comparables; self.dimsIn = dimsIn
        self.usShippingUSD = usShippingUSD; self.officialPriceCOP = officialPriceCOP
        self.discountVsOfficial = discountVsOfficial
    }
}

public enum Verdict: String, Sendable { case comprar = "COMPRAR", pensarlo = "PENSARLO", noComprar = "NO COMPRAR" }

public struct Scenario: Sendable {
    public let name: String
    public let salePriceCOP, sellerCommissionCOP, netRevenueCOP, profitCOP, margin: Double
}

public struct Breakdown: Sendable {
    public let price, salesTax, usShipping, shipping, insurance, duty, vat: Double
    public var totalAnnaTX: Double { price + salesTax + usShipping }
    public var colombiaImport: Double { shipping + insurance + duty + vat }
    public var total: Double { totalAnnaTX + colombiaImport }
}

public struct Evaluation: Sendable {
    public let landedCostCOP, landedCostUSD, annaTXCostUSD, annaTXCostCOP, colombiaImportUSD, packagingCostCOP: Double
    public let trmUsed, billableLb: Double
    public let breakdownUSD: Breakdown
    public let officialPriceCOP, discountVsOfficial: Double?
    public let scenarios: [Scenario]
    public let verdict: Verdict
    public let explanation: String
    public var base: Scenario { scenarios[1] }
}

public struct PriceBand: Sendable {
    public let landedCostCOP, breakEvenPriceCOP, minViablePriceCOP, minProfitTargetPriceCOP, suggestedSalePriceCOP: Double
    public let officialStorePriceCOP, suggestedDiscountVsOfficial, maxDiscountViable: Double?
}

public enum PackageLevel: String, Sendable { case ok, cerca, excedido }

public enum Engine {
    /// max(peso real, peso volumétrico).
    public static func billableWeightLb(_ i: Item, _ c: Config) -> Double {
        guard let d = i.dimsIn, d.count == 3 else { return i.weightLb }
        return max(i.weightLb, d[0] * d[1] * d[2] / c.volumetricDivisor)
    }

    public static func breakdownUSD(_ i: Item, _ c: Config) -> Breakdown {
        let shipping = billableWeightLb(i, c) * c.shippingPerLbUSD
        let insurance = i.priceUSD * c.insuranceRate
        let cif = i.priceUSD + i.usShippingUSD + shipping + insurance
        let duty = c.customsMode == .exento ? 0 : cif * c.dutyRate
        let vat = c.customsMode == .exento ? 0 : (cif + duty) * c.vatRate
        return Breakdown(price: i.priceUSD, salesTax: i.priceUSD * c.salesTaxRate,
                         usShipping: i.usShippingUSD, shipping: shipping, insurance: insurance, duty: duty, vat: vat)
    }

    public static func landedCostUSD(_ i: Item, _ c: Config) -> Double { breakdownUSD(i, c).total }

    static func resolveSaleAndDiscount(_ i: Item, _ c: Config) -> (Double, Double?)? {
        if i.salePriceCOP > 0 {
            let disc = (i.officialPriceCOP ?? 0) > 0 ? 1.0 - (i.salePriceCOP / i.officialPriceCOP!) : nil
            return (i.salePriceCOP, disc)
        }
        if let official = i.officialPriceCOP, official > 0 {
            let disc = max(0, min(0.95, i.discountVsOfficial ?? c.defaultDiscountVsOfficial))
            return ((official * (1.0 - disc)).rounded(), disc)
        }
        return nil
    }

    static func sellerCommission(_ sale: Double, _ c: Config) -> Double {
        c.sellerCommissionFixedCOP > 0 ? c.sellerCommissionFixedCOP : sale * c.sellerCommissionPct
    }

    static func marketplaceFeeRate(_ c: Config) -> Double {
        c.useMarketplaceFees ? (c.platformFeeRate + c.gatewayRate + c.withholdingRate + c.returnReserveRate) : 0
    }

    static func scenario(_ name: String, _ sale: Double, _ cost: Double, _ c: Config, _ extra: Double = 0) -> Scenario {
        let comm = sellerCommission(sale, c)
        let mktRate = marketplaceFeeRate(c) + extra
        let net = sale - comm - (sale * mktRate) - c.nationalShippingCOP
        let profit = net - cost
        return Scenario(name: name, salePriceCOP: sale.rounded(), sellerCommissionCOP: comm.rounded(),
                        netRevenueCOP: net.rounded(), profitCOP: profit.rounded(),
                        margin: cost > 0 ? profit / cost : 0)
    }

    public static func evaluate(_ i: Item, _ c: Config = Config()) -> Evaluation? {
        guard i.priceUSD > 0, i.trm > 0, i.weightLb > 0,
              let (sale, disc) = resolveSaleAndDiscount(i, c) else { return nil }
        let b = breakdownUSD(i, c)
        let trm = i.trm * (1 + c.fxBuffer)
        let cost = b.total * trm + c.packagingCostCOP
        let annaTXCOP = b.totalAnnaTX * trm
        let s = [
            scenario("conservador", sale * c.conservativeFactor, cost, c, c.conservativeExtraReserve),
            scenario("base", sale, cost, c),
            scenario("optimista", sale * c.optimisticFactor, cost, c),
        ]
        var verdict: Verdict = s[1].margin >= c.greenMin ? .comprar : s[1].margin >= c.yellowMin ? .pensarlo : .noComprar
        let profit = Int(s[1].profitCOP.rounded()).formatted(.number.locale(Locale(identifier: "es_CO")))
        let comm = Int(s[1].sellerCommissionCOP.rounded()).formatted(.number.locale(Locale(identifier: "es_CO")))
        var why = ["Ganas unos $\(profit) COP (\(Int((s[1].margin * 100).rounded()))% sobre lo que te cuesta; vendedor $\(comm) COP)."]
        if verdict == .comprar && s[0].profitCOP < 0 {
            verdict = .pensarlo; why.append("Si se vende más barato, pierdes dinero.")
        }
        if i.comparables < c.minComparables {
            if verdict == .comprar { verdict = .pensarlo }
            why.append("Solo hay \(i.comparables) precio(s) en Colombia para comparar.")
        }
        return Evaluation(landedCostCOP: cost.rounded(), landedCostUSD: b.total,
                          annaTXCostUSD: b.totalAnnaTX, annaTXCostCOP: annaTXCOP.rounded(),
                          colombiaImportUSD: b.colombiaImport, packagingCostCOP: c.packagingCostCOP.rounded(),
                          trmUsed: trm, billableLb: billableWeightLb(i, c), breakdownUSD: b,
                          officialPriceCOP: i.officialPriceCOP?.rounded(), discountVsOfficial: disc,
                          scenarios: s, verdict: verdict, explanation: why.joined(separator: " "))
    }

    public static func priceBand(_ i: Item, _ c: Config = Config(), minProfitCOP: Double? = nil) -> PriceBand? {
        guard i.priceUSD > 0, i.trm > 0, i.weightLb > 0 else { return nil }
        let b = breakdownUSD(i, c)
        let trm = i.trm * (1 + c.fxBuffer)
        let cost = b.total * trm + c.packagingCostCOP
        let varRate = (c.sellerCommissionFixedCOP > 0 ? 0 : c.sellerCommissionPct) + marketplaceFeeRate(c)
        let denom = max(0.05, 1.0 - varRate)
        let fixedSeller = c.sellerCommissionFixedCOP > 0 ? c.sellerCommissionFixedCOP : 0
        let baseFixed = cost + c.nationalShippingCOP + fixedSeller

        let breakEven = (baseFixed / denom).rounded()
        let targetProfit = minProfitCOP ?? (cost * c.greenMin)
        let minViable = ((baseFixed + targetProfit) / denom).rounded()
        let minProfitTarget = ((baseFixed + c.minProfitCOP) / denom).rounded()

        let official = (i.officialPriceCOP ?? 0) > 0 ? i.officialPriceCOP!.rounded() : nil
        let resolved = resolveSaleAndDiscount(i, c)
        let suggested = resolved?.0.rounded() ?? minViable
        let disc = resolved?.1
        let maxDisc: Double? = official.map { off in off > minViable ? 1.0 - (minViable / off) : 0 }

        return PriceBand(landedCostCOP: cost.rounded(), breakEvenPriceCOP: breakEven,
                         minViablePriceCOP: minViable, minProfitTargetPriceCOP: minProfitTarget,
                         suggestedSalePriceCOP: suggested, officialStorePriceCOP: official,
                         suggestedDiscountVsOfficial: disc, maxDiscountViable: maxDisc)
    }

    public static func median(_ xs: [Double]) -> Double? {
        let s = xs.sorted(); guard !s.isEmpty else { return nil }
        return s.count % 2 == 1 ? s[s.count / 2] : (s[s.count / 2 - 1] + s[s.count / 2]) / 2
    }

    /// Mediana descartando ofertas sospechosas (fuera de 0.5x–2x de la mediana inicial).
    public static func marketMedian(_ prices: [Double], low: Double = 0.5, high: Double = 2.0) -> Double? {
        let clean = prices.filter { $0 > 0 }
        guard let m = median(clean) else { return nil }
        return median(clean.filter { $0 >= low * m && $0 <= high * m })
    }

    public static func packageLevel(_ prices: [Double], _ c: Config = Config()) -> PackageLevel {
        let t = prices.reduce(0, +)
        return t >= c.packageLimitUSD ? .excedido : t >= c.packageLimitUSD * c.packageWarnRatio ? .cerca : .ok
    }
}
