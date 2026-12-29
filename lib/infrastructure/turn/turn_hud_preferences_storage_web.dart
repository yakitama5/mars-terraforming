import 'package:web/web.dart' as web;

typedef TurnHudPreferencesStorage = ({
  Future<String?> Function() read,
  Future<void> Function(String encoded) write,
});

/// Display settings need no Web Lock: the last tab to change them wins.
Future<TurnHudPreferencesStorage> createTurnHudPreferencesStorage() async {
  const namespace = String.fromEnvironment('WEB_SAVE_NAMESPACE');
  const prefix = namespace == '' ? '' : '${namespace}_';
  const key = '${prefix}mars_terraforming.prefs.turn_hud.v1';
  return (
    read: () async {
      try {
        return web.window.localStorage.getItem(key);
      } catch (_) {
        return null; // Site data may be blocked, e.g. in private browsing.
      }
    },
    write: (String encoded) async {
      try {
        web.window.localStorage.setItem(key, encoded);
      } catch (_) {
        // The setting then lasts for this session only.
      }
    },
  );
}
