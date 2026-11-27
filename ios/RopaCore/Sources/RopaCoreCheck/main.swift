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
                    trm: i["trm"] as! Double, salePriceCOP: i["sale_price_cop"] as! Double,
                    comparables: i["comparables"] as? Int ?? 0, dimsIn: i["dims_in"] as? [Double],
                    usShippingUSD: i["us_shipping_usd"] as? Double ?? 0)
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

// 3. Lector de etiquetas
let ross = TagParser.parse(["ROSS", "NIKE", "MENS TEE", "SIZE L", "COMPARE AT $35.00", "$12.99", "0 12345 67890 5"])
check(ross.priceUSD == 12.99 && ross.compareAtUSD == 35, "Ross: precio vs compare at")
check(ross.upc == "012345678905", "UPC válido con espacios")
check(ross.brand == "Nike" && ross.size == "L", "marca y talla")
let burl = TagParser.parse(["Calvin Klein", "32X30", "$49.99", "$19.99"])
check(burl.priceUSD == 19.99 && burl.compareAtUSD == 49.99 && burl.size == "32X30", "Burlington sin 'compare': dos precios")
check(TagParser.parse(["012345678901"]).upc == nil, "UPC con dígito de control malo se rechaza")
check(TagParser.validCheckDigit("4006381333931"), "EAN-13 válido")
check(TagParser.parse(["$1?.?9"]).priceUSD == nil, "precio a medio leer no cuenta")
let blurry = TagParser.parse(["NIKE", "M"])
check(blurry.needsSecondPhoto && blurry.confidence < 0.5, "sin precio pide segunda foto")

check(TagParser.parse(["FEAR OF GOD", "ESSENTIALS HOODIE", "$29.99"]).brand == "Fear of God Essentials", "alias Fear of God")

// 4. Catálogo + flujo rápido de la mamá
let catPath = (path as NSString).deletingLastPathComponent + "/catalogo_co.json"
let catalog = try! Catalog.load(FileManager.default.contents(atPath: catPath)!)
check(catalog.categories(for: "Nike").contains("tenis"), "catálogo cargado")
if case .decided(let ev, let toTeam) = QuickScan.run(tag: burl, category: "jean", catalog: catalog, trm: 4100) {
    check(ev.verdict == .comprar && !toTeam, "jean CK US$19.99 → COMPRAR")
} else { check(false, "jean CK decidido") }
if case .needPricePhoto = QuickScan.run(tag: blurry, category: "camiseta", catalog: catalog, trm: 4100) { check(true, "sin precio → otra foto") } else { check(false, "sin precio → otra foto") }
if case .needCategory = QuickScan.run(tag: ross, category: nil, catalog: catalog, trm: 4100) { check(true, "sin categoría → preguntar") } else { check(false, "sin categoría → preguntar") }
if case .unknownBrand = QuickScan.run(tag: TagReading(priceUSD: 9.99), category: "camiseta", catalog: catalog, trm: 4100) { check(true, "marca desconocida → equipo") } else { check(false, "marca desconocida → equipo") }

print(failures == 0 ? "\nTodo bien." : "\n\(failures) falla(s).")
exit(failures == 0 ? 0 : 1)
