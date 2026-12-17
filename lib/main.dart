import 'package:flutter/material.dart';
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
                      'Toque: traducir pantalla\nToque doble: traducir área\nMantener: abrir menú'),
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
