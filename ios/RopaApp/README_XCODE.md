# Cómo compilar `RopaApp` en Xcode (Mac)

1. Abrir **Xcode 15+** en la Mac → *File › New › Project › iOS App* (`Product Name: RopaApp`, *Interface: SwiftUI*, *Minimum Deployments: iOS 17.0*).
2. Agregar paquete local: *File › Add Package Dependencies… › Add Local…* y seleccionar la carpeta `ios/RopaCore`.
3. Arrastrar al target de la app los archivos fuente de `ios/RopaApp/` (`RopaApp.swift`, `Models/`, `Services/`, `Views/`), reemplazando el `ContentView.swift` por defecto.
4. En *Signing & Capabilities › Info*: añadir permiso `NSCameraUsageDescription` (*"Necesario para leer precios y códigos de barras en las etiquetas de la tienda"*).
5. Verificar en la Mac que el motor lógico compartido pasa antes de compilar:
   ```bash
   cd ios/RopaCore
   swift run RopaCoreCheck ../../fixtures/casos.json
   ```
6. Subir a **TestFlight** para los 3 usuarios (1 compradora + 2 admins). En `ApiClient.swift`, configurar la URL pública HTTPS de FastAPI (o la IP local durante pruebas).
