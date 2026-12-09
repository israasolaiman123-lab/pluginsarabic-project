# Compatibility — OpenCode v2.4.3 on Linux

This document records the OpenCode behavior the MVP relies on. It covers only
what was verified in this project; it is not a full API reference.

## Verified environment

| Item | Value |
|---|---|
| OpenCode | `v2.4.3` |
| OS | Ubuntu 26.04.1 LTS, headless (`DISPLAY` unset) |
| Kernel | Linux `7.0.0-44-generic` |
| Python | 3.10 or newer |
| Service | loopback, normally `127.0.0.1` |
| Verified on | 2026-12-09 |

## Discovery and authentication

- `Service.discover()` from `@opencode/client/service` returned the registered
  endpoint (`http://127.0.0.1:49374` in the spike).
- `Service.headers()` returned a lower-case `authorization` header using Basic
  auth. The credential is never written to this repository.
- `GET /api/info` with those headers returned `200`.
- When the registration file was absent, `Service.discover()` returned
  `undefined` without starting a service.
- `opencode pair` prints a one-time link. The link expires in 5 minutes, and
  reusing it fails. The link must not be stored.

## Session snapshot

- `GET /api/session?limit=50` returns a `data` array. Each session has `id`,
  `title`, and `time.created` / `time.updated`.
- The MVP shows at most 50 sessions.
- `order=asc` and `order=desc` returned the same newest-first order in the
  verified environment. The viewer does not rely on `order` for the session
  list.

## Messages and pagination

- `GET /api/session/{id}/message` returns `data` and `cursor`.
- Without a cursor: `limit=50&order=asc` is accepted.
- With a cursor: send `cursor` alone. Sending `order` with a cursor returns
  `400 InvalidCursorError` (verified).
- Follow `cursor.next` until it is absent. The MVP caps at 50 pages
  (2,500 messages) and renders the last 500.
- Message shapes used by the viewer:
  - user: `type: "user"`, `text: "..."`.
  - assistant: `type: "assistant"`, `content: [{type: "text", text: "..."}]`.
  - idle: `type: "idle"`, `outcome: "succeeded"`.
- `session.idle` was not observed as a live event in three runs. The snapshot
  contains an `idle` message with `outcome: "succeeded"`. The viewer polls the
  snapshot and does not depend on `session.idle`.

## Live events (verified, not used by the MVP)

- `GET /api/event` returns `text/event-stream`.
- The first frame is `server.connected` with `data.stream`.
- Events carry `id`, `created`, `type`, `location`, `data`, and often `durable`
  with `aggregateID`, `seq`, and `version`.
- `session.text.ended` carried the final text (`EVENTS-OK`) in the spike.
- `session.text.delta` and `session.usage.updated` were not durable.
- The MVP does not consume live events; it polls the snapshot.

## Browser and pairing

- In the headless Linux check, `DISPLAY` was unset, `xdg-open` was not
  installed, and `opencode pair` printed the URL instead of opening it.
- The MVP viewer was visually checked by the user in a browser on 2026-12-09;
  no errors were reported.
- The viewer binds to `127.0.0.1` only. Remote use requires SSH port
  forwarding.

## Open items

| Item | Status |
|---|---|
| Windows | Not tested; deferred |
| 4(e) terminal/read | Not implemented in the MVP |
| 4(f) multi-service discovery | Not tested; the MVP uses a single endpoint |
| Full OpenAPI schema extraction | Not done; this document records observed shapes only |
| macOS | Not part of the Linux MVP; not tested |
| Live event streaming | Verified read-only in the spike; not used by the MVP |
| Tool events / tool details | Out of scope |
| Markdown beyond fenced code blocks | Out of scope |

## Evidence

- `linux-checks.md` — Linux 4(a), 4(b), and the 4(g) print fallback.
- `spike-report.md` — discovery and authentication behavior.
- `mvp/test_mvp.py` — deterministic message-shape, cursor, RTL/LTR, auth,
  read-only, and per-line direction tests.
