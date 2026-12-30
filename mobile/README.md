# EARTHBOUND — Capacitor Android Project (`mobile/`)

Native Android wrapper prepared with **Capacitor 7** (`appId: com.earthbound.playground`, `appName: EARTHBOUND`, `webDir: ../frontend/dist`).

## What Is Already Configured
- Native Android platform generated under `mobile/android/` with `@capacitor/geolocation@7.1.8`
- Latest `frontend/dist` web bundle synced to `android/app/src/main/assets/public/`
- **Foreground-only location permissions** in `AndroidManifest.xml` (`ACCESS_COARSE_LOCATION`, `ACCESS_FINE_LOCATION`, optional `android.hardware.location.gps`, **no** `ACCESS_BACKGROUND_LOCATION`)
- Deep space navy (`#030712` / `#050b18`) and electric cyan (`#00e5ff`) theme colors in `colors.xml` and `styles.xml`
- `compileSdkVersion = 35`, `targetSdkVersion = 35`, `minSdkVersion = 23`

## Syncing After Frontend Changes
```bash
cd frontend
npm run build
cd ../mobile
npx cap sync android
```

## Opening in Android Studio (Windows / macOS / Linux)
```bash
cd mobile
npm install
npx cap open android
```

## Before Google Play Submission
See [`docs/PLAY_STORE_CHECKLIST.md`](../docs/PLAY_STORE_CHECKLIST.md):
1. Set `VITE_API_BASE_URL` in `frontend/.env` to your **live HTTPS backend URL** before running `npm run build && npx cap sync android` (Android cannot reach your dev laptop's `localhost`).
2. Generate adaptive launcher icons & splash artwork from `frontend/public/assets/earthbound-emblem.jpg` via Android Studio → **Image Asset Studio** (or `@capacitor/assets`).
3. Confirm current Google Play target API requirement, Data Safety disclosures, Privacy Policy URL, and build a signed `.aab` in Android Studio.
