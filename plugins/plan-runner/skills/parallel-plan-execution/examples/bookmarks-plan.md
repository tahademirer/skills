# Bookmarks Feature Implementation Plan

**Goal:** Users can bookmark articles, list their bookmarks, and get a weekly digest email of bookmarked articles.

**Architecture:** Go API (chi) + Postgres, React web client, a cron worker for the digest.

## Phase A: Backend

### Task 1: Bookmarks table migration

**Files:**
- Create: `api/migrations/0042_bookmarks.up.sql`, `api/migrations/0042_bookmarks.down.sql`

- [ ] **Step 1: Write migration** `bookmarks(user_id, article_id, created_at)` PK (user_id, article_id).
- [ ] **Step 2: Commit**

### Task 2: BookmarkRepo

**Files:**
- Create: `api/internal/repo/bookmark_repo.go`, `api/internal/repo/bookmark_repo_test.go`

**Interfaces:**
- Produces: `func (r *BookmarkRepo) Add(ctx, userID, articleID string) error`, `List(ctx, userID string) ([]Bookmark, error)`

- [ ] **Step 1: Failing tests** against the migrated table.
- [ ] **Step 2: Implement**
- [ ] **Step 3: Commit**

### Task 3: Bookmark HTTP handlers

**Files:**
- Create: `api/internal/handler/bookmark_handler.go`
- Modify: `api/internal/router/routes.go`

**Interfaces:**
- Consumes: `BookmarkRepo.Add`, `BookmarkRepo.List`
- Produces: `POST /api/bookmarks`, `GET /api/bookmarks`

- [ ] **Step 1: Failing handler tests**
- [ ] **Step 2: Implement + register routes**
- [ ] **Step 3: Commit**

### Task 4: Article view counter

**Files:**
- Create: `api/migrations/0042_article_views.up.sql`, `.down.sql`
- Modify: `api/internal/handler/article_handler.go`, `api/internal/router/routes.go`

- [ ] **Step 1: Migration + increment on GET /api/articles/{id}**
- [ ] **Step 2: Commit**

## Phase B: Web client

### Task 5: Bookmark button component

**Files:**
- Create: `web/src/components/BookmarkButton.tsx`, `web/src/components/BookmarkButton.test.tsx`
- Modify: `web/package.json` (add `@heroicons/react`)

- [ ] **Step 1: Failing component test** (calls `POST /api/bookmarks`)
- [ ] **Step 2: Implement**
- [ ] **Step 3: Commit**

### Task 6: Bookmarks page

**Files:**
- Create: `web/src/pages/Bookmarks.tsx`
- Modify: `web/src/App.tsx` (route), `web/package.json` (add `date-fns`)

- [ ] **Step 1: Page lists `GET /api/bookmarks`**
- [ ] **Step 2: Commit**

## Phase C: Digest

### Task 7: Weekly digest job

**Files:**
- Create: `worker/jobs/digest.go`, `worker/jobs/digest_test.go`
- Modify: `worker/main.go` (register cron)

**Interfaces:**
- Consumes: `BookmarkRepo.List`

- [ ] **Step 1: Failing test** with fake mailer
- [ ] **Step 2: Implement + register**
- [ ] **Step 3: Commit**
