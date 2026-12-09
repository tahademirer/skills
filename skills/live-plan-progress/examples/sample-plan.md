# Todo API Rate Limiting Implementation Plan

> **For agentic workers:** Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Limit each API key to 60 requests per minute and return `429` with a `Retry-After` header when exceeded.

**Architecture:** A token-bucket middleware backed by Redis, applied to every `/api/*` route.

## Global Constraints

- [ ] This checkbox is outside any task and must be ignored by the parser.

---

### Task 1: Token bucket in Redis

**Files:**
- Create: `internal/ratelimit/bucket.go`

- [x] **Step 1: Write failing tests** for refill and exhaustion.
  - `TestBucket_Refills` (nested bullet, ignored)
- [x] **Step 2: Implement** `Take(ctx, key) (ok bool, retryAfter time.Duration, err error)`.
- [ ] **Step 3: Commit** `feat(ratelimit): redis token bucket`

### Task 2: HTTP middleware

- [ ] **Step 1: Failing test** — 61st request in a minute gets `429` + `Retry-After`.
- [ ] **Step 2: Implement middleware** and wire it on `/api/*`.
- [ ] **Step 3: Commit**

```go
// - [ ] a checkbox inside a code block is ignored
```

### Task 3: Docs and config

- [ ] **Step 1: Add `RATE_LIMIT_PER_MIN` env** with default 60.
- [ ] **Step 2: Document the 429 contract** in the API readme.

## Review Focus

- [ ] Ignored too.
