import Foundation

/// Lo que se pudo leer de una etiqueta (líneas de texto de Vision / Live Text).
public struct TagReading: Sendable, Equatable {
    public var priceUSD: Double?
    public var compareAtUSD: Double?
    public var upc: String?
    public var size: String?
    public var brand: String?

    public init(priceUSD: Double? = nil, compareAtUSD: Double? = nil, upc: String? = nil,
                size: String? = nil, brand: String? = nil) {
        self.priceUSD = priceUSD; self.compareAtUSD = compareAtUSD; self.upc = upc
        self.size = size; self.brand = brand
    }

    /// Sin precio no se puede decidir: pedir otra foto o escribirlo a mano.
    public var needsSecondPhoto: Bool { priceUSD == nil }
    /// 0…1 según cuántos campos se encontraron (el precio pesa más).
    public var confidence: Double {
        (priceUSD != nil ? 0.4 : 0) + (upc != nil ? 0.3 : 0) + (brand != nil ? 0.15 : 0) + (size != nil ? 0.15 : 0)
    }
}

public enum TagParser {
    public static var knownBrands = [
        "Fear of God Essentials", "Fear of God", "The North Face", "Calvin Klein", "Tommy Hilfiger", "Ralph Lauren", "Michael Kors",
        "Under Armour", "New Balance", "Steve Madden", "Kenneth Cole", "Levi's", "Levis",
        "Nike", "Adidas", "Puma", "Reebok", "Vans", "Converse", "Skechers", "Columbia",
        "Champion", "Guess", "Nautica", "DKNY", "Lacoste", "Fila", "Asics", "Jordan",
    ]

    static let aliases = ["Levis": "Levi's", "Fear of God": "Fear of God Essentials"]

    static let letterSizes: Set<String> = ["XXS", "XS", "S", "M", "L", "XL", "XXL", "2XL", "3XL", "1X", "2X", "3X"]

    public static func parse(_ lines: [String]) -> TagReading {
        var r = TagReading()
        var prices: [Double] = []
        var compare: [Double] = []

        for raw in lines {
            let line = raw.trimmingCharacters(in: .whitespaces)
            let upper = line.uppercased()
            let found = matches(#"\$\s?(\d{1,4}(?:[.,]\d{2})?)(?![\d?.,])"#, in: line).compactMap {
                Double($0.replacingOccurrences(of: ",", with: "."))
            }
            if upper.contains("COMPARE") || upper.contains("COMP AT") { compare += found } else { prices += found }

            if r.upc == nil {
                let digits = line.filter { $0.isNumber || $0 == " " }.replacingOccurrences(of: " ", with: "")
                if line.count - digits.count <= 3, [12, 13].contains(digits.count), validCheckDigit(digits) {
                    r.upc = digits
                }
            }
            if r.size == nil { r.size = size(in: upper) }
            if r.brand == nil {
                r.brand = knownBrands.first { upper.contains($0.uppercased()) }.map { aliases[$0] ?? $0 }
            }
        }
        // Sin etiqueta "compare": el mayor es el precio de referencia y el menor el de la tienda.
        if compare.isEmpty, prices.count >= 2, let hi = prices.max(), let lo = prices.min(), hi > lo {
            compare = [hi]; prices = [lo]
        }
        r.priceUSD = prices.min()
        r.compareAtUSD = compare.max()
        return r
    }

    /// Dígito de control UPC-A (12) / EAN-13.
    public static func validCheckDigit(_ code: String) -> Bool {
        let d = code.compactMap { $0.wholeNumberValue }
        guard d.count == 12 || d.count == 13, let check = d.last else { return false }
        let body = d.dropLast().reversed()
        let sum = body.enumerated().reduce(0) { $0 + $1.element * ($1.offset % 2 == 0 ? 3 : 1) }
        return (10 - sum % 10) % 10 == check
    }

    static func size(in upper: String) -> String? {
        if let s = matches(#"(?:SIZE|SZ|TALLA)[:\s]*([A-Z0-9./]+(?:\s?X\s?\d{2})?)"#, in: upper).first { return s }
        if let w = matches(#"\b(\d{2}\s?X\s?\d{2})\b"#, in: upper).first { return w.replacingOccurrences(of: " ", with: "") }
        let t = upper.trimmingCharacters(in: .whitespaces)
        return letterSizes.contains(t) ? t : nil
    }

    static func matches(_ pattern: String, in s: String) -> [String] {
        guard let re = try? NSRegularExpression(pattern: pattern) else { return [] }
        return re.matches(in: s, range: NSRange(s.startIndex..., in: s)).compactMap {
            Range($0.range(at: 1), in: s).map { String(s[$0]) }
        }
    }
}
