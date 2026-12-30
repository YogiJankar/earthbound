# EARTHBOUND — Mumbai Pilot Field Verification Checklist

> **CRITICAL:** All 5 Mumbai candidate zones currently seeded in development (`pilot_dev_seed`) have `safety_status = 'candidate_review'`. **None** of them are approved for public gameplay until an authorized team member completes this in-person audit and marks each approved location in **EARTHBOUND CONTROL**.

---

## 1. Universal Safety & Governance Gate (Every Mission Location)

Before promoting any location from `candidate_review` → `approved`:

- [ ] **Public Access Confirmed:** Accessible to the general public without trespassing, paying hidden entry fees (unless explicitly disclosed), or entering private/gated premises.
- [ ] **Zero Hazards:** At least 10m clear of active roads, carriageways, railway tracks/crossings, construction zones, cliff/sea-wall drop-offs, tetrapods, unguarded water edges, or restricted government/military sites.
- [ ] **Footpath & Standing Room:** Wide, safe spot where 5–15 players can pause briefly without blocking pedestrian flow, bus stops, hospital entrances, or shop doors.
- [ ] **Lighting & Operating Hours:** Safe during advertised mission hours (daylight/evening only for outdoor promenades and parks; document exact safe hours).
- [ ] **Accessibility Noted:** Step-free route / wheelchair & senior accessibility recorded accurately in `accessibility_notes`.
- [ ] **GPS Accuracy Field Test:** Verify phone GPS fix stabilizes within the configured `proximity_radius_m` (avoid tight urban canyons requiring <40m radius).
- [ ] **Physical QR / Signage Permission (if using QR stages):** Written permission from site authority or participating sponsor before placing any sticker/placard. No drilling, digging, or property modification.
- [ ] **Network Connectivity:** Tested on average 4G/5G connection (map, clue loading, photo upload).
- [ ] **Emergency Exit & Nearest Landmark:** Documented in mission `safety_guidance` alongside reminder: *"Never stare at your screen while walking or crossing roads."*

---

## 2. Candidate Pilot Zones — Mumbai, India

| Zone | Candidate Area | Current Status | Key Field Audit Notes |
| --- | --- | --- | --- |
| **Marine Drive** | Public Seafront Promenade | `candidate_review` | Verify exact pavement waypoints clear of carriageway crossings and coastal parapet walls; restrict sunset/evening surges. |
| **Fort** | Heritage Precinct | `candidate_review` | Confirm public-sidewalk vantage points only for architecture/history clues; avoid blocking bank/court/office entrances or traffic islands. |
| **Bandra** | Bandstand Walkway | `candidate_review` | Strictly keep clues on the paved promenade; **explicitly warn players not to climb coastal rocks/tetrapods**. Check crowd density on weekends. |
| **Powai** | Lakefront Park | `candidate_review` | Verify park opening/closing hours, paved path coverage, and keep waypoints away from open water edges; confirm park rules on group activities/photography. |
| **Thane** | Upvan Lake Public Promenade | `candidate_review` | Confirm municipal rules, pedestrian walkway width, evening lighting, and safe parking/transit drop-off points. |

---

## 3. Municipal, Legal & Safety Contacts to Record Locally (Do Not Commit Personal Phone Numbers)

- Local BMC ward office / park authority permission record (reference number + date).
- Participating local business / mall sponsor MOU (for any `SPONSORED` mission or QR placement).
- On-call moderation escalation contact for urgent `Disable Mission` requests in **EARTHBOUND CONTROL** (target response: <15 minutes for reported safety issues).

---

## 4. First Pilot Launch Sequence

1. Flip **only audited locations** from `candidate_review` → `approved` in **EARTHBOUND CONTROL → Locations**.
2. Keep **10–15 curated, low-risk missions** active for the closed beta (no high-value cash prizes tied solely to GPS).
3. Collect tester feedback on GPS drift, battery usage, clue clarity, safety wording, and average mobile data load.
4. Onboard **1–3 local pilot sponsors** manually via **EARTHBOUND BUSINESS** (using sandbox or approved invoicing with proper GST details) before opening wider self-service ads.
5. Keep all `pilot_dev_seed` labels cleared only after replacing seed entries with verified real-world data.
