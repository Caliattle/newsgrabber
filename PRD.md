# PRD

## Summary
Redesign the newsgrabber Digest experience to support topic-scoped tabs, infinite scroll, expandable article cards, and a settings menu for topic preferences. The backend `/digest` endpoint gains filter and pagination query parameters. React Query is introduced to the frontend for per-tab caching and background polling. WebSub integration is explicitly deferred.

---

## User-visible behavior

- **Topic tabs**: The Digest page renders one tab per topic saved in the user's preferences (`/user/topics`). The first tab is selected by default.
- **Infinite scroll**: Each tab loads articles in pages of 10. Scrolling to the bottom of the list automatically loads the next page. Loading stops when the cumulative item count reaches 100 or all available results have been fetched.
- **Short-list auto-fetch**: If the initial page is not long enough to produce a scrollbar, the next page is fetched automatically on mount without requiring user scroll.
- **Expandable cards**: Each article card shows title, importance score, published date, and source name in collapsed state. Clicking the title expands the card to reveal the full summary text. A "View Original" link is present in both states.
- **Settings menu**: A gear icon appears in the top-right nav bar only when the user is authenticated. Clicking it opens a panel with topic checkboxes (all topics from `/topics`, pre-checked per `/user/topics`) and a logout button. Saving calls `POST /user/topics`; the digest tabs and user-topics cache are immediately invalidated and re-fetched.
- **Minimum topic enforcement**: The settings menu prevents saving with zero topics selected; at least one topic must remain checked.
- **Active tab fallback**: If the currently active tab's topic is deselected via settings, the UI falls back to the first remaining tab automatically.
- **Logout relocation**: The standalone logout button is removed from the nav bar; logout is only accessible through the settings menu.
- **Background polling**: React Query re-fetches digest data every 10 minutes while the app is open. Only the active tab is polled; background tabs refresh on next visit.

---

## Acceptance criteria (testable)

### Backend — `/digest` endpoint

- [ ] `GET /digest?topic_id=<id>` returns only summaries for the specified topic; a request with a valid `topic_id` that has no matching summaries returns `{"items": [], "total_count": 0}`.
- [ ] `GET /digest` without `topic_id` returns HTTP 422 (Unprocessable Entity).
- [ ] `GET /digest?topic_id=<id>&limit=5&offset=0` returns at most 5 items; `GET /digest?topic_id=<id>&limit=5&offset=5` returns the next 5 (non-overlapping by `id`).
- [ ] `GET /digest?topic_id=<id>&limit=101` is rejected with HTTP 422 (limit max is 100).
- [ ] Default `limit` is 10: `GET /digest?topic_id=<id>` returns at most 10 items.
- [ ] Default `offset` is 0: response items match `GET /digest?topic_id=<id>&offset=0`.
- [ ] Every item in the response includes a non-null `source_name` field (string).
- [ ] The response body includes a `total_count` integer representing the total available rows for the topic (independent of `limit`/`offset`).
- [ ] Items are ordered by `importance_score DESC`.
- [ ] Existing pytest suite passes: `pytest backend/tests/` exits 0.
- [ ] New pytest tests covering `topic_id` filter, `limit`/`offset` pagination, `limit > 100` rejection, and `source_name` presence all pass.

### Backend — model / migration

- [ ] `Article` model in `backend/models/models.py` has a `source_name` column (string).
- [ ] If a new migration file was added under `db/versions/`, running `alembic upgrade head` from a clean schema exits 0 and the `articles` table contains a `source_name` column.
- [ ] If no migration was added, the model audit comment (or inline code) confirms `source_name` already exists in the column set and the existing schema matches.

### Frontend — dependencies

- [ ] `frontend/package.json` lists `@tanstack/react-query` with a v5 version specifier (e.g. `"^5.0.0"` or a pinned `5.x.y`).
- [ ] `frontend/package.json` lists `react-intersection-observer`.
- [ ] `npm install` inside `frontend/` exits 0 with no unresolved peer-dependency errors.

### Frontend — App.js

- [ ] `frontend/src/App.js` imports and renders `QueryClientProvider` wrapping the full app tree.
- [ ] `QueryClientProvider` is configured with `staleTime: 600000` (10 minutes).
- [ ] The standalone logout button (previously in the nav bar) is absent from `App.js` render output.
- [ ] `SettingsMenu` component is imported and rendered in the nav area of `App.js`.
- [ ] `SettingsMenu` is conditionally rendered only when a user auth token/session is present (hidden on the login page / unauthenticated state).

### Frontend — api.js

- [ ] `getDigest()` in `frontend/src/api.js` accepts `topic_id`, `limit`, and `offset` parameters and passes them as query string arguments to the `/digest` endpoint.

### Frontend — DigestPage.js

- [ ] `DigestPage.js` fetches `/user/topics` and renders one tab element per returned topic.
- [ ] The first tab is selected/active on initial render.
- [ ] Each tab uses `useInfiniteQuery` keyed by `['digest', topicId]`.
- [ ] `refetchInterval` is set to `600000` (10 minutes) on the query.
- [ ] A sentinel element at the bottom of the article list triggers `fetchNextPage` via `IntersectionObserver` when it becomes visible.
- [ ] `fetchNextPage` is not called when cumulative loaded items ≥ 100.
- [ ] `fetchNextPage` is not called when all pages have been fetched (`total_count` exhausted).
- [ ] On mount, if `total_count > current item count` and no scrollbar exists (list fits in viewport), the next page is fetched automatically.
- [ ] Switching tabs renders the article list for the newly selected topic.

### Frontend — SummaryCard.js

- [ ] In collapsed state, the card displays: article title, importance score, published date, source name (in muted/small text), and a "View Original" link.
- [ ] Clicking the article title toggles the card to expanded state.
- [ ] In expanded state, the card additionally displays the full summary text.
- [ ] A "View Original" link is present in both collapsed and expanded states.
- [ ] Clicking the title again collapses the card back.
- [ ] Expanded/collapsed state is managed via local `useState` (no prop drilling required).

### Frontend — SettingsMenu.js

- [ ] `frontend/src/components/SettingsMenu.js` exists.
- [ ] The component renders a gear icon visible only when the user is authenticated.
- [ ] Clicking the gear icon opens a panel/dropdown.
- [ ] The panel lists all topics from `GET /topics` as checkboxes, with topics from `GET /user/topics` pre-checked.
- [ ] A "Save" action calls `POST /user/topics` with the selected topic IDs.
- [ ] After a successful save, React Query caches keyed `['digest']` and `['userTopics']` are invalidated.
- [ ] The Save button is disabled (or shows an error) when zero topics are checked.
- [ ] The panel includes a logout button that logs the user out.
- [ ] If the active tab's topic is deselected and saved, `DigestPage.js` falls back to displaying the first remaining tab.

---

## Non-goals

- WebSub / PubSubHubbub integration (deferred to a separate phase).
- Changes to the Archive page or its existing pagination UI.
- Changes to scraping frequency, CronJob schedules, or the backend pipeline.
- Multi-user support or new authentication flows.
- Mobile-specific layout optimizations.
- React Query polling of background (non-active) tabs.

---

## Test plan

1. **Backend unit tests** — `pytest backend/tests/` must exit 0 with no failures. New test file (e.g. `backend/tests/test_digest_pagination.py`) must include cases for: `topic_id` filter correctness, `limit`/`offset` slicing, `limit=101` → 422, missing `topic_id` → 422, `source_name` non-null in every response item, `total_count` accuracy.
2. **Model audit** — `grep -n "source_name" backend/models/models.py` must return a match on the `Article` model.
3. **Migration check** — if any file exists under `db/versions/` newer than the baseline, run `alembic upgrade head` against a fresh test DB and assert the `articles.source_name` column exists.
4. **Dependency install** — `cd frontend && npm install` exits 0; `npm ls @tanstack/react-query` shows a v5 resolution; `npm ls react-intersection-observer` shows a resolved version.
5. **QueryClientProvider presence** — `grep -n "QueryClientProvider" frontend/src/App.js` returns at least one match.
6. **SettingsMenu file exists** — `test -f frontend/src/components/SettingsMenu.js` exits 0.
7. **Logout removed from nav** — `grep -n "logout" frontend/src/App.js` must not reference a standalone logout button outside of `SettingsMenu` usage.
8. **api.js signature** — `grep -n "topic_id" frontend/src/api.js` returns a match confirming the parameter is forwarded.
9. **refetchInterval configured** — `grep -n "refetchInterval" frontend/src/pages/DigestPage.js` returns `600000`.
10. **Minimum topic guard** — inspect `SettingsMenu.js` for logic that disables save or shows an error when the selected topic array is empty (static code review or a Jest test asserting the Save button's `disabled` state).
11. **End-to-end smoke test** (manual or Playwright): log in → Digest page renders tabs → scroll to bottom loads more cards → expand a card → gear icon opens settings → deselect topics → save → tabs update → logout via settings menu.