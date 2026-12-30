# EARTHBOUND — Google Play Store Listing & Data Safety Pack

> **Status:** Ready to paste into Google Play Console once the live backend, HTTPS privacy policy URL, signed `.aab`, and device screenshots are ready. **Do not claim published status until Google Play approves and releases the build.**

---

## 1. Store Graphics (Generated in `mobile/store-assets/`)

- **App Icon (512×512 PNG, no rounded corners):** `mobile/store-assets/play-store-icon-512.png`
- **Feature Graphic (1024×500 PNG):** `mobile/store-assets/feature-graphic-1024x500.png`
- **Phone Screenshots (still to capture from a real Android device or emulator connected to the live API):**
  1. Cinematic Splash Screen / Login
  2. Player Home Dashboard (Level, XP, Daily Mission, Sponsored Opportunities)
  3. Earth Explorer (Interactive Map + Nearby Missions)
  4. Mission Runner (Briefing, Safety Guidance, Multi-Stage Challenge)
  5. Multiplayer Arena (Teams, Treasure Inventory, Leaderboards)

---

## 2. Store Listing Copy

### App Title *(24 / 30 chars)*
`EARTHBOUND: Explore City`

### Short Description *(79 / 80 chars)*
`Turn your city into a real-world multiplayer game. Missions, clues & treasures.`

### Full Description *(copy-paste ready)*
```
EARTHBOUND — THE WORLD IS YOUR PLAYGROUND.

Turn everyday streets, promenades, parks, and historic landmarks into a live multiplayer exploration game.

EARTHBOUND is a free-to-play real-world adventure platform built for curious explorers, puzzle solvers, photographers, and teams. Discover nearby missions, solve real-world clues, collect digital treasures, climb fair city leaderboards, and experience your city in a completely new way—starting with our Mumbai pilot.

KEY FEATURES
• Earth Explorer: Switch between an interactive 3D Earth view and fast 2D map with mission filters, distances, and public discovery zones.
• Multi-Stage Missions: Complete discovery walks, heritage puzzles, geography quizzes, creative photography challenges, QR check-ins, and team missions.
• Treasure Hunting: Track clues to discover Common, Rare, Epic, Legendary, and Special Edition digital collectibles.
• Teams & Leaderboards: Form a team, invite friends, RSVP to city events, and compete on City, National, Global, Weekly, Monthly, and Team leaderboards.
• Fair Play & Anti-Cheat: Verified completion stages, QR replay protection, duplicate-evidence screening, and risk-based manual moderation keep competition fair.
• Free to Play: Core gameplay is free for players. Clearly labelled sponsored missions and branded events keep the platform sustainable without intrusive pop-ups during navigation.

PRIVACY & SAFETY FIRST
• Foreground location only—no background GPS tracking.
• Your exact live location is never shared with other players (stored coordinates are rounded to a coarse ~440m grid strictly for nearby distances and opt-in leaderboards).
• We never sell individual player location histories.
• Delete your account and personal data anytime directly inside Profile → Delete Account.
• Missions are designed exclusively for approved public spaces—never private property, active roads, railway infrastructure, or restricted areas. Always stay aware of your surroundings and never stare at your screen while walking or crossing roads.

Pilot market: Mumbai, India (expanding to more cities without app updates).
```

### App Category & Tags
- **Category:** Game → Adventure *(or Explorer / Trivia)*
- **Tags:** Exploration, Adventure, Multiplayer, Puzzle, Trivia

---

## 3. Google Play Data Safety Form — Accurate Reference Answers

*Verify these against your final production build (including any third-party SDKs like Firebase/Razorpay if added later) before submitting.*

| Data Type | Collected? | Shared with Third Parties? | Required / Optional | Purpose |
| --- | --- | --- | --- | --- |
| **Name / Username** | Yes | No | Required | App functionality, account management, public/team leaderboard display (controllable via profile visibility) |
| **Email address** | Yes | No | Required | Account authentication, password reset, security notices |
| **Approximate location** | Yes (foreground only, rounded ~440m grid) | No | Optional (user opt-in) | App functionality (nearby mission distance, opt-in Nearby leaderboard) |
| **Precise location** | Checked transiently in foreground only for mission proximity validation | No | Optional (only during active mission check-in) | App functionality & fraud prevention (never exposed to other users or tracked in background) |
| **Photos** | Yes (optional mission evidence uploads) | No | Optional | App functionality & moderation review |
| **App interactions** | Yes | No *(aggregated, anonymized totals only for sponsors)* | Required | Gameplay progression, XP ledger, leaderboards, fraud prevention |
| **Crash logs / Diagnostics** | Only if enabled via hosting/Play Console | No | — | Update form if Sentry/Crashlytics is added later |

**Additional Declarations:**
- **Is data encrypted in transit?** Yes (HTTPS/TLS in production).
- **Can users request data deletion?** Yes — in-app (`Profile → Delete Account`, `DELETE /api/v1/auth/me`) plus host a web deletion instruction page/email before submission.
- **Background location permission?** **No** (`ACCESS_BACKGROUND_LOCATION` is not declared in `AndroidManifest.xml`).
- **Contains ads?** Yes (clearly labelled `SPONSORED` missions/placements inside gameplay; no third-party ad SDK trackers included by default).

---

## 4. Content Rating Questionnaire Notes
- Violence / Gore: **None**
- Gambling / Real-money wagering: **None**
- User-generated content: **Yes** (team names, optional moderated photo evidence, mission reports — mitigated via blocking, reporting, and moderator review queue)
- Location sharing between users: **No** (precise location is never visible to other players)
- Age-appropriate safeguards: Confirm legal age-gate & parental consent policy for India (DPDP Act) before enabling public user sign-ups.
