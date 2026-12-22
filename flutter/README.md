# Flutter: hub_core and the app template

`hub_core` is the shared plumbing every app reuses. Written on 22 Dec 2026 and **not compiled yet**
(no Flutter SDK in the workspace where it was written): run `flutter pub get` and `flutter analyze`
in `hub_core/` and `app_template/` first, and fix any version mismatches the analyzer reports.

| Part | What it does |
| --- | --- |
| `HubClient` | Install ID, downloads `manifest.json` from the CDN and only changed files, offline cache, feedback, live data |
| `RemoteSettings` | Ad caps, house ads, minimum version, kill switch, rating prompt timing, set in the admin |
| `HubAds` | UMP consent for EEA/UK, banner with house-ad fallback, capped full-screen ads |
| `HubPro` | RevenueCat purchase and restore (hero apps only) |
| `HubFeedback` | Session count and a private feedback sheet to the admin inbox |
| `HubAnalytics` | Firebase Analytics with shared event names |
| `HubLegalTiles` | Links to the app's own privacy and terms pages on the hub |
| `hubTheme` | Earthy palette, Inter body, Space Grotesk or Plus Jakarta Sans headings, dark by default |

## New app checklist

1. Copy `app_template/`, rename the package (`com.ameetpandey.<name>` or your publisher's), set `appSlug` and the app key.
2. Add Firebase (`flutterfire configure`) and the AdMob app ID in `AndroidManifest.xml`.
3. Replace Google's test ad unit IDs with the app's own before release.
4. Build the app's **own** function and screens. Same plumbing is fine; same function, UI or listing is not (Play spam policy).
5. Pick its own main colour and accent in `hubTheme`.
6. Write its store text and screenshots; tick the policy checklist in the admin.
7. Make sure `/apps/<slug>/privacy` on the hub names the app and the developer.
8. Personal Play accounts made after 13 Nov 2023: closed test with 12 testers for 14 days before production.
