# Proposed edits to `pplugin.md` (rev. 6)

Saved from the review of `linux-checks.md` and `pplugin.md` rev. 6 on 2026-12-09. No edits were applied to `pplugin.md`.

The findings require changes in eight places. The biggest are the `content` vs `parts` correction, the cursor/`order` constraint, and the `session.idle` completion-signal caveat.

---

## 1. Sections that must change

### 1.1 Section 3.1 — row 9 (line 61): message shape + cursor/order

**Old fragment:**

```text
OpenAPI document: "List a session's messages, optionally filtered by type. Follow cursor.next or cursor.previous with the same type filter. Items still in the inbox aren't included." The 11 type values match the documented enum exactly
```

**Proposed replacement:**

```text
OpenAPI document: "List a session's messages, optionally filtered by type. Follow cursor.next or cursor.previous with the same type filter. Items still in the inbox aren't included." The 11 type values match the documented enum exactly. **Gate check (v2.4.3, 2026-12-09):** message items use `text` for user messages, a `content` array for assistant messages, and `outcome` for `idle` items. Follow `cursor.next`/`cursor.previous` without `order`: combining a cursor with `order` returns `400 InvalidCursorError` ("Cursor cannot be combined with order"); the cursor already embeds order and direction.
```

Why: the current row says to follow the cursor but does not warn that `order` must be omitted. An implementer would hit a `400`.

---

### 1.2 Section 3.1 — row 10 (line 62): `/context` has no pagination

**Old fragment:**

```text
OpenAPI document: "Retrieve the active context messages for a session (all messages after the last compaction)." Must not be used as the full transcript
```

**Proposed replacement:**

```text
OpenAPI document: "Retrieve the active context messages for a session (all messages after the last compaction)." Must not be used as the full transcript. **Gate check (v2.4.3, 2026-12-09):** the response is `{ data }` only; it has no cursor and no pagination parameters (`limit` is ignored), and returns all active-context messages.
```

---

### 1.3 Section 3.1 — row 13 (line 65): `parts` → `content`

**Old fragment:**

```text
Assistant message parts include tool parts: schemas `Session.Message.Assistant.Tool` and `Session.Message.ToolState.{Running,Streaming,Completed,Error}`;
```

**Proposed replacement:**

```text
Assistant message `content` entries include tool entries (the runtime field is `content`, not `parts`; schemas `Session.Message.Assistant.Tool` and `Session.Message.ToolState.{Running,Streaming,Completed,Error}`);
```

Why: the runtime response used `content[]`; no `parts` field was observed. This is a factual correction, not just wording.

---

### 1.4 Section 3.3 — after line 134: runtime caveat for `session.idle`

**Append after the existing paragraph ending with:**

```text
`server.connected` (the initial marker on every `/api/event` stream) and `rpc.*` framework events are likewise outside the filter enum.
```

**Proposed addition:**

```text
**Runtime note (2026-12-09):** `session.idle` is in the documented filter enum but did not arrive on `/api/event` in three isolated Linux runs (12–50 s after `session.execution.succeeded`), while the snapshot contained an `idle` message with `outcome: "succeeded"`. Do not use `session.idle` as the sole completion signal; confirm it against the pinned release.
```

---

### 1.5 Section 5 — status bullet (line 206): do not rely on `session.idle`

**Old:**

```text
- `status`: running, waiting, idle, retrying (only verified states; e.g. `session.status`, `session.idle`, `session.retry.scheduled`).
```

**Proposed replacement:**

```text
- `status`: running, waiting, idle, retrying (only verified states; e.g. `session.status`, `session.execution.succeeded`, `session.retry.scheduled`). Idle must be derived from the snapshot `idle` message (`outcome`) or `session.execution.succeeded`; `session.idle` is documented but was not observed in the 2026-12-09 Linux check, so it must not be the sole completion signal.
```

---

### 1.6 Section 5 — stable-ID rule (line 211): text events use message ID + ordinal

**Old:**

```text
Each event carries: a stable ID derived from source identifiers that do not change across partial updates (session ID plus message/part ID, or the durable-log sequence).
```

**Proposed replacement:**

```text
Each event carries: a stable ID derived from source identifiers that do not change across partial updates (session ID plus message ID and, for text, the content ordinal; a tool/part ID where present; or the durable-log sequence when present). Live text events use `assistantMessageID` + `ordinal`, not a separate part ID.
```

Why: `session.text.started/delta/ended` carried `assistantMessageID` and `ordinal`, not a separate part ID. This directly affects deduplication of streaming text.

---

### 1.7 Section 3.2 — criterion 4(g) (line 91): print fallback now verified on Linux

**Old:**

```text
- (g) launch the printed URL in a browser on both OSes, or fall back to printing the manual URL, and locate the per-OS config/plugin paths. The manual URL must always be printed; the 2026-12-08 headless spike could not verify actual launch, so a desktop Linux/Windows test remains required.
```

**Proposed replacement:**

```text
- (g) launch the printed URL in a browser on both OSes, or fall back to printing the manual URL, and locate the per-OS config/plugin paths. The manual URL must always be printed. The 2026-12-09 Linux headless check verified the fallback: `opencode pair` printed the link and exited 0, and `POST /api/pair` returned `expires_in: 300` with auth (401 without auth). Actual browser launch, Windows, and per-OS config/plugin paths remain required.
```

---

### 1.8 Appendix F — spike log: add the 2026-12-09 Linux checks

**Change the heading from:**

```text
## Appendix F — Feasibility spike log (2026-12-08)
```

**to:**

```text
## Appendix F — Feasibility spike log (2026-12-08 and 2026-12-09)
```

**Append after the existing “Effect on the gate” paragraph (line 872):**

```markdown
### F.2 — Linux gate checks (2026-12-09)

Method: a throwaway project at `/tmp/opencode/linux-checks/project`, isolated `XDG_*` directories, and a test server on `127.0.0.1:52011`, using the installed `opencode v2.4.3` and the free model `opencode/deepseek-v4.1-flash-free`. The user's service on `127.0.0.1:49374` was never started, stopped, or reconfigured; the test server was stopped afterwards. Full results are in `linux-checks.md`.

| # | Check | Result |
|---|---|---|
| 6 | Session snapshot (4(a)) | `GET /api/session`, `GET /api/session/{id}`, `GET .../message`, `GET .../context`, and `GET .../message/{messageID}` all returned 200. Messages use `text` (user), `content[]` (assistant), and `outcome` (idle). Pagination works; a cursor cannot be combined with `order` (400 `InvalidCursorError`). `context` returns `{ data }` only, with no cursor. |
| 7 | Live events (4(b)) | `GET /api/event` opened with `server.connected` and then real `session.*` events; durable sequence 1–11 was observed. `session.text.delta` and `session.usage.updated` carry no `durable`; final text is in `session.text.ended`. `session.idle` did not arrive within 12–50 s, while the snapshot contained an `idle` item with `outcome: "succeeded"`. |
| 8 | Manual URL fallback (4(g), Linux) | In a headless isolated environment, `opencode pair` printed the single-use link and exited 0 without launching a browser; `POST /api/pair` returned `expires_in: 300` with auth and 401 without auth. Actual browser launch remains open. |
```

**Append to the existing “Effect on the gate” paragraph, after:**

```text
No secret, pairing code, token, or password is recorded here.
```

**Proposed addition:**

```text
The 2026-12-09 Linux checks close 4(a) and 4(b) on Linux and the print-only part of 4(g); Windows, actual browser launch, and per-OS config/plugin paths remain open.
```

---

### 1.9 Appendix E.3 — add the new spike status (line 858)

**Old paragraph:**

```text
**Spike update (2026-12-08):** Appendix F resolves the Linux plugin-host runtime/HTTP/SSE portion of row 18, the single-service `Service.discover()` proof in row 19, and pairing-code creation via `opencode pair`; the remaining items above stay open.
```

**Proposed replacement:**

```text
**Spike update (2026-12-08):** Appendix F resolves the Linux plugin-host runtime/HTTP/SSE portion of row 18, the single-service `Service.discover()` proof in row 19, and pairing-code creation via `opencode pair`; the remaining items above stay open.
**Linux gate checks (2026-12-09):** Appendix F.2 closes 4(a) and 4(b) on Linux and the print-only part of 4(g); Windows, actual browser launch, and per-OS config/plugin paths remain open.
```

---

## 2. Recommended, non-blocking edits

These do not contradict rev. 6, but they would prevent implementation mistakes.

### 2.1 Section 4.2 — add a per-event `durable` caveat

Insert after the bullet ending “Keep source event type, source sequence number (if present) and timestamps.”:

```text
- **Durability is per event:** in the 2026-12-09 Linux check, `session.text.delta` and `session.usage.updated` carried no `durable` object, while `session.text.started`/`ended` and execution events did. Do not assume `durable.seq` exists on every live event; take final text from `session.text.ended` or the snapshot, and fall back to message/ordinal IDs plus timestamps for ordering.
```

### 2.2 Section 4.1 — Linux pairing status (line 152)

**Old fragment:**

```text
The gate must verify the code-creation flow on each pinned OS release;
```

**Proposed replacement:**

```text
The gate must verify the code-creation flow on each pinned OS release (Linux `opencode pair` verified on v2.4.3 on 2026-12-09, including `POST /api/pair` `expires_in: 300`; Windows remains);
```

### 2.3 Section 4.6 — reflect the verified print fallback (line 195)

**Old fragment:**

```text
The 2026-12-08 spike environment was headless (`DISPLAY` unset, `xdg-open` absent, no Chrome/Firefox), so actual launch remains unverified; always print the manual URL and require a desktop Linux/Windows launch test before claiming support.
```

**Proposed replacement:**

```text
The 2026-12-08 spike environment was headless (`DISPLAY` unset, `xdg-open` absent, no Chrome/Firefox); the 2026-12-09 check verified the manual-URL fallback on Linux headless (`opencode pair` printed the link, exit 0), but actual launch remains unverified. Always print the manual URL and require a desktop Linux/Windows launch test before claiming support.
```

### 2.4 Section 5 — wording consistency

**Old fragment:**

```text
(for example 1 MB per message part)
```

**Proposed replacement:**

```text
(for example 1 MB per message content entry)
```

### 2.5 Appendix E.3 — unresolved list (line 856)

**Old fragment:**

```text
verifying that the pinned release exposes user-facing pairing-code creation for the manual fallback;
```

**Proposed replacement:**

```text
verifying that the pinned release exposes user-facing pairing-code creation for the manual fallback (Linux `opencode pair` verified 2026-12-09; Windows open);
```

---

## 3. Findings that confirm existing text — no edit needed

These are worth recording in `docs/compatibility.md`, but `pplugin.md` already says the right thing:

- **`POST /api/pair` requires existing auth:** already stated in row 19, Section 3.2, Section 4.1, and Section 4.5. The new check returned `401 UnauthorizedError` without auth and `200` with auth.
- **`server.connected` opens every stream:** already in Section 4.2, line 158. Confirmed again; heartbeat comments were also present.
- **XDG-state dependency for discovery:** already in row 19 and Section 4.2, line 160. The isolated `service.json` test confirms the mechanism.
- **`GET /api/event` is best-effort/volatile:** already in row 7 and Section 4.2, line 157. The live check does not change that.
- **`GET /api/session/{id}/message/{messageID}` exists:** already row 9; runtime check returned `200`.

---

## 4. What is still open before the Feasibility Gate can close

### 4.1 Gate criteria still open

| Gate requirement | Status after 2026-12-09 | Remaining work |
|---|---|---|
| **Criterion 1:** every compatibility row Verified or explicitly out of scope | Open | Row 6 payload schemas; row 14 terminal source choice; row 15 reasoning visibility; row 18 actual browser launch/Windows/port conflicts/plugin permissions; row 19 multi-service selection; row 22 macOS decision. |
| **Criterion 2:** event/payload/message schemas copied to `docs/compatibility.md` | Open | Copy `V2EventEncoded`, event payloads, and message schemas from the pinned v2.4.3 release, including `text`/`content[]`/`outcome` and the `durable` behavior. |
| **Criterion 3:** architecture decision recorded | Open | Record A as default / B as optional after 4(f). The current text is still a recommendation, not the gate decision. |
| **4(a) snapshot** | Linux closed; Windows open | Repeat on Windows. |
| **4(b) live events** | Linux closed; Windows open | Repeat on Windows. |
| **4(c) loopback page** | Open for option A; B’s plugin HTTP was verified on Linux | Test A’s bridge `GET /` returns 200 on Linux and Windows. |
| **4(d) discovery/auth** | Linux closed for single-service; Windows open | Repeat `Service.discover()`/`headers()` on Windows with the real state path or `{ file }`. |
| **4(e) terminal/read** | Open | One `GET /api/experimental/session/{id}/terminal/read` on a session with terminal output; no PTY input. Then choose `terminal/read` vs `role=observer`. |
| **4(f) multi-service** | Open | Two isolated services/registration files + `discover()`, or document single-endpoint and add `--endpoint`. |
| **4(g) print fallback** | Linux closed; Windows open | Repeat the headless print test on Windows. |
| **4(g) actual browser launch** | Open on Linux and Windows | Desktop Linux and Windows launch test. |
| **4(g) config/plugin paths** | Open | Locate and record per-OS paths in `docs/compatibility.md`. |
| **Version pin** | Open formally | Record `opencode v2.4.3` and the exact pin in `docs/compatibility.md`. |
| **Pairing-code creation** | Linux CLI verified; Windows open; web UI unverified | Repeat on Windows and explicitly accept or reject CLI-only pairing fallback. |

### 4.2 New follow-up from these findings (not automatically gate-blocking)

- **`session.idle`:** confirm whether it is emitted later, under other conditions, or not at all in v2.4.3. If the adapter uses `session.execution.succeeded` + snapshot `idle` as the completion signal, this does not block the gate, but the decision must be recorded.
- **Tool events were not exercised:** these checks covered text and execution events, not `session.tool.*` or tool `content` entries. Row 13 remains schema-verified only; a runtime tool test would strengthen the gate but is not strictly part of 4(a)/4(b).
- **`session.text.delta`/`session.usage.updated` have no `durable`:** this should be reflected in the adapter design and `docs/compatibility.md`, even if it does not block the gate.
- **`session.status` was not captured:** the status model should not assume it behaves like `session.execution.succeeded` without a runtime check.

**Bottom line:** Linux 4(a), 4(b), and the print-only part of 4(g) can now be treated as closed. The gate still cannot close because Windows is entirely untested and Linux still has 4(c), 4(e), 4(f), actual 4(g) browser launch/config paths, plus the schema copy and architecture decision.
