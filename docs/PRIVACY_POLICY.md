# EARTHBOUND Privacy Policy (Draft — Review with Legal Counsel Before Public Launch)

**Effective Date:** To be finalized at public launch.  
**Important:** This is an engineering draft aligned with DPDP (Digital Personal Data Protection Act, India) principles. Have qualified legal counsel review and publish it at a live HTTPS URL before accepting real users or submitting to Google Play.

## 1. Data We Collect (Minimal Data Principle)
- **Account data:** Email address, username, password hash (scrypt — never plaintext), preferred language, city, optional interests, and avatar selection.
- **Gameplay data:** Accepted/completed missions, XP transactions, achievements, discovered digital collectibles, teams, and event RSVPs.
- **Approximate location (opt-in only):** Rounded to a ~440m grid strictly to display nearby mission distances and opt-in Nearby leaderboards.
- **Evidence submissions (optional):** Photo evidence uploaded by players for moderated challenges, hashed with SHA-256 to prevent duplicate abuse.

## 2. What We Do NOT Do
- We do **not** continuously track players in the background.
- We do **not** display or share any player's precise live GPS location with other users.
- We do **not** sell individual player location histories to advertisers or third parties.
- We do **not** store raw payment card details.

## 3. Advertiser Reporting
All commercial campaign reports are aggregated and anonymized (impressions, starts, verified completions, QR scans). No individual player identity or location trace is shared with advertisers or agencies.

## 4. User Rights & Account Deletion
- Toggle profile visibility (`public` / `team_only` / `private`) anytime in **Profile**.
- Disable approximate location storage anytime (clears stored coordinates immediately).
- Permanently delete your account and associated personal data anytime via **Profile → Delete Account** (`DELETE /api/v1/auth/me`).
- Control notification preferences and block/report accounts anytime.

## 5. Children's Privacy & Safety
Before public launch, confirm age-gate handling and parental consent requirements applicable in India and any target launch jurisdiction. All sponsored placements must be clearly labelled `SPONSORED` and age-appropriate.

## 6. Android App Permissions
- `INTERNET`: Connects to the EARTHBOUND API and map tiles.
- `ACCESS_COARSE_LOCATION` / `ACCESS_FINE_LOCATION` *(foreground only)*: Used solely while the app is open when you check nearby missions or validate mission proximity. **Background location (`ACCESS_BACKGROUND_LOCATION`) is not requested or used.**

## 7. Grievance Officer & Data Requests *(Update When Company Is Registered / Review With Legal Counsel)*
- **Data Fiduciary / Operator:** Yogesh Jankar
- **Grievance Officer (India DPDP Act):** Yogesh Jankar, Founder & Grievance Officer
- **Privacy & Deletion Email:** yogeshjankar17@gmail.com
- **Location:** Mumbai, Maharashtra, India 401107

