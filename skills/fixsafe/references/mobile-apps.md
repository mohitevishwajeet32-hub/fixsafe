# Android and iOS apps

Assume anyone can unpack the APK, read its strings and change it. Security decisions belong on the server.

| Check | Safe result |
| --- | --- |
| Secrets in code, resources, `BuildConfig`, native libraries | None |
| Activities, services, receivers, providers | `exported="false"` unless needed; protected by permission or input checks if exported |
| Deep links | Verified App Links; every parameter checked; no silent payment, login or delete |
| WebView | Own HTTPS pages only; no file access; no JavaScript bridge for outside content |
| `PendingIntent` | Immutable unless there is a clear need |
| Network | HTTPS only; no trust-all certificate code |
| Storage | Little sensitive data; keys in Android Keystore; nothing private on shared storage |
| Backups | Tokens and private data excluded |
| Logs, clipboard, notifications, screenshots | No private data; `FLAG_SECURE` on sensitive screens |
| Release build | Not debuggable; R8 on; test menus removed |
| Permissions | Only what a visible feature needs, asked for at the moment of use with a reason |
| Notifications | No codes or private data on the lock screen |
| Account deletion | Possible inside the app |
| Dynamic code | No code downloaded and run outside Play |

## Current advice

- `EncryptedSharedPreferences` is deprecated. For new code, prefer DataStore with a maintained library such as Tink and a Keystore-protected key. Plan a safe migration so existing users are not logged out unexpectedly.
- Google now advises against certificate pinning for most apps, because certificate changes can lock users out. Do not add it by default.
- Verify Play Integrity results on the server and use them as one signal. Do not block honest users on one failed check.
- Verify purchases on the server with Google Play before unlocking paid features.
- Use Play App Signing and protect the upload key.
- SMS codes can be stolen by malware. Prefer passkeys or an authenticator for sensitive accounts.

## iOS and cross-platform apps

- Keep tokens in the Keychain. In React Native or Expo, use a secure storage library, not plain `AsyncStorage`. In Flutter, do not use plain `SharedPreferences`.
- Avoid `NSAllowsArbitraryLoads`. Allow single domains only if there is no other way.
- JavaScript bundles and Flutter assets can be read by anyone, so they must hold no secret.
- Use Universal Links for sensitive links, because custom URL schemes can be claimed by another app.
- Have a way to require an update when a security fix ships.

## Apps that control devices

For infrared, Bluetooth, USB or local network features: check permission at the time of use, validate data from the device, use explicit intents, and never expose a control service to other apps without protection.

## Test on a test device

Try every exported component and deep link with missing and wrong values. Check logs and app storage after login and logout. Confirm that a changed app cannot unlock paid or admin features on the server.
