import 'package:web/web.dart' as web;

typedef TurnSandboxStorage = ({
  Future<String?> Function() read,
  Future<void> Function(String encoded) write,
});

/// Free building needs no Web Lock: the last tab to change it wins.
Future<TurnSandboxStorage> createTurnSandboxStorage() async {
  const namespace = String.fromEnvironment('WEB_SAVE_NAMESPACE');
  const prefix = namespace == '' ? '' : '${namespace}_';
  const key = '${prefix}mars_terraforming.sandbox.turn.v1';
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
        // The boards then last for this session only.
      }
    },
  );
}
