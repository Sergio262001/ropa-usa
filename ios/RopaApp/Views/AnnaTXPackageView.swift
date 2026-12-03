import SwiftUI

struct AnnaTXPackageView: View {
    @ObservedObject var api: ApiClient
    let isAdmin: Bool

    @State private var data: CurrentPackageResponse?
    @State private var showDiscordModal = false
    @State private var errorText: String?

    var body: some View {
        List {
            if let pkg = data {
                Section("Bodega \(pkg.package.ciudad_origen) (\(pkg.package.codigo_postal))") {
                    VStack(alignment: .leading, spacing: 8) {
                        HStack {
                            Text("\(pkg.orders.count) prenda(s)")
                            Spacer()
                            Text(String(format: "US$%.2f / US$200.00", pkg.package_status.total_usd))
                                .bold()
                        }
                        ProgressView(value: min(1.0, pkg.package_status.total_usd / 200.0))
                            .tint(pkg.package_status.nivel == "excedido" ? .red : pkg.package_status.nivel == "cerca" ? .orange : .green)
                        Text(pkg.package_status.mensaje)
                            .font(.caption)
                            .foregroundStyle(.secondary)
                    }
                }

                if isAdmin {
                    Section {
                        Button("+ Registrar tenis comprado en Discord") {
                            showDiscordModal = true
                        }
                        if !pkg.orders.isEmpty {
                            Button("Despachar caja de Anna, TX a Colombia") {
                                Task {
                                    try? await api.shipCurrentPackage()
                                    await load()
                                }
                            }
                            .foregroundStyle(.blue)
                        }
                    }
                }

                Section("Mercancía en caja") {
                    if pkg.orders.isEmpty {
                        Text("Aún no hay compras registradas en este paquete.")
                            .foregroundStyle(.secondary)
                    } else {
                        ForEach(pkg.orders) { order in
                            HStack {
                                VStack(alignment: .leading) {
                                    Text("\(order.marca) \(order.modelo ?? order.categoria ?? "")")
                                        .font(.subheadline).bold()
                                    Text("\(order.origen == "online" ? "Discord" : "Tienda") · \(order.tienda)")
                                        .font(.caption)
                                        .foregroundStyle(.secondary)
                                }
                                Spacer()
                                Text(String(format: "US$%.2f", order.precio_usd))
                            }
                        }
                    }
                }
            } else if let err = errorText {
                Text(err).foregroundStyle(.red)
            } else {
                ProgressView("Cargando paquete Anna, TX...")
            }
        }
        .navigationTitle("Paquete Anna, TX")
        .refreshable { await load() }
        .task { await load() }
        .sheet(isPresented: $showDiscordModal) {
            RegisterDiscordOrderSheet(api: api) {
                showDiscordModal = false
                Task { await load() }
            }
        }
    }

    private func load() async {
        do {
            data = try await api.fetchCurrentPackage()
            errorText = nil
        } catch {
            errorText = "Error cargando paquete: \(error.localizedDescription)"
        }
    }
}

private struct RegisterDiscordOrderSheet: View {
    @ObservedObject var api: ApiClient
    var onSaved: () -> Void
    @Environment(\.dismiss) private var dismiss

    @State private var brand = "Nike"
    @State private var model = ""
    @State private var sku = ""
    @State private var url = ""
    @State private var priceText = "95.00"
    @State private var usShipText = "0.00"
    @State private var saleTargetText = "999920"

    var body: some View {
        NavigationStack {
            Form {
                Picker("Marca", selection: $brand) {
                    Text("Nike").tag("Nike")
                    Text("Jordan").tag("Jordan")
                    Text("Adidas").tag("Adidas")
                }
                TextField("Modelo (ej. Vaporfly 3)", text: $model)
                TextField("SKU (ej. DV4129-102)", text: $sku)
                TextField("Link tienda oficial", text: $url)
                TextField("Precio compra US$", text: $priceText).keyboardType(.decimalPad)
                TextField("Envío a Anna, TX US$", text: $usShipText).keyboardType(.decimalPad)
                TextField("Precio venta CO (COP)", text: $saleTargetText).keyboardType(.numberPad)
            }
            .navigationTitle("Tenis de Discord")
            .toolbar {
                ToolbarItem(placement: .cancellationAction) { Button("Cancelar") { dismiss() } }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Guardar") {
                        Task {
                            let p = Double(priceText) ?? 0
                            guard p > 0 else { return }
                            let payload = OrderCreatePayload(
                                origen: "online",
                                escaneo_id: nil,
                                oferta_url: url.isEmpty ? nil : url,
                                sku: sku.isEmpty ? nil : sku,
                                tienda: brand == "Adidas" ? "adidas.com" : "nike.com",
                                marca: brand,
                                modelo: model.isEmpty ? nil : model,
                                categoria: "tenis",
                                talla: nil,
                                precio_usd: p,
                                envio_eeuu_usd: Double(usShipText) ?? 0,
                                precio_oficial_co_cop: nil,
                                precio_venta_objetivo_cop: Double(saleTargetText),
                                trm: 3950
                            )
                            try? await api.createOrder(payload)
                            onSaved()
                        }
                    }
                }
            }
        }
    }
}
