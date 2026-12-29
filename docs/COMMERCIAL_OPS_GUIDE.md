# EARTHBOUND — Commercial Operations Guide

## Revenue Model (Free for Players)
EARTHBOUND stays free to play for ordinary users. Commercial revenue comes from clearly labelled sponsored missions, branded treasure hunts, city tournaments, and agency-managed campaigns.

## Operating Campaigns Day-to-Day
1. **Onboarding:** Businesses/agencies submit requests via **EARTHBOUND Business → Packages & Access**.
2. **Approval:** Staff (`advertiser_manager` / `super_admin`) review and approve in **EARTHBOUND Control**. Approved agencies automatically receive an isolated workspace (`15%` default commission rate).
3. **Campaign Creation:** Advertisers create draft campaigns specifying objective, target city/zone, budget (INR), reward XP, and terms.
4. **Safety & Creative Review:** Staff review location safety, exclusion zones, and disclosures before approving to `approved_awaiting_payment`.
5. **Payment & Activation:** No paid campaign goes `active` until payment (sandbox in test mode; verified live payment webhook in production) is confirmed and an invoice (`EB-INV-YYYY-XXXX`) is generated.
6. **Reporting:** Advertisers view `measured` vs. `verified` metrics and export CSV reports without accessing any individual player location data.

## Editable Illustrative Packages
- **Discovery Starter:** ₹2,999+ (editable example)
- **City Explorer:** ₹14,999+ (editable example)
- **National Expedition:** Custom quotation

Adjust package prices via `PATCH /api/v1/control/packages/{slug}`.
