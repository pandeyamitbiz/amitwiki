# Flutter: hub_core and the app template

`hub_core` is the shared plumbing every app reuses. GitHub Actions runs `flutter analyze` and `flutter test`
on `hub_core`, `app_template` and every app, on pushes to `main` and on pull requests.
Each app also has a start-up test (`test/app_test.dart`): the real app, on its own starter data, in a widget test. Set
`SHOTS=<folder>` to save a picture of each screen. The apps have not been run on a phone yet.

## Build an APK

```
cd flutter/apps/work_days && flutter build apk --release --target-platform android-arm64
```

Until `HubConfig` has the hub's real addresses, the apps run on the starter data in `assets/hub`, send nothing to a
server, and show Google's test ads. Without `google-services.json` they run with no analytics. After changing an
importer, and once a year, run `python flutter/tool/bundle_data.py --years <next year> <year after> <this year>`.

Before a Play release, each app also needs: its own signing key (builds use the debug key now), its own AdMob app ID in
`AndroidManifest.xml`, and a final check of `applicationId` (`com.ameetpandey.<app>`), which can't change after publishing.

| Part | What it does |
| --- | --- |
| `HubClient` | Install ID, downloads `manifest.json` from the CDN and only changed files, offline cache, feedback, live data |
| `RemoteSettings` | Ad caps, house ads, minimum version, kill switch, rating prompt timing, set in the admin |
| `HubAds` | UMP consent for EEA/UK, banner with house-ad fallback, capped full-screen ads |
| `HubPro` | RevenueCat purchase and restore (hero apps only) |
| `HubFeedback` | Session count and a private feedback sheet to the admin inbox |
| `HubAnalytics` | Firebase Analytics with shared event names |
| `HubSettingsPage` | The settings screen: the app's own rows, feedback, legal links, licences |
| `hub_reminders` | Separate package: reminders set on the phone, no server. Used by `golden_hour`, `long_weekends`, `moon_calendar` and `work_days` |
| `HubLegalTiles` | Links to the app's own privacy and terms pages on the hub |
| `hubTheme` | Earthy palette, Inter body, Space Grotesk or Plus Jakarta Sans headings (bundled, never downloaded), dark by default |

## New app checklist

1. Copy `app_template/`, rename the package (`com.ameetpandey.<name>` or your publisher's), set `appSlug` and the app key.
2. Create its `android/` folder (`flutter create --platforms android --org com.ameetpandey .`), add Firebase (`flutterfire configure`) and the AdMob app ID in `AndroidManifest.xml`.
3. Replace Google's test ad unit IDs with the app's own before release.
4. Build the app's **own** function and screens. Same plumbing is fine; same function, UI or listing is not (Play spam policy).
5. Pick its own main colour and accent in `hubTheme`.
6. Write its store text and screenshots; tick the policy checklist in the admin.
7. Make sure `/apps/<slug>/privacy` on the hub names the app and the developer.
8. Personal Play accounts made after 13 Nov 2023: closed test with 12 testers for 14 days before production.
