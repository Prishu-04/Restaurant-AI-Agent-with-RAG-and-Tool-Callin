# ADR: Add a public read-only synthetic menu catalogue

- Status: Accepted and implemented.
- Date: 2026-12-24.

## Context

The website needs typed menu and category data. The existing `search_menu` and `get_menu_item_details` tool contracts require the shared demo bearer/session and are intended for agent tool dispatch, not a public catalogue. Menu items are synthetic demo catalogue facts and are not customer-owned. The website must not use a shared customer credential just to render menu data.

## Decision

Expose `GET /api/v1/menu` as a public, read-only FastAPI contract. It returns the complete category list and a bounded set of exact menu item fields: SKU, name, description, integer minor-unit price, currency, category, availability, allergens and dietary tags. Optional query/category/dietary-tag filters reuse `MenuPolicy` and `MenuRepository`; the application use case returns categories from the unfiltered catalogue. The response uses `Cache-Control: public, max-age=30` and includes the normal request ID.

Empty description, allergen or dietary-tag data remains empty in the response. Clients must label empty allergen/tag arrays as unspecified and must not claim that an item is free from an allergen. Availability and price are shown only from the current response. Menu endpoints do not accept writes or return customer/session data.

## Consequences

- The public catalogue is decoupled from model tool dispatch and shared customer authentication.
- All returned menu records remain synthetic; the website labels them as demo data.
- The short cache lifetime limits stale display while avoiding an unnecessary authenticated API dependency.
- Search and category filters remain bounded by HTTP validation and the existing menu policy.

## Verification

Application tests cover category discovery, filtering and limit bounds. API tests cover anonymous reads, exact DTO fields, filtering and parameter validation. The menu page uses the same-origin BFF and renders only returned values. No migration or database schema change is required.
