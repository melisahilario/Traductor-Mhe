#!/usr/bin/env python3
from pathlib import Path

def main():
    root = Path.cwd()
    gradle_file = None
    for name in ["android/app/build.gradle.kts", "android/app/build.gradle"]:
        p = root / name
        if p.exists():
            gradle_file = p
            break

    if gradle_file is None:
        print("❌ No se encontró build.gradle")
        return

    content = gradle_file.read_text(encoding="utf-8")

    # Crear reglas de ProGuard
    rules = """
# Mantener ML Kit para que R8 no elimine constructores usados por reflexión
-keep class com.google.mlkit.** { *; }
-keep class com.google.android.gms.internal.mlkit_vision_text.** { *; }
-keep class com.google.android.gms.internal.mlkit_vision_common.** { *; }
-dontwarn com.google.mlkit.**
"""

    # Determinar si es Kotlin DSL o Groovy
    is_kts = gradle_file.suffix == ".kts"

    if is_kts:
        # En build.gradle.kts, añadir proguardFiles en release
        if "proguardFiles" not in content:
            # Buscar bloque release y añadir proguardFiles
            old = "release {"
            new = """release {
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro"
            )"""
            if old in content:
                content = content.replace(old, new, 1)
    else:
        # En Groovy, añadir proguardFiles
        if "proguardFiles" not in content:
            old = "release {"
            new = """release {
            proguardFiles getDefaultProguardFile('proguard-android-optimize.txt'), 'proguard-rules.pro'"""
            if old in content:
                content = content.replace(old, new, 1)

    gradle_file.write_text(content, encoding="utf-8")
    print(f"✔ Actualizado: {gradle_file}")

    # Crear archivo proguard-rules.pro
    proguard_path = root / "android" / "app" / "proguard-rules.pro"
    proguard_path.write_text(rules.strip(), encoding="utf-8")
    print(f"✔ Creado: {proguard_path}")

    print("\n✅ Reglas de ProGuard añadidas para proteger ML Kit de R8.")

if __name__ == "__main__":
    main()
