import Foundation
import RopaCore

var failures = 0
func check(_ ok: Bool, _ what: String) {
    print(ok ? "ok   " : "FALLA", what)
    if !ok { failures += 1 }
}

// 1. Casos compartidos con Python
let path = CommandLine.arguments.count > 1 ? CommandLine.arguments[1] : "../../fixtures/casos.json"
guard let data = FileManager.default.contents(atPath: path),
      let root = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
      let casos = root["casos"] as? [[String: Any]] else {
    print("No pude leer \(path)"); exit(2)
}
for c in casos {
    let name = c["nombre"] as! String
    let i = c["item"] as! [String: Any]
    var cfg = Config()
    if let o = c["config"] as? [String: Any] {
        if let v = o["sales_tax_rate"] as? Double { cfg.salesTaxRate = v }
        if let v = o["shipping_per_lb_usd"] as? Double { cfg.shippingPerLbUSD = v }
        if let v = o["insurance_rate"] as? Double { cfg.insuranceRate = v }
        if let v = o["duty_rate"] as? Double { cfg.dutyRate = v }
        if let v = o["customs_mode"] as? String { cfg.customsMode = CustomsMode(rawValue: v)! }
    }
    let item = Item(priceUSD: i["price_usd"] as! Double, weightLb: i["weight_lb"] as! Double,
                    trm: i["trm"] as! Double, salePriceCOP: i["sale_price_cop"] as? Double ?? 0,
                    comparables: i["comparables"] as? Int ?? 0, dimsIn: i["dims_in"] as? [Double],
                    usShippingUSD: i["us_shipping_usd"] as? Double ?? 0,
                    officialPriceCOP: i["official_price_cop"] as? Double,
                    discountVsOfficial: i["discount_vs_official"] as? Double)
    let ev = Engine.evaluate(item, cfg)!
    if let v = c["veredicto"] as? String { check(ev.verdict.rawValue == v, "\(name): \(ev.verdict.rawValue)") }
    if let v = c["costo_usd"] as? Double { check(abs(ev.landedCostUSD - v) < 0.006, "\(name): costo USD \(ev.landedCostUSD)") }
    if let v = c["peso_facturable"] as? Double { check(abs(ev.billableLb - v) < 0.006, "\(name): peso \(ev.billableLb)") }
}

// 2. Motor
check(abs(Engine.evaluate(Item(priceUSD: 10, weightLb: 1, trm: 4000, salePriceCOP: 300_000, comparables: 5))!.trmUsed - 4060) < 0.001, "colchón TRM 1.5%")
check(Engine.evaluate(Item(priceUSD: 0, weightLb: 1, trm: 4000, salePriceCOP: 1)) == nil, "rechaza precio 0")
check(Engine.marketMedian([100, 110, 120, 5, 900]) == 110, "mediana sin atípicos")
check(Engine.packageLevel([80, 90]) == .cerca && Engine.packageLevel([120, 90]) == .excedido, "aviso paquete USD 200")

// 3. Lector especializado de etiquetas Ross
let ross = TagParser.parse(["ROSS", "NIKE", "MENS TEE", "SIZE L", "COMPARE AT $35.00", "$12.99", "400258143902", "0 12345 67890 5"])
check(ross.priceUSD == 12.99 && ross.compareAtUSD == 35, "Ross: precio vs compare at")
check(ross.rossSKU == "400258143902", "Ross: código interno 400... aislado en rossSKU")
check(ross.upc == "012345678905", "UPC fabricante válido con espacios")
check(ross.brand == "Nike" && ross.size == "L", "marca y talla")
let rossClearance = TagParser.parse(["ROSS", "NIKE", "COMPARE AT $110.00", "$49.99", "REDUCED $34.99", "CW2288-111"])
check(rossClearance.priceUSD == 34.99 && rossClearance.isClearance && rossClearance.styleCode == "CW2288-111", "Ross rebaja roja + styleCode")
let twoPrices = TagParser.parse(["Calvin Klein", "32X30", "$49.99", "$19.99"])
check(twoPrices.priceUSD == 19.99 && twoPrices.compareAtUSD == 49.99 && twoPrices.size == "32X30", "Dos precios sin 'compare'")
check(TagParser.parse(["012345678901"]).upc == nil, "UPC con dígito de control malo se rechaza")
check(TagParser.validCheckDigit("4006381333931"), "EAN-13 válido")
check(TagParser.parse(["$1?.?9"]).priceUSD == nil, "precio a medio leer no cuenta")
let blurry = TagParser.parse(["NIKE", "M"])
check(blurry.needsSecondPhoto && blurry.confidence < 0.5, "sin precio pide segunda foto")

check(TagParser.parse(["FEAR OF GOD", "ESSENTIALS HOODIE", "$29.99"]).brand == "Fear of God Essentials", "alias Fear of God")

// 4. Catálogo + flujo de compradora hacia Bandeja de Aprobación
let catPath = (path as NSString).deletingLastPathComponent + "/catalogo_co.json"
let catalog = try! Catalog.load(FileManager.default.contents(atPath: catPath)!)
check(catalog.categories(for: "Nike").contains("tenis"), "catálogo cargado")
check(catalog.officialPrice(brand: "Nike", category: "tenis", title: "Nike Vaporfly 3") == 1_249_900, "modelo oficial CO Vaporfly 3")
if case .decided(let ev, let toTeam) = QuickScan.run(tag: twoPrices, category: "jean", catalog: catalog, trm: 3950) {
    check(ev.verdict == .comprar && toTeam, "jean CK US$19.99 → COMPRAR y entra a Bandeja de Aprobación")
} else { check(false, "jean CK decidido") }
if let band = catalog.priceBand(brand: "Calvin Klein", category: "jean", priceUSD: 19.99, trm: 3950) {
    check(band.minViablePriceCOP < band.officialStorePriceCOP ?? 0, "banda competitiva válida")
} else { check(false, "banda CK calculada") }
if case .needPricePhoto = QuickScan.run(tag: blurry, category: "camiseta", catalog: catalog, trm: 4100) { check(true, "sin precio → otra foto") } else { check(false, "sin precio → otra foto") }
if case .needCategory = QuickScan.run(tag: ross, category: nil, catalog: catalog, trm: 4100) { check(true, "sin categoría → preguntar") } else { check(false, "sin categoría → preguntar") }
if case .unknownBrand = QuickScan.run(tag: TagReading(priceUSD: 9.99), category: "camiseta", catalog: catalog, trm: 4100) { check(true, "marca desconocida → equipo") } else { check(false, "marca desconocida → equipo") }

print(failures == 0 ? "\nTodo bien." : "\n\(failures) falla(s).")
exit(failures == 0 ? 0 : 1)
