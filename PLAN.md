# Plan

## Goal
Redesign the newsgrabber Digest experience with topic tabs, infinite scroll, expandable article cards, and a settings menu for topic preferences. The backend `/digest` endpoint gets filter and pagination support. React Query is added to the frontend for per-tab caching and background polling. WebSub is explicitly deferred to a separate phase.

## Affected Areas

- `backend/routers/digest.py` — add `topic_id`, `limit`, `offset` query params to `/digest`; enforce max 100 items; return `source_name` in response
- `backend/models/models.py` — verify `source_name` is on `Article` and surfaced through the `Summary` join; no schema change expected but confirm
- `db/versions/` — new migration only if a schema change is needed after model audit
- `frontend/package.json` — add `@tanstack/react-query` and `react-intersection-observer`
- `frontend/src/App.js` — wrap app in `QueryClientProvider`; move logout into settings menu; hide settings icon when not logged in
- `frontend/src/api.js` — update `getDigest()` to accept `topic_id`, `limit`, `offset`
- `frontend/src/pages/DigestPage.js` — full rewrite: topic tabs, `useInfiniteQuery` per tab, infinite scroll sentinel, background poll interval
- `frontend/src/components/SummaryCard.js` — redesign: collapsed state shows title + metadata row (importance score, date, source in small text) + View Original; expanded state adds full summary text + View Original
- `frontend/src/components/SettingsMenu.js` — new component: settings gear icon (top right, auth-gated), dropdown/panel with topic checkboxes + logout; saves via existing `POST /user/topics`

## Approach

1. **Audit the Summary→Article join** in `digest.py` to confirm `source_name` is already returned or add it. No migration unless a column is missing on the model.
2. **Update `/digest` endpoint** — add `topic_id` (required), `limit` (default 10, max 100), `offset` (default 0) query params. Filter by topic, order by `importance_score DESC`, slice with limit/offset. Return `total_count` alongside results so the frontend knows when to stop scrolling.
3. **Add React Query** to `package.json`, pinning `@tanstack/react-query` to v5 explicitly. Wrap `App.js` in `QueryClientProvider` with a `staleTime` of 10 minutes and `refetchInterval` of 10 minutes for background polling.
4. **Rewrite `DigestPage.js`** — render topic tabs derived from the user's saved topic preferences (fetched from `/user/topics`). Default to the first tab. Each tab owns its own `useInfiniteQuery` keyed by `['digest', topicId]`. An `IntersectionObserver` on a sentinel div at the bottom of the list fires `fetchNextPage` when visible. Hard-stop fetching when cumulative items ≥ 100 or `total_count` is exhausted. On mount, auto-trigger an initial load if the list is too short to scroll.
5. **Redesign `SummaryCard.js`** — collapsed state: article title (clickable), metadata row (importance score, published date, source name in smaller muted text), View Original link. Expanded state (toggled by clicking title): same header + metadata row + full summary text + View Original link. Toggle managed via local `useState`.
6. **Build `SettingsMenu.js`** — gear icon in top-right nav, only rendered when user is authenticated. Opens a dropdown or slide-out panel with topic checkboxes (all topics from `/topics`, pre-checked from `/user/topics`) and a logout button. On save, calls `POST /user/topics` and invalidates the `['digest']` and `['userTopics']` React Query caches so tabs re-render immediately. Enforce a minimum of 1 selected topic on the frontend to prevent an empty tab bar.
7. **Update `App.js` nav** — remove the standalone logout button, integrate the settings gear icon, keep the Archive link. `QueryClientProvider` wraps the full app tree.
8. **Tab visibility logic** — tabs are derived entirely from the user's saved topic preferences. Deselected topics do not appear as tabs. If the currently active tab's topic is deselected via settings, fall back to the first remaining tab.

## Risks & Unknowns

- `source_name` may not be included in the current `/digest` response — must confirm the Article join in step 1 before any frontend work begins
- React Query's `refetchInterval` only polls the active tab by default — background tabs won't refresh until visited; this is acceptable behavior but should be documented
- Infinite scroll sentinel can misfire if the initial result set is short enough that no scrolling occurs — requires an on-mount fallback to check and auto-fetch if `total_count > current items`
- Deselecting all topics is technically valid via `POST /user/topics` — enforce a minimum of 1 selected topic on the frontend to prevent a blank tab bar
- `@tanstack/react-query` v5 has breaking API differences from v4 — pin the version explicitly in `package.json` to avoid install surprises

## Out of Scope

- WebSub / PubSubHubbub integration (deferred to a separate phase)
- Changes to the Archive page (keeps its existing pagination UI)
- Changes to scraping frequency or the backend pipeline
- Multi-user support or new authentication flows
- Mobile-specific layout optimizations