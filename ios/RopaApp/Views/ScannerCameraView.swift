import SwiftUI
import VisionKit
import RopaCore

struct ScannerCameraView: View {
    enum ScanStep: Int {
        case tag = 1
        case garment = 2
        case result = 3
    }

    @ObservedObject var api: ApiClient
    @State private var step: ScanStep = .tag
    @State private var category = "tenis"
    @State private var modelText = ""
    @State private var tagReading = TagReading()
    @State private var manualPriceText = ""
    @State private var manualBrand = "Nike"
    @State private var showScanner = false
    @State private var scanningFor: ScanStep = .tag

    @State private var verdict: Verdict?
    @State private var sent = false
    @State private var statusMessage: String?
    @State private var isSending = false
    @State private var editingPrice = false
    @State private var priceFixText = ""

    private let categories = ["tenis", "sudadera", "chaqueta", "jean", "polo", "camiseta", "pantalon", "pantaloneta"]
    private let categoryLabels: [String: String] = [
        "tenis": "Tenis", "sudadera": "Buzo", "chaqueta": "Chaqueta", "jean": "Jean",
        "polo": "Polo", "camiseta": "Camiseta", "pantalon": "Pantalón", "pantaloneta": "Pantaloneta"
    ]
    private let categorySpecs: [String: (peso: Double, dims: [Double]?)] = [
        "camiseta": (0.4, nil), "polo": (0.5, nil), "sudadera": (1.2, nil), "chaqueta": (2.0, nil),
        "pantaloneta": (0.4, nil), "pantalon": (0.9, nil), "jean": (1.5, nil), "tenis": (2.0, [14, 10, 5])
    ]
    private let baseOfficialCOP: [String: [String: Double]] = [
        "Nike": ["tenis": 549_900, "camiseta": 139_900, "sudadera": 299_900, "pantaloneta": 149_900, "chaqueta": 419_900, "pantalon": 239_900],
        "Jordan": ["tenis": 749_900, "camiseta": 169_900, "sudadera": 369_900],
        "Adidas": ["tenis": 499_900, "camiseta": 129_900, "sudadera": 279_900, "pantaloneta": 139_900, "chaqueta": 369_900, "pantalon": 229_900],
        "Calvin Klein": ["jean": 299_900, "camiseta": 149_900, "polo": 199_900, "sudadera": 279_900],
        "Tommy Hilfiger": ["polo": 179_900, "camiseta": 149_900, "jean": 299_900, "chaqueta": 449_900],
        "Fear of God Essentials": ["sudadera": 449_900, "camiseta": 229_900, "pantalon": 389_900, "pantaloneta": 249_900]
    ]

    var body: some View {
        ScrollView {
            VStack(spacing: 16) {
                stepperHeader

                switch step {
                case .tag:
                    tagStepView
                case .garment:
                    garmentStepView
                case .result:
                    resultStepView
                }
            }
            .padding()
        }
        .navigationTitle("Ross Dress for Less")
        .sheet(isPresented: $showScanner) {
            LiveTagScannerSheet { lines in
                let parsed = TagParser.parse(lines)
                if scanningFor == .tag {
                    tagReading = parsed
                    if let p = parsed.priceUSD { manualPriceText = String(format: "%.2f", p) }
                    if let b = parsed.brand { manualBrand = b }
                    step = .garment
                } else {
                    if let b = parsed.brand { manualBrand = b }
                    if parsed.upc != nil { tagReading.upc = parsed.upc }
                    if parsed.styleCode != nil { tagReading.styleCode = parsed.styleCode }
                    if parsed.size != nil { tagReading.size = parsed.size }
                }
                showScanner = false
            }
        }
    }

    private var stepperHeader: some View {
        HStack(spacing: 8) {
            stepChip(num: 1, title: "1. Etiqueta")
            stepChip(num: 2, title: "2. Prenda")
            stepChip(num: 3, title: "3. Resultado")
        }
    }

    private func stepChip(num: Int, title: String) -> some View {
        let isActive = step.rawValue == num
        let isDone = step.rawValue > num
        return Text(title)
            .font(.caption.weight(.semibold))
            .frame(maxWidth: .infinity)
            .padding(.vertical, 8)
            .background(isActive ? Color.accentColor.opacity(0.14) : Color(.secondarySystemBackground))
            .foregroundStyle(isActive ? Color.accentColor : (isDone ? Color.green : Color.secondary))
            .clipShape(RoundedRectangle(cornerRadius: 10))
    }

    private var tagStepView: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("1. Foto a la etiqueta de Ross")
                .font(.title2.bold())
            Text("Apunta la cámara a la etiqueta blanca o rebaja roja de Ross.")
                .font(.subheadline)
                .foregroundStyle(.secondary)

            if DataScannerViewController.isSupported && DataScannerViewController.isAvailable {
                Button {
                    scanningFor = .tag
                    showScanner = true
                } label: {
                    Label("Abrir cámara (Etiqueta)", systemImage: "camera.viewfinder")
                        .font(.headline)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 14)
                }
                .buttonStyle(.borderedProminent)
            } else {
                Text("Cámara VisionKit disponible en iPhone físico con iOS 17+.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
            }

            VStack(alignment: .leading, spacing: 8) {
                Text("O escribe el precio manualmente:")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                HStack {
                    TextField("Precio Ross US$ (ej. 34.99)", text: $manualPriceText)
                        .keyboardType(.decimalPad)
                        .textFieldStyle(.roundedBorder)
                    Button("Seguir") {
                        step = .garment
                    }
                    .buttonStyle(.bordered)
                    .disabled(parsedPrice == nil)
                }
            }
            .padding(.top, 6)
        }
    }

    private var garmentStepView: some View {
        VStack(alignment: .leading, spacing: 14) {
            HStack {
                VStack(alignment: .leading, spacing: 2) {
                    Text("✓ Etiqueta lista")
                        .font(.subheadline.bold())
                        .foregroundStyle(.green)
                    if let p = parsedPrice {
                        Text(String(format: "Precio Ross: US$%.2f", p))
                            .font(.footnote)
                            .foregroundStyle(.secondary)
                    }
                }
                Spacer()
                Button("Cambiar") { step = .tag }
                    .buttonStyle(.bordered)
                    .controlSize(.small)
            }
            .padding(12)
            .background(Color(.secondarySystemBackground))
            .clipShape(RoundedRectangle(cornerRadius: 12))

            Text("2. Prenda o zapato")
                .font(.title2.bold())

            if DataScannerViewController.isSupported && DataScannerViewController.isAvailable {
                Button {
                    scanningFor = .garment
                    showScanner = true
                } label: {
                    Label("Escanear marca o lengüeta", systemImage: "camera")
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 10)
                }
                .buttonStyle(.bordered)
            }

            Picker("Categoría", selection: $category) {
                ForEach(categories, id: \.self) {
                    Text(categoryLabels[$0] ?? $0.capitalized).tag($0)
                }
            }
            .pickerStyle(.menu)

            TextField("Modelo o marca (opcional, ej. Nike Air Max)", text: $modelText)
                .textFieldStyle(.roundedBorder)

            Button {
                Task { await analyzeAndAutoSubmit() }
            } label: {
                if isSending {
                    ProgressView().frame(maxWidth: .infinity).padding(.vertical, 10)
                } else {
                    Text("Analizar")
                        .font(.headline)
                        .frame(maxWidth: .infinity)
                        .padding(.vertical, 12)
                }
            }
            .buttonStyle(.borderedProminent)
            .disabled(isSending || parsedPrice == nil)
        }
    }

    private var resultStepView: some View {
        VStack(spacing: 14) {
            verdictBanner

            VStack(alignment: .leading, spacing: 10) {
                Text("Modelo detectado")
                    .font(.caption)
                    .foregroundStyle(.secondary)
                Text(displayModelTitle)
                    .font(.title3.bold())
                if let size = tagReading.size, !size.isEmpty {
                    Text("\(categoryLabels[category] ?? category) · Talla \(size)")
                        .font(.footnote)
                        .foregroundStyle(.secondary)
                }

                Divider()

                HStack {
                    Text("Precio etiqueta Ross")
                        .foregroundStyle(.secondary)
                    Spacer()
                    if tagReading.isClearance {
                        Text("REBAJA ROJA")
                            .font(.caption2.bold())
                            .padding(.horizontal, 8)
                            .padding(.vertical, 3)
                            .background(Color.red.opacity(0.15))
                            .foregroundStyle(.red)
                            .clipShape(Capsule())
                    }
                    Text(parsedPrice != nil ? String(format: "US$%.2f", parsedPrice!) : "Sin leer")
                        .font(.title2.bold())
                }

                if let comp = tagReading.compareAtUSD, comp > 0 {
                    HStack {
                        Text("Compare At (original)")
                            .foregroundStyle(.secondary)
                        Spacer()
                        Text(String(format: "US$%.2f", comp))
                            .strikethrough()
                            .foregroundStyle(.secondary)
                    }
                }
            }
            .padding()
            .background(Color(.secondarySystemBackground))
            .clipShape(RoundedRectangle(cornerRadius: 16))

            if sent {
                Text(statusMessage ?? "✓ Enviado al equipo para aprobación.")
                    .font(.subheadline.weight(.medium))
                    .foregroundStyle(.green)
                    .frame(maxWidth: .infinity)
                    .padding(10)
                    .background(Color.green.opacity(0.12))
                    .clipShape(RoundedRectangle(cornerRadius: 10))
            } else if verdict == .noComprar {
                Text("No se envió para no llenar la bandeja del equipo.")
                    .font(.footnote)
                    .foregroundStyle(.secondary)
                Button("Enviar igual al equipo") {
                    Task { await sendCandidate(auto: false) }
                }
                .buttonStyle(.bordered)
                .disabled(isSending)
            }

            if editingPrice {
                VStack(spacing: 8) {
                    TextField("Precio Ross US$", text: $priceFixText)
                        .keyboardType(.decimalPad)
                        .textFieldStyle(.roundedBorder)
                    Button("Recalcular") {
                        Task { await applyPriceFix() }
                    }
                    .buttonStyle(.borderedProminent)
                }
                .padding()
                .background(Color(.secondarySystemBackground))
                .clipShape(RoundedRectangle(cornerRadius: 12))
            }

            Button {
                resetFlow()
            } label: {
                Text("Escanear otra prenda")
                    .font(.headline)
                    .frame(maxWidth: .infinity)
                    .padding(.vertical, 10)
            }
            .buttonStyle(.borderedProminent)

            HStack(spacing: 24) {
                Button("Repetir fotos") {
                    resetFlow()
                }
                .font(.footnote.weight(.semibold))

                Button(editingPrice ? "Cerrar corrección" : "¿Precio mal? Corregir") {
                    priceFixText = manualPriceText
                    editingPrice.toggle()
                }
                .font(.footnote.weight(.semibold))
            }

            if api.pendingQueueCount > 0 {
                Text("Cola sin señal: \(api.pendingQueueCount) escaneo(s) por subir.")
                    .font(.footnote)
                    .foregroundStyle(.orange)
            }
        }
    }

    @ViewBuilder
    private var verdictBanner: some View {
        let v = verdict ?? .pensarlo
        let config: (title: String, sub: String, color: Color) = {
            switch v {
            case .comprar:
                return ("✅ COMPRAR", "¡Buena oportunidad! Vale la pena llevarlo.", .green)
            case .pensarlo:
                return ("⚠️ PENSARLO", "Margen justo o falta validar. Espera confirmación del equipo.", .orange)
            case .noComprar:
                return ("❌ NO COMPRAR", "Muy caro para revender en Colombia. Mejor déjalo.", .red)
            }
        }()

        VStack(spacing: 4) {
            Text(config.title)
                .font(.title2.bold())
            Text(config.sub)
                .font(.subheadline)
                .multilineTextAlignment(.center)
        }
        .foregroundStyle(config.color)
        .frame(maxWidth: .infinity)
        .padding()
        .background(config.color.opacity(0.13))
        .overlay(
            RoundedRectangle(cornerRadius: 16)
                .stroke(config.color.opacity(0.6), lineWidth: 1.5)
        )
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private var parsedPrice: Double? {
        Double(manualPriceText.replacingOccurrences(of: ",", with: "."))
    }

    private var displayModelTitle: String {
        let label = categoryLabels[category] ?? category.capitalized
        if modelText.trimmingCharacters(in: .whitespaces).isEmpty {
            return "\(manualBrand) · \(label)"
        }
        return "\(manualBrand) · \(modelText)"
    }

    private func computeVerdict(price: Double) -> Verdict {
        let spec = categorySpecs[category] ?? (1.0, nil)
        guard let official = baseOfficialCOP[manualBrand]?[category] else {
            return .pensarlo
        }
        let cfg = Config()
        let item = Item(
            priceUSD: price,
            weightLb: spec.peso,
            trm: 3950,
            comparables: 3,
            dimsIn: spec.dims,
            officialPriceCOP: official,
            discountVsOfficial: cfg.defaultDiscountVsOfficial
        )
        return Engine.evaluate(item, cfg)?.verdict ?? .pensarlo
    }

    private func analyzeAndAutoSubmit() async {
        guard let price = parsedPrice, price > 0 else { return }
        verdict = computeVerdict(price: price)
        sent = false
        statusMessage = nil
        step = .result
        if verdict == .comprar || verdict == .pensarlo {
            await sendCandidate(auto: true)
        }
    }

    private func applyPriceFix() async {
        guard let fixed = Double(priceFixText.replacingOccurrences(of: ",", with: ".")), fixed > 0 else { return }
        manualPriceText = String(format: "%.2f", fixed)
        editingPrice = false
        verdict = computeVerdict(price: fixed)
        if !sent && (verdict == .comprar || verdict == .pensarlo) {
            await sendCandidate(auto: true)
        }
    }

    private func sendCandidate(auto: Bool) async {
        guard let price = parsedPrice, price > 0 else { return }
        isSending = true
        defer { isSending = false }
        let payload = ScanCreatePayload(
            id: UUID().uuidString,
            tienda: "Ross",
            marca: manualBrand.isEmpty ? nil : manualBrand,
            categoria: category,
            modelo: modelText.isEmpty ? nil : modelText,
            talla: tagReading.size,
            upc: tagReading.upc,
            ross_sku: tagReading.rossSKU,
            style_code: tagReading.styleCode,
            is_clearance: tagReading.isClearance,
            precio_usd: price,
            compare_at_usd: tagReading.compareAtUSD,
            trm: 3950,
            live_market: true
        )
        let uploaded = await api.submitOrQueueScan(payload)
        sent = true
        statusMessage = uploaded
            ? "✓ Enviado al equipo para aprobación."
            : "Guardado sin señal en el iPhone. Se subirá automáticamente."
    }

    private func resetFlow() {
        step = .tag
        modelText = ""
        tagReading = TagReading()
        manualPriceText = ""
        verdict = nil
        sent = false
        statusMessage = nil
        editingPrice = false
        priceFixText = ""
    }
}

struct LiveTagScannerSheet: UIViewControllerRepresentable {
    var onCaptured: ([String]) -> Void

    func makeUIViewController(context: Context) -> DataScannerViewController {
        let vc = DataScannerViewController(
            recognizedDataTypes: [.text(), .barcode(symbologies: [.upce, .ean13, .code128])],
            qualityLevel: .accurate,
            recognizesMultipleItems: true,
            isPinchToZoomEnabled: true,
            isHighlightingEnabled: true
        )
        vc.delegate = context.coordinator
        try? vc.startScanning()
        return vc
    }

    func updateUIViewController(_ uiViewController: DataScannerViewController, context: Context) {}

    func makeCoordinator() -> Coordinator { Coordinator(onCaptured: onCaptured) }

    final class Coordinator: NSObject, DataScannerViewControllerDelegate {
        let onCaptured: ([String]) -> Void
        private var sent = false
        init(onCaptured: @escaping ([String]) -> Void) { self.onCaptured = onCaptured }

        func dataScanner(_ dataScanner: DataScannerViewController, didAdd addedItems: [RecognizedItem], allItems: [RecognizedItem]) {
            guard !sent else { return }
            let lines: [String] = allItems.compactMap { item in
                switch item {
                case .text(let t): return t.transcript
                case .barcode(let b): return b.payloadStringValue
                @unknown default: return nil
                }
            }
            let reading = TagParser.parse(lines)
            if reading.priceUSD != nil {
                sent = true
                dataScanner.stopScanning()
                onCaptured(lines)
            }
        }
    }
}
