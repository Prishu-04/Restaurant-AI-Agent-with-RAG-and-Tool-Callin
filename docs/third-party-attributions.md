# Third-party template review and attribution

Phase 0 reviewed public repository metadata and license files at exact immutable commits. No repositories were cloned, dependencies installed, or template files/assets copied. This document records candidate reuse only; attribution notices must be retained if code is copied in a later phase.

## Bistro customer reference

- Repository: `shadcnstudio/shadcn-nextjs-bistro-landing-page-free`
- Revision inspected: `636d50d2036baf23f0303bc2c98e7bc2d6432bcd` (HEAD at inspection).
- License file: `LICENSE.md`, present at that revision; MIT License, copyright `(c) 2026 shadcn/studio`.
- License source: `https://raw.githubusercontent.com/shadcnstudio/shadcn-nextjs-bistro-landing-page-free/636d50d2036baf23f0303bc2c98e7bc2d6432bcd/LICENSE.md`.
- Repository metadata shows Next.js app, TypeScript, `src/`, `public/`, `components.json`, and pnpm lockfile. The reference is suitable for studying editorial restaurant layout, hero/section composition and navigation only. Do not copy its fictional venue facts, assets, unrelated routes or whole app.
- If a substantial source portion is later copied, include the MIT notice in the shipped notices and list exact source paths and modifications here. Image/font assets require separate source/license verification.

## Vercel Chatbot conversation reference

- Repository: `vercel/chatbot` (GitHub repository metadata identifies it as `vercel/chatbot`; earlier naming may appear as `vercel/ai-chatbot`).
- Revision inspected: `a8989b522fa3672a2ae52f053105e40993b36ca1` (HEAD at inspection).
- License: Apache License 2.0, copyright 2024 Vercel, Inc. `LICENSE` was fetched at the exact revision.
- Source: `https://raw.githubusercontent.com/vercel/chatbot/a8989b522fa3672a2ae52f053105e40993b36ca1/LICENSE`.
- Reuse scope: conversation layout, responsive history, composer and loading interaction ideas. Do not import AI SDK agent/tool/server routes, provider calls, persistence/data models, authentication, secrets or database integrations. No source files copied in Phase 0.
- If code is copied later, retain Apache-2.0 license and required notices, identify modifications, and include any upstream NOTICE file applicable to selected files. Per-file provenance must be recorded.

## Shadboard staff UI reference

- Repository: `Qualiora/shadboard`
- Revision inspected: `d56d92e391c7e955ac371c7e0db4941be02a354f` (HEAD at inspection).
- License: MIT License, copyright `(c) 2025 Qualiora`.
- Source: `https://raw.githubusercontent.com/Qualiora/shadboard/d56d92e391c7e955ac371c7e0db4941be02a354f/LICENSE`.
- Reuse scope: dashboard shell, navigation, table/filter and summary-card presentation patterns only. Staff data, auth, role checks and actions must be FastAPI-backed. No source files copied in Phase 0.
- If a substantial source portion is copied, preserve the MIT notice in shipped notices and record exact copied/modified paths.

## Component-level reuse and notices

No actual copied files or template-specific dependencies exist yet. The planned implementation should prefer project-authored composition and accessible shadcn/Radix primitives, with one shared Warm Premium token system. Icons, fonts and local photos must each have a recorded source and license; template repository licensing does not automatically license third-party assets bundled within that repository. Do not hotlink reference assets.

## Framework and package compatibility evidence

Repository has no JavaScript package-manager convention. It uses `uv.lock` for Python, and the inspected Bistro repository uses `pnpm-lock.yaml`; select pnpm for the new isolated `frontend/` package and keep Python locking separate. Do not add npm/yarn lockfiles alongside it.

At inspection, npm registry `latest` metadata reported Next.js 16.5.3 (Node `>=20.9.0`, MIT), React 19.3.1, and Tailwind CSS 4.3.5. Installed Node is v24.21.0. Official Next.js installation docs (updated 2026-12-04) describe App Router, TypeScript, Tailwind, ESLint and Turbopack in create-next-app defaults. This is metadata compatibility evidence, not a production dependency selection or lockfile. Pin exact versions and verify Next/React peer ranges, shadcn CLI/Radix compatibility and template requirements in Phase 1 before installing. Use current official shadcn documentation as the source for generated primitives; generated components become project code and still require accessibility review.

## Changes log

| Phase | Copied files | Modifications | Notice action |
|---|---|---|---|
| Phase 0 | None | None | Candidate license terms documented above. |
| Phase 1 | None. Source files were inspected by immutable revision; no source or image was copied. | Bistro `src/components/blocks/hero-section/hero-section.tsx` and `src/components/layout/header.tsx` informed the editorial hero hierarchy and restrained header composition. The cycling food imagery, testimonials, booking/order CTAs and venue claims were omitted. Vercel `components/ai-elements/conversation.tsx` and `components/ai-elements/message.tsx` were inspected for future conversation semantics; no chat component was added in this foundation phase. Shadboard `starter-kit/src/components/layout/sidebar.tsx` was inspected; no dashboard navigation/sidebar is exposed because staff auth and staff APIs are missing. Project-authored foundation files are `frontend/src/app/(customer)/page.tsx`, `frontend/src/components/layout/customer-shell.tsx`, `frontend/src/components/ui/{button,input,card,badge,dialog,table}.tsx`, `frontend/src/app/globals.css` and the non-operational staff placeholders under `frontend/src/app/(staff)/staff/`. | No template license text needed for uncopied patterns. Preserve MIT/Apache license and exact per-file provenance if later phases copy code. No third-party imagery/fonts were imported. |
| Phase 2 | No template source files copied. One Unsplash photograph is stored as `frontend/public/images/restaurant-table.jpg`. | Project-authored customer routes and shell in `frontend/src/app/(customer)/{page,about/page,menu/page,privacy/page}.tsx` and `frontend/src/components/layout/customer-shell.tsx`. The landing image is illustrative only, with alt text, responsive Next Image sizing and an on-page source link. | Image source: `https://images.unsplash.com/photo-1414235077428-338989a2e8c0`, downloaded with `w=1800&q=82`; Unsplash License permits download and use. Source attribution is shown in the landing page. The image does not represent a real venue. No Bistro code/assets were copied. |
| Phase 3 | No template source files copied. | Vercel Chatbot conversation/message components at the immutable revision above were used only as UX references for message hierarchy and conversation presentation. Project-authored implementation is `frontend/src/components/assistant/assistant-chat.tsx`, `frontend/src/lib/assistant-contract.ts` and the same-origin route handlers under `frontend/src/app/api/assistant/`. No AI SDK, provider code, server agent or database model was imported. | No template notice required for uncopied UX patterns. |
