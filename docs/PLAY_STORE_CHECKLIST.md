# EARTHBOUND — Google Play Release Checklist (Not Yet Published)

- [ ] Complete `npm run build` inside `frontend/` (`dist/` generated)
- [ ] Run `cd mobile && npm install && npx cap add android && npx cap sync android`
- [ ] Replace app icon & adaptive splash screen assets from `frontend/public/assets/earthbound-emblem.jpg`
- [ ] Verify Android foreground-only location permissions (`ACCESS_COARSE_LOCATION`, `ACCESS_FINE_LOCATION` — do **not** request background location unless explicitly justified & disclosed)
- [ ] Confirm current Google Play target API level requirement in Android Studio (`build.gradle`)
- [ ] Host reviewed Privacy Policy (`docs/PRIVACY_POLICY.md`) at a public HTTPS URL
- [ ] Complete Google Play **Data Safety** form (account info, approximate location opt-in, optional photo evidence, account deletion URL)
- [ ] Complete Content Rating questionnaire & age-appropriate ad declarations
- [ ] Prepare 1024×500 feature graphic & real device screenshots (Splash, Dashboard, Earth Explorer, Arena, Mission Runner)
- [ ] Generate signed release **Android App Bundle (`.aab`)** and keep upload keystore backed up securely (never commit to Git)
- [ ] Complete closed testing requirements required by your Google Play developer account before requesting production access
