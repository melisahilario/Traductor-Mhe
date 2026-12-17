#!/usr/bin/env python3
from pathlib import Path

def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"✔ Actualizado: {path}")

def main():
    root = Path.cwd()

    # Actualizar MainActivity.kt con inicialización explícita de ML Kit
    write_file(root / "native_android" / "kotlin" / "com" / "melisa" / "gametranslator" / "MainActivity.kt", '''package com.melisa.gametranslator

import android.Manifest
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.content.SharedPreferences
import android.content.pm.PackageManager
import android.media.projection.MediaProjectionManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.os.PowerManager
import android.provider.Settings
import androidx.core.content.ContextCompat
import com.google.mlkit.common.model.DownloadConditions
import com.google.mlkit.common.sdkinternal.MlKitContext
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel

class MainActivity : FlutterActivity() {

    private val channelName = "gametranslator/native"
    private val reqProjection = 1001
    private val reqNotifications = 1002
    private var pendingResult: MethodChannel.Result? = null

    private fun prefs(): SharedPreferences =
        getSharedPreferences("gt_prefs", Context.MODE_PRIVATE)

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)

        // Inicializar ML Kit explícitamente antes de cualquier uso
        try {
            MlKitContext.initializeIfNeeded(applicationContext)
        } catch (e: Exception) {
            // Si falla, continuar; ML Kit podría auto-inicializarse después
        }

        if (Build.VERSION.SDK_INT >= 33 &&
            checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED
        ) {
            requestPermissions(arrayOf(Manifest.permission.POST_NOTIFICATIONS), reqNotifications)
        }
    }

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)
        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, channelName)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "hasOverlayPermission" -> result.success(Settings.canDrawOverlays(this))
                    "requestOverlayPermission" -> {
                        startActivity(
                            Intent(
                                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                                Uri.parse("package:$packageName")
                            )
                        )
                        result.success(null)
                    }
                    "isIgnoringBattery" -> {
                        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
                        result.success(pm.isIgnoringBatteryOptimizations(packageName))
                    }
                    "requestIgnoreBattery" -> {
                        val pm = getSystemService(Context.POWER_SERVICE) as PowerManager
                        if (!pm.isIgnoringBatteryOptimizations(packageName)) {
                            val intent = Intent(Settings.ACTION_REQUEST_IGNORE_BATTERY_OPTIMIZATIONS)
                            intent.data = Uri.parse("package:$packageName")
                            startActivity(intent)
                        }
                        result.success(null)
                    }
                    "openAppSettings" -> {
                        startActivity(
                            Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS)
                                .setData(Uri.parse("package:$packageName"))
                        )
                        result.success(null)
                    }
                    "getSettings" -> {
                        val p = prefs()
                        result.success(
                            mapOf(
                                "source" to (p.getString("source", "en") ?: "en"),
                                "target" to (p.getString("target", "es") ?: "es"),
                                "mode" to (p.getString("mode", "overlay") ?: "overlay"),
                                "appLang" to (p.getString("appLang", "system") ?: "system"),
                                "themeMode" to (p.getString("themeMode", "light") ?: "light"),
                                "server" to (p.getString("server", "direct") ?: "direct"),
                                "mergeParagraphs" to (p.getString("mergeParagraphs", "off") ?: "off"),
                                "copyTranslations" to (p.getString("copyTranslations", "off") ?: "off"),
                                "shareDialog" to (p.getString("shareDialog", "on") ?: "on")
                            )
                        )
                    }
                    "saveSettings" -> {
                        prefs().edit()
                            .putString("source", call.argument<String>("source") ?: "en")
                            .putString("target", call.argument<String>("target") ?: "es")
                            .putString("mode", call.argument<String>("mode") ?: "overlay")
                            .putString("appLang", call.argument<String>("appLang") ?: "system")
                            .putString("themeMode", call.argument<String>("themeMode") ?: "light")
                            .putString("server", call.argument<String>("server") ?: "direct")
                            .putString("mergeParagraphs", call.argument<String>("mergeParagraphs") ?: "off")
                            .putString("copyTranslations", call.argument<String>("copyTranslations") ?: "off")
                            .putString("shareDialog", call.argument<String>("shareDialog") ?: "on")
                            .apply()
                        result.success(true)
                    }
                    "downloadModel" -> {
                        val source = call.argument<String>("source") ?: "en"
                        val target = call.argument<String>("target") ?: "es"
                        try {
                            val translator = buildTranslator(source, target)
                            translator.downloadModelIfNeeded(DownloadConditions.Builder().build())
                                .addOnSuccessListener {
                                    translator.close()
                                    result.success("ok")
                                }
                                .addOnFailureListener { e ->
                                    translator.close()
                                    result.error("DOWNLOAD", e.message, null)
                                }
                        } catch (e: Exception) {
                            result.error("DOWNLOAD", "Error al crear traductor: ${e.message}", null)
                        }
                    }
                    "startOverlay" -> startProjection(result)
                    "stopOverlay" -> {
                        stopService(Intent(this, OverlayService::class.java))
                        result.success(true)
                    }
                    "isRunning" -> result.success(OverlayService.running)
                    else -> result.notImplemented()
                }
            }
    }

    private fun startProjection(result: MethodChannel.Result) {
        if (!Settings.canDrawOverlays(this)) {
            result.error("NO_OVERLAY", "Falta el permiso para mostrar sobre otras apps", null)
            return
        }
        val preIntent = Intent(this, OverlayService::class.java).apply {
            action = OverlayService.ACTION_PREPARE
        }
        ContextCompat.startForegroundService(this, preIntent)

        val mpm = getSystemService(Context.MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
        pendingResult = result
        startActivityForResult(mpm.createScreenCaptureIntent(), reqProjection)
    }

    @Deprecated("Deprecated in Java")
    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        if (requestCode == reqProjection) {
            val res = pendingResult
            pendingResult = null
            if (resultCode == Activity.RESULT_OK && data != null) {
                val svc = Intent(this, OverlayService::class.java).apply {
                    action = OverlayService.ACTION_START
                    putExtra(OverlayService.EXTRA_RESULT_CODE, resultCode)
                    putExtra(OverlayService.EXTRA_DATA, data)
                }
                ContextCompat.startForegroundService(this, svc)
                res?.success(true)
            } else {
                stopService(Intent(this, OverlayService::class.java))
                res?.success(false)
            }
            return
        }
        @Suppress("DEPRECATION")
        super.onActivityResult(requestCode, resultCode, data)
    }
}
''')

    print("\\n✅ MainActivity.kt actualizado con inicialización explícita de ML Kit.")

if __name__ == "__main__":
    main()
