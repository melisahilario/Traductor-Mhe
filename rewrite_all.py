#!/usr/bin/env python3
from pathlib import Path

def write_file(path: Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    print(f"✔ Actualizado: {path}")

def main():
    root = Path.cwd()

    # 1. pubspec.yaml
    write_file(root / "pubspec.yaml", """name: gametranslator
description: Traductor de pantalla flotante para juegos (OCR + traducción offline)
publish_to: 'none'
version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  flutter:
    sdk: flutter

flutter:
  uses-material-design: true
""")

    # 2. lib/main.dart
    write_file(root / "lib" / "main.dart", """import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

const _channel = MethodChannel('gametranslator/native');

const Map<String, String> _idiomas = {
  'en': 'Inglés',
  'es': 'Español',
  'fr': 'Francés',
  'de': 'Alemán',
  'it': 'Italiano',
  'pt': 'Portugués',
};

void main() => runApp(const TraductorApp());

class TraductorApp extends StatelessWidget {
  const TraductorApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Traductor',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        colorSchemeSeed: Colors.blue,
        useMaterial3: true,
        scaffoldBackgroundColor: const Color(0xFFF5F5F7),
      ),
      home: const RootPage(),
    );
  }
}

class RootPage extends StatefulWidget {
  const RootPage({super.key});

  @override
  State<RootPage> createState() => _RootPageState();
}

class _RootPageState extends State<RootPage> with WidgetsBindingObserver {
  int _tab = 0;

  bool _overlayOk = false;
  bool _running = false;
  bool _busy = false;
  bool _modelDownloaded = false;

  String _source = 'en';
  String _target = 'es';
  String _mode = 'overlay';
  String _appLang = 'system';
  String _themeMode = 'light';
  String _server = 'direct';
  String _mergeParagraphs = 'off';
  String _copyTranslations = 'off';
  String _shareDialog = 'on';
  bool _batteryIgnore = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _load();
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.resumed) _refresh();
  }

  Future<void> _load() async {
    try {
      final s = Map<String, dynamic>.from(
          await _channel.invokeMethod('getSettings') as Map);
      setState(() {
        _source = s['source'] ?? 'en';
        _target = s['target'] ?? 'es';
        _mode = s['mode'] ?? 'overlay';
        _appLang = s['appLang'] ?? 'system';
        _themeMode = s['themeMode'] ?? 'light';
        _server = s['server'] ?? 'direct';
        _mergeParagraphs = s['mergeParagraphs'] ?? 'off';
        _copyTranslations = s['copyTranslations'] ?? 'off';
        _shareDialog = s['shareDialog'] ?? 'on';
      });
    } catch (_) {}
    await _refresh();
  }

  Future<void> _refresh() async {
    final ok = await _channel.invokeMethod<bool>('hasOverlayPermission') ?? false;
    final run = await _channel.invokeMethod<bool>('isRunning') ?? false;
    final bat = await _channel.invokeMethod<bool>('isIgnoringBattery') ?? false;
    if (mounted) {
      setState(() {
        _overlayOk = ok;
        _running = run;
        _batteryIgnore = bat;
      });
    }
  }

  Future<void> _save() => _channel.invokeMethod('saveSettings', {
        'source': _source,
        'target': _target,
        'mode': _mode,
        'appLang': _appLang,
        'themeMode': _themeMode,
        'server': _server,
        'mergeParagraphs': _mergeParagraphs,
        'copyTranslations': _copyTranslations,
        'shareDialog': _shareDialog,
      });

  void _msg(String text) {
    if (!mounted) return;
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(text)));
  }

  Future<void> _downloadModel() async {
    if (_source == _target) {
      _msg('Elige idiomas distintos');
      return;
    }
    setState(() => _busy = true);
    try {
      await _channel.invokeMethod(
          'downloadModel', {'source': _source, 'target': _target});
      setState(() => _modelDownloaded = true);
      _msg('Idiomas descargados ✔');
    } on PlatformException catch (e) {
      _msg('Error al descargar: ${e.message}');
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  Future<void> _toggle() async {
    if (_running) {
      await _channel.invokeMethod('stopOverlay');
    } else {
      if (_source == _target) {
        _msg('Elige idiomas distintos');
        return;
      }
      if (!_overlayOk) {
        await _channel.invokeMethod('requestOverlayPermission');
        return;
      }
      await _save();
      try {
        final ok = await _channel.invokeMethod<bool>('startOverlay') ?? false;
        if (!ok) _msg('Cancelaste el permiso de captura de pantalla');
      } on PlatformException catch (e) {
        _msg(e.message ?? 'Error al iniciar');
      }
    }
    await Future.delayed(const Duration(milliseconds: 700));
    await _refresh();
  }

  // ------------------------- PANEL INICIO (Guía 4 pasos) -------------------------

  Widget _panelInicio() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        const Text('Iniciar traducción de pantalla',
            style: TextStyle(fontSize: 20, fontWeight: FontWeight.bold)),
        const SizedBox(height: 12),
        _stepCard(
          '1. Toque el botón de inicio en Inicio para solicitar los permisos necesarios.',
          child: Column(
            children: [
              const SizedBox(height: 12),
              GestureDetector(
                onTap: _toggle,
                child: Container(
                  width: 90,
                  height: 90,
                  decoration: const BoxDecoration(
                    color: Colors.blue,
                    shape: BoxShape.circle,
                  ),
                  child: Icon(
                    _running ? Icons.stop : Icons.play_arrow,
                    color: Colors.white,
                    size: 48,
                  ),
                ),
              ),
              const SizedBox(height: 8),
              Text(
                _running
                    ? 'Detener traducción de pantalla'
                    : 'Iniciar traducción de pantalla',
                style: const TextStyle(color: Colors.grey),
              ),
              const SizedBox(height: 12),
            ],
          ),
        ),
        _stepCard(
          '2. Permita que Traducir pantalla se muestre sobre otras aplicaciones.',
          child: Card(
            child: ListTile(
              leading: Icon(
                _overlayOk ? Icons.check_circle : Icons.warning_amber_rounded,
                color: _overlayOk ? Colors.green : Colors.orange,
              ),
              title: const Text('Permiso para mostrar sobre otras apps'),
              subtitle: Text(_overlayOk ? 'Concedido' : 'Falta concederlo'),
              trailing: _overlayOk
                  ? null
                  : FilledButton(
                      onPressed: () =>
                          _channel.invokeMethod('requestOverlayPermission'),
                      child: const Text('Permitir acceso'),
                    ),
            ),
          ),
        ),
        _stepCard(
          '3. Confirme la solicitud de uso compartido de pantalla del sistema.',
          child: const Card(
            child: Padding(
              padding: EdgeInsets.all(16),
              child: Text(
                'Al pulsar el botón de inicio, Android pedirá qué compartir. Elige "Toda la pantalla" y pulsa "Iniciar ahora".',
                style: TextStyle(color: Colors.grey),
              ),
            ),
          ),
        ),
        _stepCard(
          '4. Seleccione los idiomas y use la burbuja flotante para traducir.',
          child: Card(
            child: Column(
              children: [
                ListTile(
                  title: const Text('Origen'),
                  trailing: DropdownButton<String>(
                    value: _source,
                    items: _idiomas.entries
                        .map((e) => DropdownMenuItem(
                            value: e.key, child: Text(e.value)))
                        .toList(),
                    onChanged: _running
                        ? null
                        : (v) {
                            if (v == null) return;
                            setState(() => _source = v);
                            _save();
                          },
                  ),
                ),
                ListTile(
                  title: const Text('Destino'),
                  trailing: DropdownButton<String>(
                    value: _target,
                    items: _idiomas.entries
                        .map((e) => DropdownMenuItem(
                            value: e.key, child: Text(e.value)))
                        .toList(),
                    onChanged: _running
                        ? null
                        : (v) {
                            if (v == null) return;
                            setState(() => _target = v);
                            _save();
                          },
                  ),
                ),
                const ListTile(
                  title: Text('Acciones de la burbuja'),
                  subtitle: Text(
                      'Toque: traducir pantalla\\nToque doble: traducir área\\nMantener: abrir menú'),
                ),
                Padding(
                  padding: const EdgeInsets.all(12),
                  child: Row(
                    children: [
                      Expanded(
                        child: OutlinedButton.icon(
                          onPressed: _busy || _running ? null : _downloadModel,
                          icon: _busy
                              ? const SizedBox(
                                  width: 16,
                                  height: 16,
                                  child: CircularProgressIndicator(strokeWidth: 2))
                              : const Icon(Icons.download),
                          label: const Text('Descargar idiomas'),
                        ),
                      ),
                      const SizedBox(width: 8),
                      Expanded(
                        child: FilledButton(
                          onPressed: _running ? null : _toggle,
                          child: Text(_running ? 'Detener' : 'Traducir'),
                        ),
                      ),
                    ],
                  ),
                ),
              ],
            ),
          ),
        ),
      ],
    );
  }

  Widget _stepCard(String title, {required Widget child}) {
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            child,
          ],
        ),
      ),
    );
  }

  // ------------------------- PANEL TRADUCIR -------------------------

  Widget _panelTraducir() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Column(
              children: [
                Row(
                  children: [
                    Expanded(
                      child: DropdownButton<String>(
                        isExpanded: true,
                        value: _source,
                        items: _idiomas.entries
                            .map((e) => DropdownMenuItem(
                                value: e.key, child: Text(e.value)))
                            .toList(),
                        onChanged: (v) {
                          if (v == null) return;
                          setState(() => _source = v);
                          _save();
                        },
                      ),
                    ),
                    const Padding(
                      padding: EdgeInsets.symmetric(horizontal: 8),
                      child: Icon(Icons.swap_horiz),
                    ),
                    Expanded(
                      child: DropdownButton<String>(
                        isExpanded: true,
                        value: _target,
                        items: _idiomas.entries
                            .map((e) => DropdownMenuItem(
                                value: e.key, child: Text(e.value)))
                            .toList(),
                        onChanged: (v) {
                          if (v == null) return;
                          setState(() => _target = v);
                          _save();
                        },
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 16),
                GestureDetector(
                  onTap: _toggle,
                  child: Container(
                    width: 90,
                    height: 90,
                    decoration: const BoxDecoration(
                      color: Colors.blue,
                      shape: BoxShape.circle,
                    ),
                    child: Icon(
                      _running ? Icons.pause : Icons.play_arrow,
                      color: Colors.white,
                      size: 48,
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                Text(
                  _running
                      ? 'Traduciendo pantalla...'
                      : 'Toque el botón para iniciar la traducción de pantalla',
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.grey),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 8),
        Card(
          child: Column(
            children: [
              ListTile(
                title: const Text('Ajustes generales'),
                trailing: const Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    Text('Más configuraciones', style: TextStyle(color: Colors.grey)),
                    Icon(Icons.chevron_right),
                  ],
                ),
                onTap: () => setState(() => _tab = 2),
              ),
              SwitchListTile(
                title: const Text('Traducción sin conexión'),
                subtitle: const Text('Pro', style: TextStyle(color: Colors.blue)),
                value: false,
                onChanged: null,
              ),
              ListTile(
                title: const Text('Modo cómic'),
                trailing: DropdownButton<String>(
                  value: 'off',
                  items: const [
                    DropdownMenuItem(value: 'off', child: Text('Desactivado')),
                    DropdownMenuItem(value: 'on', child: Text('Activado')),
                  ],
                  onChanged: (_) {},
                ),
              ),
              ListTile(
                title: const Text('Unión de párrafos'),
                trailing: DropdownButton<String>(
                  value: _mergeParagraphs,
                  items: const [
                    DropdownMenuItem(value: 'off', child: Text('Desactivado')),
                    DropdownMenuItem(value: 'on', child: Text('Activado')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _mergeParagraphs = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Text('Compartir pantalla'),
                trailing: DropdownButton<String>(
                  value: 'default',
                  items: const [
                    DropdownMenuItem(value: 'default', child: Text('Predeterminado')),
                  ],
                  onChanged: (_) {},
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  // ------------------------- PANEL AJUSTES -------------------------

  Widget _panelAjustes() {
    return ListView(
      padding: const EdgeInsets.all(16),
      children: [
        Card(
          child: ListTile(
            leading: const Icon(Icons.workspace_premium),
            title: const Text('Mejorar a Pro'),
            trailing: const Icon(Icons.chevron_right),
            onTap: () {},
          ),
        ),
        const Padding(
          padding: EdgeInsets.fromLTRB(16, 16, 16, 4),
          child: Text('Traducción', style: TextStyle(color: Colors.blue)),
        ),
        Card(
          child: Column(
            children: const [
              ListTile(
                title: Text('Burbuja flotante'),
                trailing: Icon(Icons.chevron_right),
              ),
              ListTile(
                title: Text('Traducción a pantalla completa'),
                trailing: Icon(Icons.chevron_right),
              ),
              ListTile(
                title: Text('Traducción de área'),
                trailing: Icon(Icons.chevron_right),
              ),
            ],
          ),
        ),
        const Padding(
          padding: EdgeInsets.fromLTRB(16, 16, 16, 4),
          child: Text('General', style: TextStyle(color: Colors.blue)),
        ),
        Card(
          child: Column(
            children: [
              ListTile(
                title: const Text('Idioma de la app'),
                subtitle: const Text('Elija el idioma utilizado en la aplicación'),
                trailing: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: const [
                    Text('Idioma del sistema'),
                    Icon(Icons.chevron_right),
                  ],
                ),
                onTap: () {},
              ),
              ListTile(
                title: const Text('Modo oscuro'),
                subtitle: const Text('Elija la apariencia de la aplicación'),
                trailing: DropdownButton<String>(
                  value: _themeMode,
                  items: const [
                    DropdownMenuItem(value: 'light', child: Text('Claro')),
                    DropdownMenuItem(value: 'dark', child: Text('Oscuro')),
                    DropdownMenuItem(value: 'system', child: Text('Sistema')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _themeMode = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Row(
                  children: [
                    Text('Servidor de traducción'),
                    SizedBox(width: 6),
                    Icon(Icons.circle, color: Colors.red, size: 10),
                  ],
                ),
                subtitle: const Text('Establecer servidor preferido'),
                trailing: DropdownButton<String>(
                  value: _server,
                  items: const [
                    DropdownMenuItem(value: 'direct', child: Text('Directo')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _server = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Text('Unión de párrafos'),
                subtitle: const Text('Fusionar líneas cercanas antes de la traducción'),
                trailing: DropdownButton<String>(
                  value: _mergeParagraphs,
                  items: const [
                    DropdownMenuItem(value: 'off', child: Text('Desactivado')),
                    DropdownMenuItem(value: 'on', child: Text('Activado')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _mergeParagraphs = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Text('Copiar texto de traducciones'),
                subtitle: const Text(
                    'Toque para copiar la traducción; toque y mantenga presionado para copiar el texto fuente'),
                trailing: DropdownButton<String>(
                  value: _copyTranslations,
                  items: const [
                    DropdownMenuItem(value: 'off', child: Text('Desactivado')),
                    DropdownMenuItem(value: 'on', child: Text('Activado')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _copyTranslations = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Text('Diálogo de permiso para compartir pantalla'),
                subtitle: const Text(
                    'Si se interrumpe el uso compartido de la pantalla, al tocar la burbuja flotante volverá a Inicio y se abrirá automáticamente el diálogo de permiso para compartir pantalla.'),
                trailing: DropdownButton<String>(
                  value: _shareDialog,
                  items: const [
                    DropdownMenuItem(value: 'on', child: Text('Activado')),
                    DropdownMenuItem(value: 'off', child: Text('Desactivado')),
                  ],
                  onChanged: (v) {
                    if (v == null) return;
                    setState(() => _shareDialog = v);
                    _save();
                  },
                ),
              ),
              ListTile(
                title: const Text('Más opciones de traducción'),
                subtitle: const Text('Exclusiones de texto, reemplazos e historial.'),
                trailing: const Icon(Icons.chevron_right),
                onTap: () {},
              ),
            ],
          ),
        ),
        const Padding(
          padding: EdgeInsets.fromLTRB(16, 16, 16, 4),
          child: Text('Otras configuraciones', style: TextStyle(color: Colors.blue)),
        ),
        Card(
          child: Column(
            children: [
              ListTile(
                title: const Row(
                  children: [
                    Text('Ignorar la optimización de la batería'),
                    SizedBox(width: 6),
                    Icon(Icons.circle, color: Colors.red, size: 10),
                  ],
                ),
                subtitle: const Text(
                    'Evita que desaparezca la ventana flotante, que falle la traducción en segundo plano o que la aplicación se cierre inesperadamente'),
                trailing: TextButton(
                  onPressed: () => _channel.invokeMethod('requestIgnoreBattery'),
                  child: Text(_batteryIgnore ? 'OK' : 'Ajustes'),
                ),
              ),
              ListTile(
                title: const Text('Permisos de aplicaciones'),
                subtitle: const Text('Administrar permisos en la configuración del sistema'),
                trailing: TextButton(
                  onPressed: () => _channel.invokeMethod('openAppSettings'),
                  child: const Text('Abrir'),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final pages = [_panelInicio(), _panelTraducir(), _panelAjustes()];
    return Scaffold(
      appBar: AppBar(
        title: Text(_tab == 2
            ? 'Ajustes'
            : _tab == 1
                ? 'Traducir pantalla'
                : 'Iniciar traducción de pantalla'),
        actions: [
          if (_tab == 1 || _tab == 0)
            IconButton(
              icon: const Icon(Icons.help_outline),
              onPressed: () {},
            ),
        ],
      ),
      body: pages[_tab],
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(icon: Icon(Icons.home), label: 'Inicio'),
          NavigationDestination(icon: Icon(Icons.translate), label: 'Traducir'),
          NavigationDestination(icon: Icon(Icons.tune), label: 'Ajustes'),
        ],
      ),
    );
  }
}
""")

    # 3. AndroidManifest.xml
    write_file(root / "native_android" / "AndroidManifest.xml", """<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />
    <uses-permission android:name="android.permission.SYSTEM_ALERT_WINDOW" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE" />
    <uses-permission android:name="android.permission.FOREGROUND_SERVICE_MEDIA_PROJECTION" />
    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />
    <uses-permission android:name="android.permission.REQUEST_IGNORE_BATTERY_OPTIMIZATIONS" />

    <application
        android:label="Traductor"
        android:name="${applicationName}"
        android:icon="@mipmap/ic_launcher">

        <activity
            android:name=".MainActivity"
            android:exported="true"
            android:launchMode="singleTop"
            android:taskAffinity=""
            android:theme="@style/LaunchTheme"
            android:configChanges="orientation|keyboardHidden|keyboard|screenSize|smallestScreenSize|locale|layoutDirection|fontScale|screenLayout|density|uiMode"
            android:hardwareAccelerated="true"
            android:windowSoftInputMode="adjustResize">
            <meta-data
                android:name="io.flutter.embedding.android.NormalTheme"
                android:resource="@style/NormalTheme" />
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>

        <service
            android:name=".OverlayService"
            android:exported="false"
            android:foregroundServiceType="mediaProjection" />

        <meta-data
            android:name="flutterEmbedding"
            android:value="2" />
    </application>
</manifest>
""")

    # 4. MainActivity.kt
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
        // 1. Arrancar servicio foreground vacío antes de pedir MediaProjection
        val preIntent = Intent(this, OverlayService::class.java).apply {
            action = OverlayService.ACTION_PREPARE
        }
        ContextCompat.startForegroundService(this, preIntent)

        // 2. Pedir captura de pantalla al sistema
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

    # 5. OverlayService.kt (versión defensiva estable)
    write_file(root / "native_android" / "kotlin" / "com" / "melisa" / "gametranslator" / "OverlayService.kt", '''package com.melisa.gametranslator

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.Bitmap
import android.graphics.Color
import android.graphics.PixelFormat
import android.graphics.drawable.GradientDrawable
import android.hardware.display.DisplayManager
import android.hardware.display.VirtualDisplay
import android.media.Image
import android.media.ImageReader
import android.media.projection.MediaProjection
import android.media.projection.MediaProjectionManager
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.IBinder
import android.os.Looper
import android.text.TextUtils
import android.util.DisplayMetrics
import android.util.Log
import android.util.TypedValue
import android.view.Display
import android.view.Gravity
import android.view.MotionEvent
import android.view.View
import android.view.ViewGroup
import android.view.ViewTreeObserver
import android.view.WindowManager
import android.widget.FrameLayout
import android.widget.TextView
import android.widget.Toast
import com.google.android.gms.tasks.Tasks
import com.google.mlkit.common.model.DownloadConditions
import com.google.mlkit.nl.translate.TranslateLanguage
import com.google.mlkit.nl.translate.Translation
import com.google.mlkit.nl.translate.Translator
import com.google.mlkit.nl.translate.TranslatorOptions
import com.google.mlkit.vision.common.InputImage
import com.google.mlkit.vision.text.Text
import com.google.mlkit.vision.text.TextRecognition
import com.google.mlkit.vision.text.latin.TextRecognizerOptions
import kotlin.math.abs
import kotlin.math.max

fun buildTranslator(source: String, target: String): Translator {
    val s = TranslateLanguage.fromLanguageTag(source) ?: TranslateLanguage.ENGLISH
    val t = TranslateLanguage.fromLanguageTag(target) ?: TranslateLanguage.SPANISH
    return Translation.getClient(
        TranslatorOptions.Builder().setSourceLanguage(s).setTargetLanguage(t).build()
    )
}

class OverlayService : Service() {

    companion object {
        const val ACTION_PREPARE = "gametranslator.PREPARE"
        const val ACTION_START = "gametranslator.START"
        const val ACTION_STOP = "gametranslator.STOP"
        const val EXTRA_RESULT_CODE = "resultCode"
        const val EXTRA_DATA = "data"
        private const val TAG = "OverlayService"
        private const val CHANNEL_ID = "traductor"
        private const val LABEL_IDLE = "文A"
        private const val LABEL_BUSY = "…"
        private const val LABEL_CLOSE = "✕"
        private const val CAPTURE_TIMEOUT_MS = 6000L

        @Volatile
        var running = false
    }

    private lateinit var wm: WindowManager
    private val main = Handler(Looper.getMainLooper())
    private var captureThread: HandlerThread? = null
    private var captureHandler: Handler? = null

    private var projection: MediaProjection? = null
    private var virtualDisplay: VirtualDisplay? = null
    private var imageReader: ImageReader? = null
    private var capW = 0
    private var capH = 0

    private var button: TextView? = null
    private var buttonParams: WindowManager.LayoutParams? = null
    private var overlayRoot: FrameLayout? = null

    private var busy = false
    private var showing = false
    private var waitingForFrame = false
    private var timeoutRunnable: Runnable? = null

    private var translator: Translator? = null
    private var translatorKey = ""
    private val recognizer by lazy {
        TextRecognition.getClient(TextRecognizerOptions.DEFAULT_OPTIONS)
    }

    private val projectionCallback = object : MediaProjection.Callback() {
        override fun onStop() {
            Log.w(TAG, "MediaProjection detenido por el sistema")
            main.post { stopSelf() }
        }
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onCreate() {
        super.onCreate()
        wm = getSystemService(WINDOW_SERVICE) as WindowManager
        captureThread = HandlerThread("CaptureThread").also { it.start() }
        captureHandler = Handler(captureThread!!.looper)
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        val action = intent?.action
        if (action == ACTION_STOP) {
            stopSelf()
            return START_NOT_STICKY
        }

        // Obligatorio: foreground antes de MediaProjection
        startAsForeground()

        if (action == ACTION_PREPARE) {
            return START_STICKY
        }

        if (projection != null) return START_STICKY

        val data = readProjectionData(intent)
        val resultCode = intent?.getIntExtra(EXTRA_RESULT_CODE, 0) ?: 0
        if (data == null) {
            Log.e(TAG, "No se recibió data de MediaProjection")
            stopSelf()
            return START_NOT_STICKY
        }

        // Retraso para asegurar estado foreground
        main.postDelayed({
            try {
                val mpm = getSystemService(MEDIA_PROJECTION_SERVICE) as MediaProjectionManager
                projection = mpm.getMediaProjection(resultCode, data)
                if (projection == null) {
                    throw IllegalStateException("MediaProjection nulo")
                }
                projection?.registerCallback(projectionCallback, main)
                setupCapture()
                createButton()
                running = true
                Log.d(TAG, "Servicio iniciado correctamente")
            } catch (e: Throwable) {
                Log.e(TAG, "Error al iniciar captura: ${e.message}", e)
                Toast.makeText(this, "Error al iniciar captura: ${e.message}", Toast.LENGTH_LONG).show()
                stopSelf()
            }
        }, 500L)

        return START_STICKY
    }

    @Suppress("DEPRECATION")
    private fun readProjectionData(i: Intent?): Intent? =
        if (Build.VERSION.SDK_INT >= 33) i?.getParcelableExtra(EXTRA_DATA, Intent::class.java)
        else i?.getParcelableExtra(EXTRA_DATA)

    private fun startAsForeground() {
        val nm = getSystemService(NotificationManager::class.java)
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(
                NotificationChannel(CHANNEL_ID, "Traductor", NotificationManager.IMPORTANCE_LOW)
            )
        }
        val stopIntent = PendingIntent.getService(
            this, 0,
            Intent(this, OverlayService::class.java).setAction(ACTION_STOP),
            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
        )
        val builder = if (Build.VERSION.SDK_INT >= 26) Notification.Builder(this, CHANNEL_ID)
        else Notification.Builder(this)
        val notification = builder
            .setSmallIcon(android.R.drawable.ic_dialog_info)
            .setContentTitle("Traductor activo")
            .setContentText("Toca para detenerlo")
            .setContentIntent(stopIntent)
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 29) {
            startForeground(1, notification, ServiceInfo.FOREGROUND_SERVICE_TYPE_MEDIA_PROJECTION)
        } else {
            startForeground(1, notification)
        }
    }

    @Suppress("DEPRECATION")
    private fun readScreen(): IntArray {
        val dm = getSystemService(DISPLAY_SERVICE) as DisplayManager
        val display = dm.getDisplay(Display.DEFAULT_DISPLAY)
        val m = DisplayMetrics()
        display.getRealMetrics(m)
        return intArrayOf(m.widthPixels, m.heightPixels, m.densityDpi)
    }

    private fun setupCapture() {
        val (w, h, dpi) = readScreen()
        capW = w
        capH = h
        imageReader = ImageReader.newInstance(w, h, PixelFormat.RGBA_8888, 2)
        imageReader?.setOnImageAvailableListener({ reader ->
            try {
                val img = reader.acquireLatestImage() ?: return@setOnImageAvailableListener
                if (!waitingForFrame) {
                    img.close()
                    return@setOnImageAvailableListener
                }
                waitingForFrame = false
                timeoutRunnable?.let { main.removeCallbacks(it) }
                timeoutRunnable = null
                val bmp = imageToBitmap(img)
                main.post {
                    busy = false
                    recognize(bmp)
                }
            } catch (e: Throwable) {
                Log.e(TAG, "Error en OnImageAvailable: ${e.message}", e)
                main.post { abort("Error al procesar captura") }
            }
        }, captureHandler)

        virtualDisplay = projection!!.createVirtualDisplay(
            "traductor", w, h, dpi,
            DisplayManager.VIRTUAL_DISPLAY_FLAG_AUTO_MIRROR,
            imageReader!!.surface, null, captureHandler
        )
    }

    private fun imageToBitmap(img: Image): Bitmap {
        val w = img.width
        val h = img.height
        val plane = img.planes[0]
        val pixelStride = plane.pixelStride
        val rowPadding = plane.rowStride - pixelStride * w
        val bmp = Bitmap.createBitmap(w + rowPadding / pixelStride, h, Bitmap.Config.ARGB_8888)
        bmp.copyPixelsFromBuffer(plane.buffer)
        img.close()
        if (rowPadding == 0) return bmp
        val cropped = Bitmap.createBitmap(bmp, 0, 0, w, h)
        bmp.recycle()
        return cropped
    }

    private fun dp(v: Int): Int = (v * resources.displayMetrics.density).toInt()

    private fun setLabel(label: String) {
        main.post { button?.text = label }
    }

    private fun createButton() {
        val size = dp(52)
        val tv = TextView(this).apply {
            text = LABEL_IDLE
            setTextColor(Color.WHITE)
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 16f)
            gravity = Gravity.CENTER
            background = GradientDrawable().apply {
                shape = GradientDrawable.OVAL
                setColor(0xDD6750A4.toInt())
            }
            elevation = dp(6).toFloat()
        }
        val lp = WindowManager.LayoutParams(
            size, size,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT
        ).apply {
            gravity = Gravity.TOP or Gravity.START
            x = dp(8)
            y = dp(200)
        }

        tv.setOnTouchListener(object : View.OnTouchListener {
            var startX = 0
            var startY = 0
            var touchX = 0f
            var touchY = 0f
            var moved = false

            override fun onTouch(v: View, e: MotionEvent): Boolean {
                when (e.action) {
                    MotionEvent.ACTION_DOWN -> {
                        startX = lp.x
                        startY = lp.y
                        touchX = e.rawX
                        touchY = e.rawY
                        moved = false
                    }
                    MotionEvent.ACTION_MOVE -> {
                        val dx = (e.rawX - touchX).toInt()
                        val dy = (e.rawY - touchY).toInt()
                        if (abs(dx) > dp(6) || abs(dy) > dp(6)) moved = true
                        if (moved) {
                            lp.x = startX + dx
                            lp.y = startY + dy
                            wm.updateViewLayout(v, lp)
                        }
                    }
                    MotionEvent.ACTION_UP -> if (!moved) onButtonTap()
                }
                return true
            }
        })

        wm.addView(tv, lp)
        button = tv
        buttonParams = lp
    }

    private fun bringButtonToFront() {
        val b = button ?: return
        val lp = buttonParams ?: return
        try {
            wm.removeView(b)
            wm.addView(b, lp)
        } catch (_: Exception) {}
    }

    private fun onButtonTap() {
        Log.d(TAG, "Botón pulsado: busy=$busy showing=$showing waiting=$waitingForFrame")
        if (busy || waitingForFrame) return
        if (showing) {
            clearOverlay()
            return
        }
        translateScreen()
    }

    private fun translateScreen() {
        if (imageReader == null) {
            abort("La captura no está lista. Reinicia el traductor.")
            return
        }
        busy = true
        waitingForFrame = true
        setLabel(LABEL_BUSY)

        val timeout = Runnable {
            if (waitingForFrame) {
                waitingForFrame = false
                abort("Tiempo de captura agotado. Intenta de nuevo.")
            }
        }
        timeoutRunnable = timeout
        main.postDelayed(timeout, CAPTURE_TIMEOUT_MS)

        // Forzar adquisición de frame en hilo de captura
        captureHandler?.post {
            try {
                imageReader?.acquireLatestImage()?.close()
            } catch (_: Throwable) {}
        }
    }

    private fun recognize(bmp: Bitmap) {
        recognizer.process(InputImage.fromBitmap(bmp, 0))
            .addOnSuccessListener { text ->
                bmp.recycle()
                val blocks = text.textBlocks.filter { b ->
                    b.boundingBox != null && b.text.length >= 2 && b.text.any { it.isLetter() }
                }
                if (blocks.isEmpty()) {
                    abort("No encontré texto en pantalla")
                } else {
                    translateBlocks(blocks)
                }
            }
            .addOnFailureListener { e ->
                bmp.recycle()
                abort("Error de OCR: ${e.message}")
            }
    }

    private fun translateBlocks(blocks: List<Text.TextBlock>) {
        val p = getSharedPreferences("gt_prefs", MODE_PRIVATE)
        val source = p.getString("source", "en") ?: "en"
        val target = p.getString("target", "es") ?: "es"
        val mode = p.getString("mode", "overlay") ?: "overlay"
        if (source == target) {
            abort("Elige idiomas distintos en la app")
            return
        }
        val key = "$source>$target"
        if (key != translatorKey) {
            translator?.close()
            translator = buildTranslator(source, target)
            translatorKey = key
        }
        val tr = translator ?: return
        tr.downloadModelIfNeeded(DownloadConditions.Builder().build())
            .addOnSuccessListener {
                val tasks = blocks.map { tr.translate(it.text.replace("\\n", " ")) }
                Tasks.whenAllSuccess<String>(tasks)
                    .addOnSuccessListener { results -> showTranslations(blocks, results, mode) }
                    .addOnFailureListener { e -> abort("Error al traducir: ${e.message}") }
            }
            .addOnFailureListener {
                abort("No se pudo descargar el idioma (¿hay internet?)")
            }
    }

    private fun abort(msg: String) {
        busy = false
        waitingForFrame = false
        timeoutRunnable?.let { main.removeCallbacks(it) }
        timeoutRunnable = null
        main.post { setLabel(LABEL_IDLE) }
        Toast.makeText(this, msg, Toast.LENGTH_SHORT).show()
    }

    private fun showTranslations(blocks: List<Text.TextBlock>, results: List<String>, mode: String) {
        clearOverlay()
        val root = FrameLayout(this)
        val lp = WindowManager.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.MATCH_PARENT,
            WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE or
                WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE or
                WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN or
                WindowManager.LayoutParams.FLAG_LAYOUT_NO_LIMITS,
            PixelFormat.TRANSLUCENT
        )
        lp.gravity = Gravity.TOP or Gravity.START
        lp.alpha = 0.8f
        if (Build.VERSION.SDK_INT >= 28) {
            lp.layoutInDisplayCutoutMode =
                WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES
        }
        wm.addView(root, lp)
        overlayRoot = root

        root.viewTreeObserver.addOnGlobalLayoutListener(object : ViewTreeObserver.OnGlobalLayoutListener {
            override fun onGlobalLayout() {
                root.viewTreeObserver.removeOnGlobalLayoutListener(this)
                val loc = IntArray(2)
                root.getLocationOnScreen(loc)
                if (mode == "box") populateBox(root, results)
                else populateOverlay(root, blocks, results, loc[0], loc[1])
            }
        })

        showing = true
        busy = false
        setLabel(LABEL_CLOSE)
        bringButtonToFront()
    }

    private fun populateOverlay(
        root: FrameLayout,
        blocks: List<Text.TextBlock>,
        results: List<String>,
        offX: Int,
        offY: Int
    ) {
        for (i in blocks.indices) {
            val box = blocks[i].boundingBox ?: continue
            val tv = TextView(this).apply {
                text = results.getOrElse(i) { "" }
                setTextColor(Color.WHITE)
                setBackgroundColor(0xF2101010.toInt())
                setPadding(dp(4), dp(2), dp(4), dp(2))
                gravity = Gravity.CENTER_VERTICAL
                if (Build.VERSION.SDK_INT >= 26) {
                    setAutoSizeTextTypeUniformWithConfiguration(8, 22, 1, TypedValue.COMPLEX_UNIT_SP)
                } else {
                    setTextSize(TypedValue.COMPLEX_UNIT_SP, 13f)
                }
            }
            val params = FrameLayout.LayoutParams(
                max(box.width() + dp(8), dp(60)),
                max(box.height() + dp(4), dp(24))
            )
            params.leftMargin = box.left - offX - dp(4)
            params.topMargin = box.top - offY - dp(2)
            root.addView(tv, params)
        }
    }

    private fun populateBox(root: FrameLayout, results: List<String>) {
        val tv = TextView(this).apply {
            text = results.joinToString("\\n\\n")
            setTextColor(Color.WHITE)
            setBackgroundColor(0xF2000000.toInt())
            setTextSize(TypedValue.COMPLEX_UNIT_SP, 18f)
            setPadding(dp(14), dp(12), dp(14), dp(12))
            maxLines = 12
            ellipsize = TextUtils.TruncateAt.END
        }
        val params = FrameLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT,
            ViewGroup.LayoutParams.WRAP_CONTENT,
            Gravity.BOTTOM
        )
        params.leftMargin = dp(16)
        params.rightMargin = dp(16)
        params.bottomMargin = dp(24)
        root.addView(tv, params)
    }

    private fun clearOverlay() {
        overlayRoot?.let {
            try {
                wm.removeView(it)
            } catch (_: Exception) {}
        }
        overlayRoot = null
        showing = false
        setLabel(LABEL_IDLE)
    }

    override fun onDestroy() {
        running = false
        waitingForFrame = false
        timeoutRunnable?.let { main.removeCallbacks(it) }
        timeoutRunnable = null
        main.removeCallbacksAndMessages(null)
        clearOverlay()
        button?.let {
            try {
                wm.removeView(it)
            } catch (_: Exception) {}
        }
        button = null
        virtualDisplay?.release()
        virtualDisplay = null
        imageReader?.close()
        imageReader = null
        projection?.let {
            try {
                it.unregisterCallback(projectionCallback)
                it.stop()
            } catch (_: Exception) {}
        }
        projection = null
        translator?.close()
        translator = null
        recognizer.close()
        captureThread?.quitSafely()
        super.onDestroy()
    }
}
''')

    # 6. Workflow build.yml (sin cambios)
    write_file(root / ".github" / "workflows" / "build.yml", """name: Build APK

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/setup-java@v4
        with:
          distribution: temurin
          java-version: '17'

      - uses: subosito/flutter-action@v2
        with:
          channel: stable
          cache: true

      - name: Generar proyecto Android
        run: flutter create --platforms=android --org com.melisa --project-name gametranslator .

      - name: Copiar manifest y código nativo
        run: |
          cp native_android/AndroidManifest.xml android/app/src/main/AndroidManifest.xml
          mkdir -p android/app/src/main/kotlin/com/melisa/gametranslator
          cp native_android/kotlin/com/melisa/gametranslator/*.kt android/app/src/main/kotlin/com/melisa/gametranslator/

      - name: Añadir dependencias de ML Kit y minSdk 26
        run: |
          GRADLE_FILE=$(ls android/app/build.gradle.kts android/app/build.gradle 2>/dev/null | head -n 1)
          echo "Editando $GRADLE_FILE"
          sed -E -i 's/minSdk(Version)?[[:space:]]*=?[[:space:]]*flutter\\.minSdkVersion/minSdk = 26/' "$GRADLE_FILE"
          cat >> "$GRADLE_FILE" <<'EOF'

          dependencies {
              implementation("com.google.mlkit:text-recognition:16.0.1")
              implementation("com.google.mlkit:translate:17.0.3")
              implementation("com.google.android.gms:play-services-tasks:18.2.0")
          }
          EOF
          grep -n "minSdk" "$GRADLE_FILE"

      - run: flutter pub get

      - name: Compilar APK
        run: flutter build apk --release --no-shrink

      - uses: actions/upload-artifact@v4
        with:
          name: traductor-apk
          path: build/app/outputs/flutter-apk/app-release.apk
""")

    print("\\n✅ Proyecto completo reescrito con flujo guiado de 4 pasos y captura estable.")

if __name__ == "__main__":
    main()
