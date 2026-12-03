import SwiftUI
import RopaCore

struct ApprovalTrayView: View {
    @ObservedObject var api: ApiClient
    @State private var scans: [ScanDTO] = []
    @State private var discounts: [String: Double] = [:]
    @State private var officialOverrides: [String: String] = [:]
    @State private var isLoading = false
    @State private var errorText: String?

    var body: some View {
        List {
            if isLoading {
                ProgressView("Cargando Bandeja de Aprobación...")
            } else if let err = errorText {
                Text(err).foregroundStyle(.red)
            } else if scans.isEmpty {
                ContentUnavailableView(
                    "Sin pendientes por aprobar",
                    systemImage: "checkmark.circle",
                    description: Text("Cuando la compradora escanee una prenda en Ross aparecerá aquí.")
                )
            } else {
                ForEach(scans) { scan in
                    ApprovalCard(
                        scan: scan,
                        baseURLString: api.baseURLString,
                        discountBinding: Binding(
                            get: { discounts[scan.id] ?? (scan.descuento_vs_oficial ?? 0.20) },
                            set: { discounts[scan.id] = $0 }
                        ),
                        officialTextBinding: Binding(
                            get: { officialOverrides[scan.id] ?? String(Int(scan.precio_oficial_co_cop ?? 0)) },
                            set: { officialOverrides[scan.id] = $0 }
                        ),
                        onReview: { decision in
                            Task { await submitReview(scan: scan, decision: decision) }
                        }
                    )
                }
            }
        }
        .navigationTitle("Aprobación (Ross)")
        .refreshable { await load() }
        .task { await load() }
    }

    private func load() async {
        isLoading = true
        defer { isLoading = false }
        do {
            scans = try await api.fetchScans(status: "pendiente")
            errorText = nil
        } catch {
            errorText = "No se pudo cargar la bandeja: \(error.localizedDescription)"
        }
    }

    private func submitReview(scan: ScanDTO, decision: String) async {
        let disc = discounts[scan.id] ?? (scan.descuento_vs_oficial ?? 0.20)
        let off = Double(officialOverrides[scan.id] ?? "") ?? scan.precio_oficial_co_cop
        do {
            try await api.reviewScan(
                id: scan.id,
                payload: ScanReviewPayload(
                    decision: decision,
                    official_price_cop: off,
                    discount_vs_official: disc,
                    approved_sale_price_cop: nil,
                    nota_equipo: nil
                )
            )
            await load()
        } catch {
            errorText = "Error guardando decisión: \(error.localizedDescription)"
        }
    }
}

private struct ApprovalCard: View {
    let scan: ScanDTO
    let baseURLString: String
    @Binding var discountBinding: Double
    @Binding var officialTextBinding: String
    var onReview: (String) -> Void

    private var officialValue: Double {
        Double(officialTextBinding) ?? (scan.precio_oficial_co_cop ?? 300_000)
    }

    private var evaluated: Evaluation? {
        let item = Item(
            priceUSD: scan.precio_usd,
            weightLb: scan.weight_lb,
            trm: scan.trm,
            salePriceCOP: 0,
            comparables: 3,
            officialPriceCOP: officialValue,
            discountVsOfficial: discountBinding
        )
        return Engine.evaluate(item)
    }

    private func fullPhotoURL(_ path: String?) -> URL? {
        guard let path, !path.isEmpty else { return nil }
        if path.hasPrefix("http") { return URL(string: path) }
        return URL(string: baseURLString + path)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            if scan.foto_etiqueta_url != nil || scan.foto_prenda_url != nil {
                HStack(spacing: 10) {
                    if let u1 = fullPhotoURL(scan.foto_etiqueta_url) {
                        AsyncImage(url: u1) { img in img.resizable().scaledToFill() } placeholder: { Color.gray.opacity(0.2) }
                            .frame(width: 72, height: 72).clipShape(RoundedRectangle(cornerRadius: 10))
                    }
                    if let u2 = fullPhotoURL(scan.foto_prenda_url) {
                        AsyncImage(url: u2) { img in img.resizable().scaledToFill() } placeholder: { Color.gray.opacity(0.2) }
                            .frame(width: 72, height: 72).clipShape(RoundedRectangle(cornerRadius: 10))
                    }
                }
            }

            HStack {
                Text("\(scan.marca ?? "Marca") · \(scan.modelo ?? scan.categoria?.capitalized ?? "Prenda") \(scan.talla ?? "")")
                    .font(.headline)
                Spacer()
                if scan.is_clearance == true {
                    Text("REBAJA").font(.caption2.bold()).padding(.horizontal, 6).padding(.vertical, 2)
                        .background(Color.red.opacity(0.15)).foregroundStyle(.red).clipShape(Capsule())
                }
            }

            Text(String(format: "Ross: US$%.2f%@%@", scan.precio_usd,
                        scan.compare_at_usd != nil ? String(format: " (Compare US$%.2f)", scan.compare_at_usd!) : "",
                        (scan.style_code ?? scan.upc).map { " · SKU \($0)" } ?? ""))
                .font(.subheadline).foregroundStyle(.secondary)

            if let rossSKU = scan.ross_sku {
                Text("Código Ross: \(rossSKU)").font(.caption2).foregroundStyle(.secondary)
            }

            HStack(spacing: 10) {
                if let s = scan.google_shopping_url, let u = URL(string: s) {
                    Link("Shopping CO", destination: u).font(.caption).buttonStyle(.bordered)
                }
                if let m = scan.mercadolibre_url, let u = URL(string: m) {
                    Link("MercadoLibre", destination: u).font(.caption).buttonStyle(.bordered)
                }
                if let g = scan.google_images_url, let u = URL(string: g) {
                    Link("Imágenes", destination: u).font(.caption).buttonStyle(.bordered)
                }
            }

            HStack {
                Text("Oficial CO (COP):")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                TextField("Precio oficial", text: $officialTextBinding)
                    .keyboardType(.numberPad)
                    .textFieldStyle(.roundedBorder)
            }

            if let ev = evaluated {
                VStack(alignment: .leading, spacing: 4) {
                    Text(String(format: "Anna, TX: US$%.2f · Puesto CO (+embalaje): $%.0f", ev.annaTXCostUSD, ev.landedCostCOP))
                        .font(.caption)
                    HStack {
                        Text("Descuento bajo oficial: -\(Int((discountBinding * 100).rounded()))%")
                        Spacer()
                        Text("Venta: $\(Int(ev.base.salePriceCOP))").bold()
                    }
                    .font(.subheadline)
                    Slider(value: $discountBinding, in: 0.05...0.45, step: 0.01)

                    HStack {
                        Text("Vendedor: $\(Int(ev.base.sellerCommissionCOP))")
                        Spacer()
                        Text("Libre Negocio: $\(Int(ev.base.profitCOP)) (\(Int((ev.base.margin * 100).rounded()))%)")
                            .foregroundStyle(ev.base.profitCOP >= 0 ? .green : .red)
                            .bold()
                    }
                    .font(.caption)
                }
            }

            HStack {
                Button("Aprobar Compra") { onReview("COMPRAR") }
                    .buttonStyle(.borderedProminent)
                    .tint(.green)
                Button("Rechazar") { onReview("NO COMPRAR") }
                    .buttonStyle(.bordered)
                    .tint(.red)
            }
        }
        .padding(.vertical, 6)
    }
}
