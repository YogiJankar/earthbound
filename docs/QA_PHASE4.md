# EARTHBOUND — Phase 4 QA Report (Commercial Platform)

## Automated Backend Tests (`pytest -v`)
- `tests/test_api.py`: **4/4 passed** (`phase: 4-commercial`)
- `tests/test_phase4_commercial.py`: **1/1 passed** — covering:
  - Agency approval auto-provisions isolated `Agency` workspace & promotes user role
  - Cross-agency isolation: Agency 2 blocked (`403`) from attaching Agency 1's client brand or reading Agency 1's CSV report
  - Admin approval gate: paying before approval blocked (`400`)
  - Sandbox payment activates campaign & generates GST invoice (`₹10,000 + ₹1,800 GST = ₹11,800`, 15% commission `₹1,500`, `is_sandbox: true`)
  - Real `measured` vs `verified` tracking events reflected in downloadable CSV report
  - Control overview cleanly distinguishes `live_revenue_inr: 0` vs `sandbox_paid_inr: 11800`

## Frontend Build & Live Browser QA (`http://127.0.0.1:5173/`)
- `tsc --noEmit && vite build`: **PASSED** (`0` errors, built in `10.56s`)
- Verified live end-to-end campaign lifecycle:
  - Created `Bandra Sunset Stride` (`Arabian Footwear`, ₹10,000) → submitted for admin review
  - Approved in **Control** → `approved awaiting payment` (`Active Phase: 4-commercial`)
  - Paid via **Sandbox Checkout** → `active`, `Sandbox Spend: ₹10,000`
  - Recorded `+1 Verified (Dev)` → `Verified Done: 1`
  - Verified generated GST Invoice `EB-INV-2026-1D1498` (`₹10,000 + ₹1,800 GST = ₹11,800`, `SANDBOX`)
  - Verified **Control** honest revenue breakdown: `Live: ₹0 · Sandbox Test: ₹11,800` + audit trail (`campaign.created`, `campaign.submitted`, `campaign.approved_awaiting_payment`, `campaign.paid_sandbox_activated`)
