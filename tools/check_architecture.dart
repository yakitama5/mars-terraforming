import 'dart:io';

/// Usage: dart run tools/check_architecture.dart [project root]
void main(List<String> arguments) {
  final violations = findArchitectureViolations(
    Directory(arguments.isEmpty ? '.' : arguments.first),
  );
  if (violations.isNotEmpty) {
    violations.forEach(stderr.writeln);
    exit(1);
  }
  stdout.writeln('Layer dependencies OK');
}

/// Forbidden targets per layer. Entries ending in `/` are lib directories;
/// others are external libraries matched by prefix.
const _layerRules = <String, List<String>>{
  'domain': [
    'package:flutter',
    'dart:io',
    'application/',
    'infrastructure/',
    'presentation/',
    'widgets/',
    'rendering/',
  ],
  'application': [
    'infrastructure/',
    'presentation/',
    'widgets/',
    'rendering/',
    'package:flutter_scene',
  ],
  'infrastructure': ['application/', 'presentation/', 'widgets/', 'rendering/'],
  'rendering': ['application/', 'infrastructure/', 'domain/'],
  'presentation': ['infrastructure/', 'package:flutter_scene'],
  'widgets': ['infrastructure/', 'package:flutter_scene'],
};

/// The turn-based game shares content data and storage with the original game,
/// but neither may reach the other's progress, controllers or screens.
const _turnEntrypoint = 'main_turn.dart';
const _turnSharedFiles = {
  'domain/game_content.dart',
  'domain/save_repository.dart',
};
const _turnPresentationFiles = {
  'presentation/mars_theme.dart',
  'presentation/strategy_colors.dart',
  'presentation/strategy_widgets.dart',
  'presentation/mission_dialogue.dart',
  'presentation/mission_adviser.dart',
  'presentation/landscape_play_hint.dart',
  'rendering/city_scene.dart',
};

/// The entrypoint may otherwise open only turn-based files.
const _turnEntrypointFiles = {'infrastructure/save_factory.dart'};

/// What shared files may pull in behind the turn-based game. Everything else,
/// such as progress, controllers and screens of the original game, is refused
/// however long the chain of imports and exports leading to it is.
const _turnReachableFiles = {
  ..._turnSharedFiles,
  ..._turnPresentationFiles,
  'domain/agency_state.dart',
  'domain/city_building.dart',
  'domain/research_catalog.dart',
};
const _turnReachableDirectories = ['rendering/', 'widgets/', 'infrastructure/'];

/// Directives may be indented or share a line with the previous one.
final _directive = RegExp(
  '(?<=^|;)[ \\t]*(?:import|export|part(?:\\s+of)?)\\s*[\'"][^;]*;',
  multiLine: true,
);
final _quoted = RegExp('\'([^\']+)\'|"([^"]+)"');

List<String> findArchitectureViolations(Directory root) {
  final lib = Directory.fromUri(root.absolute.uri.resolve('lib/'));
  if (!lib.existsSync()) return ['${lib.path}: lib directory not found'];
  final files =
      lib
          .listSync(recursive: true)
          .whereType<File>()
          .where((file) => file.path.endsWith('.dart'))
          .toList()
        ..sort((a, b) => a.path.compareTo(b.path));
  final dependencies = {
    for (final file in files)
      file.absolute.uri.path.substring(lib.uri.path.length): file,
  }.map((path, file) => MapEntry(path, _dependencies(path, file)));
  final reachable = _reachableFromTurn(dependencies);
  // One directive with several targets is reported once.
  return {
    for (final MapEntry(key: path, value: targets) in dependencies.entries)
      for (final (:target, :directive) in targets)
        if (_isForbidden(path, target) ||
            (reachable.contains(path) &&
                !_isTurn(path) &&
                path != _turnEntrypoint &&
                !_isReachable(target)))
          'lib/$path: forbidden dependency $directive',
  }.toList();
}

typedef _Dependency = ({String target, String directive});

List<_Dependency> _dependencies(String path, File file) => [
  for (final directive in _directive.allMatches(file.readAsStringSync()))
    for (final match in _quoted.allMatches(directive[0]!))
      (
        target: _normalize(path, match[1] ?? match[2]!),
        directive: directive[0]!.trim().replaceAll(RegExp(r'\s+'), ' '),
      ),
];

/// Every existing file loaded with the turn-based game, plus the shared files
/// themselves so that they stay clean even while unused.
Set<String> _reachableFromTurn(Map<String, List<_Dependency>> dependencies) {
  final pending = [
    for (final path in dependencies.keys)
      if (_isTurn(path) ||
          path == _turnEntrypoint ||
          _turnReachableFiles.contains(path))
        path,
  ];
  final reached = <String>{};
  while (pending.isNotEmpty) {
    final path = pending.removeLast();
    final targets = dependencies[path];
    if (targets == null || !reached.add(path)) continue;
    // A refused file is reported where it is imported, not followed.
    pending.addAll(
      targets
          .map((dependency) => dependency.target)
          .where((target) => _isTurn(target) || _isReachable(target)),
    );
  }
  return reached;
}

bool _isReachable(String target) =>
    target.contains(':') ||
    _turnReachableFiles.contains(target) ||
    _turnReachableDirectories.any(target.startsWith);

/// Files of this package become paths below lib; other libraries keep their
/// URI, so both import styles are judged identically.
String _normalize(String from, String uri) {
  const own = 'package:mars_terraforming/';
  if (uri.startsWith(own)) {
    return Uri.parse('/').resolve(uri.substring(own.length)).path.substring(1);
  }
  if (uri.contains(':')) return uri;
  return Uri.parse('/$from').resolve(uri).path.substring(1);
}

bool _isForbidden(String from, String target) {
  final layer = from.split('/').first;
  for (final forbidden in _layerRules[layer] ?? const <String>[]) {
    if (target.startsWith(forbidden)) return true;
  }
  if (target.contains(':')) return false;
  final fromTurn = _isTurn(from);
  if (fromTurn && !_isTurn(target)) {
    return !_turnSharedFiles.contains(target) &&
        !(layer == 'presentation' && _turnPresentationFiles.contains(target));
  }
  if (!fromTurn && _isTurn(target)) return from != _turnEntrypoint;
  return from == _turnEntrypoint &&
      !_isTurn(target) &&
      !_turnEntrypointFiles.contains(target);
}

bool _isTurn(String path) => path.split('/').skip(1).firstOrNull == 'turn';
