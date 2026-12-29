# EARTHBOUND — Android / Capacitor Readiness (Phase 6)

The browser-based web application (`frontend/`) is designed mobile-first to be packaged with **Capacitor** in Phase 6 once the PWA is stable.

Planned Capacitor steps (Phase 6):
1. `cd frontend && npm run build`
2. Install `@capacitor/core`, `@capacitor/cli`, `@capacitor/android`, `@capacitor/geolocation`.
3. Configure `appId` (e.g., `com.earthbound.app`), `appName: "EARTHBOUND"`, splash screen, and generated app icon (`frontend/public/assets/earthbound-emblem.jpg`).
4. Add Android permissions strictly for foreground location (`ACCESS_COARSE_LOCATION` / `ACCESS_FINE_LOCATION` when needed) with transparent disclosure.
5. Open in Android Studio, verify Play Store target API, Data Safety disclosures, Privacy Policy URL, and build signed AAB.
