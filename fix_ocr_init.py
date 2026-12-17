#!/usr/bin/env python3
from pathlib import Path

def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"✔ Actualizado: {path}")

def main():
    root = Path.cwd()

    # Leer el OverlayService.kt actual y añadir la inicialización de ML Kit
    service_path = root / "native_android" / "kotlin" / "com" / "melisa" / "gametranslator" / "OverlayService.kt"
    content = service_path.read_text(encoding="utf-8")

    # 1. Añadir el import de MlKitContext si no existe
    if "import com.google.mlkit.common.sdkinternal.MlKitContext" not in content:
        content = content.replace(
            "import com.google.mlkit.common.model.DownloadConditions",
            "import com.google.mlkit.common.model.DownloadConditions\nimport com.google.mlkit.common.sdkinternal.MlKitContext"
        )

    # 2. Añadir la inicialización en onCreate() antes de crear el recognizer
    old_oncreate = """    override fun onCreate() {
        super.onCreate()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        captureThread = HandlerThread("CaptureThread").also { it.start() }
        captureHandler = Handler(captureThread!!.looper)
    }"""

    new_oncreate = """    override fun onCreate() {
        super.onCreate()
        // Inicializar ML Kit en este proceso (el servicio corre en un proceso separado)
        try {
            MlKitContext.initializeIfNeeded(applicationContext)
        } catch (e: Throwable) {
            Log.e(TAG, "Fallo al inicializar ML Kit en OverlayService: ${e.message}", e)
        }
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        captureThread = HandlerThread("CaptureThread").also { it.start() }
        captureHandler = Handler(captureThread!!.looper)
    }"""

    if old_oncreate in content:
        content = content.replace(old_oncreate, new_oncreate)
    else:
        print("⚠ No se encontró el bloque onCreate() esperado. Verifica manualmente.")
        return

    service_path.write_text(content, encoding="utf-8")
    print(f"✔ Actualizado: {service_path}")

    print("\\n✅ OverlayService.kt actualizado con inicialización de ML Kit.")

if __name__ == "__main__":
    main()

