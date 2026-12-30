# EARTHBOUND — Google Play Release Checklist (Not Yet Published)

- [x] Complete `npm run build` inside `frontend/` (`dist/` generated)
- [x] Run `cd mobile && npm install && npx cap add android && npx cap sync android` (Capacitor 7 debug APK verified)
- [x] Replace app icon & adaptive splash screen assets from `frontend/public/assets/earthbound-emblem.jpg` and `earthbound-hero.jpg` (via `scripts/generate_mobile_assets.py`)
- [x] Verify Android foreground-only location permissions (`ACCESS_COARSE_LOCATION`, `ACCESS_FINE_LOCATION` — no `ACCESS_BACKGROUND_LOCATION`)
- [x] Prepare 512×512 store icon & 1024×500 feature graphic (`mobile/store-assets/`) and store listing copy (`docs/PLAY_STORE_LISTING.md`)
- [ ] Deploy live backend/database (Supabase + Render) & frontend (Netlify), then rebuild & `npx cap sync android` with live HTTPS `VITE_API_BASE_URL`
- [ ] Confirm current Google Play target API level requirement in Android Studio (`mobile/android/variables.gradle` currently targets API 35)
- [ ] Host legally reviewed Privacy Policy (`docs/PRIVACY_POLICY.md`) and account-deletion instructions at a public HTTPS URL
- [ ] Complete Google Play **Data Safety** form using `docs/PLAY_STORE_LISTING.md` (verify against final SDKs)
- [ ] Complete Content Rating questionnaire & age-appropriate ad declarations
- [ ] Capture real Android device screenshots (Splash, Dashboard, Earth Explorer, Arena, Mission Runner)
- [ ] Generate signed release **Android App Bundle (`.aab`)** and keep upload keystore backed up securely (never commit to Git)
- [ ] Complete closed testing requirements required by your Google Play developer account before requesting production access
