# Review Report — `pplugin.md`, rev. 5 → rev. 6

- **Review date:** 2026-12-08
- **Scope:** section-by-section review of `pplugin.md` rev. 5; corrections applied directly to the plan; no implementation code written.
- **Backup:** `pplugin.rev5.backup.md`, created before any edit. MD5 `9dab6dec1461ac4021a7b55024821a45`, 88,633 bytes. It was re-checked after the edits and is unchanged.
- **Result:** `pplugin.md` is now rev. 6, with a new Appendix E and a corrected Appendix B.2 note. This report records every issue found, every change made, and every claim that could not be verified.

---

## 1. Method and evidence

The review did not trust the citations of rev. 5. Each external claim was checked against primary sources retrieved on 2026-12-08:

- **Official OpenAPI document:** `https://opencode.ai/docs/openapi.json` (1,047,755 bytes). It was downloaded and analysed programmatically for path/operation/schema counts, enum values, union membership, route descriptions, parameters, and response codes.
- **Official documentation pages:** the plugins page, the server-plugin API page, the JavaScript client page, the TUI-plugin page, the V1-migration page, and the repository page.
- **Existing retrieved copies** in `/tmp/opencode/review/` were used for text searches: `openapi.json`, `client.html`, `server.html`, `plugins.html`, `tui.html`, `overview.html`, `migrate.html`, `github.html`.
- **Local integrity checks:** the backup checksum, the Markdown structure, the 101-value event list, heading/appendix numbering, and table shapes.

No network access to an actual running OpenCode v2 binary was available. Claims that require runtime observation are listed in Section 4 as unverified; they were not converted into facts.

---

## 2. Claims independently confirmed

These checks succeeded and required no correction (except where a clarification is noted):

| # | Claim | Result |
|---|---|---|
| 1 | OpenAPI version and size | OpenAPI **3.1.0**; **166 paths**, **205 operations**, **579 schemas**; 1,047,755 bytes. The counts match the API-reference page. |
| 2 | `GET /api/event` `types` enum | Exactly **101** values; the list in Section 3.3 matches the enum set-for-set and in the same order. |
| 3 | `V2Event` union | Exactly **106** members: 101 filterable types + `server.connected` + `V2Event.rpc` (`^rpc.`) + three `experimental.space.*` types. `session.status` uses the `SessionStatusUpdated` variant and does not add a 102nd filter value. |
| 4 | Event-stream contract | `GET /api/event` is documented as **volatile by contract**: a slow consumer overflows and fails the stream, and events during disconnection are missed. The filter description says “Only send events of these types, plus the initial server.connected event. When omitted, all events are sent.” |
| 5 | Message-type enum | The 11 values `user`, `assistant`, `system`, `synthetic`, `skill`, `shell`, `compaction`, `idle`, `agent-switched`, `model-switched`, `location-switched` match exactly. |
| 6 | PTY routes | `GET /api/pty` (includes exited sessions until removal), `POST /api/pty`, `GET /api/pty/{ptyID}`, `PUT /api/pty/{ptyID}` (title/viewport, not keystrokes), `DELETE /api/pty/{ptyID}`, `GET /api/pty/{ptyID}/connect` (streams output **and accepts input**), `POST /api/pty/{ptyID}/connect-token`. |
| 7 | Persistent-PTY routes | `GET/PUT/DELETE /api/experimental/persistent-pty/{ptyID}`; the PUT is resize/rename; `GET`, `DELETE`, `GET .../snapshot`, and `POST .../connect-token` have no descriptions. The connect route documents `input_protocol`, `takeover`, and `role` (`controller` default, or `observer`), so it is input-capable. |
| 8 | Session-terminal routes | `GET /api/experimental/session/{sessionID}/terminal/read` has summary “Read the session's most recently controlled terminal” and description “Read the last physical rows without changing selection or taking control … Returns null when no current terminal exists”; it carries its own experimental disclaimer. `GET/POST /api/experimental/session/{sessionID}/terminal` have no descriptions. |
| 9 | Pairing bootstrap | `POST /api/pair` lists `200/400/401`; the 401 is `UnauthorizedError`, so it requires an existing credential. `GET /auth/connect/{code}` is the documented redemption route. |
| 10 | Experimental disclaimer distribution | The in-description suffix “Experimental: may change without compatibility guarantees” appears on **48** experimental endpoints, inconsistently; it is absent from the session-log endpoint's own description. |
| 11 | `Service` API | The client docs document `Service.discover()` (“returns a healthy registered endpoint without starting a process”), `Service.ensure()` (“starting one when needed”), `Service.headers(endpoint)`, and `Service.stop()` (“stops the exact registered service instance”), plus `opencode serve --service`, a registration-file example, and a `version` compatibility predicate. |
| 12 | `opencode.json(c)` | Used in **both** the plugins page and the server-plugin page as shorthand for either `opencode.json` or `opencode.jsonc`. Rev. 5's “mangled rendering” claim was wrong. |
| 13 | Plugin configuration and package | The V2 config key is `plugins` (array); the package exposes `"."`/`"./server"`, `"./tui"`, `"./gui-experimental"`, `"./rpc"`; `Plugin.define({ id, setup(ctx) })`; local `.opencode/plugins/` and global `~/.config/opencode/plugins/`; CLI commands `opencode plugin add/list/check/update/remove`; reload with `opencode service restart`. |
| 14 | Plugin context surface | The rendered `SessionContext` includes the mutating methods listed in row 16, including `form.reply/cancel` and `instructions.entry.put/remove`; `session.fork` is **not** a `ctx` method (it is a hook name and an HTTP route). A plugin can therefore violate read-only, which justifies technical enforcement. |
| 15 | Per-location plugin instances | A plugin instance is created per location; several projects/workspaces can coexist. |
| 16 | TUI plugin and V1 split | The TUI part exposes Markdown code-block and inline-math renderers. V1 plugins use `server()`, the `plugin` key, and the `@opencode-ai/plugin` scope, and do not run in V2. |
| 17 | Repository license and tap | The `anomalyco/opencode` repository shows MIT; the README references an `opencode-v2` tap. The npm package's shipped license remains unverified (Section 4). |

---

## 3. Issues found and changes made

Severity meanings: **Critical** = could invalidate a core requirement or the architecture; **Substantive** = wrong behaviour, missing capability, or contradictory requirement; **Moderate** = unclear requirement or missing test/security detail; **Minor** = editorial or traceability.

### 3.1 Document-level

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| D-01 | Title, revision block | Minor | The document was still labelled rev. 5 and did not point to a rev. 6 review log. | Retitled to **rev. 6**; the revision note now says this is an independent review of rev. 5, lists the scope, and points to Appendix E and this report. |
| D-02 | Appendix B.2 item 2 | Substantive | Rev. 3 “corrected” a claim that `opencode.json(c)` was a mangled rendering; that diagnosis is false and was still presented as history without a correction. | Added an explicit **“Correction (rev. 6)”** note: the notation is deliberate documentation shorthand for either filename. The historical text is preserved. |
| D-03 | Appendix A heading, Appendix D heading, D.2 item 6 | Minor | The historical appendices still recommend stopping services with `Service.stop()` and locking `dir="auto"`, which contradict rev. 6, and use obsolete criterion numbers. | Added a note at the start of Appendix A that Appendices A–D are historical and the current sections/Appendix E govern; added an Appendix D note that `3.2(d)`/`3.2(4e)` became `4(d)`/`4(e)` and that the lifecycle advice is superseded; appended a “Superseded in rev. 6” note to D.2 item 6. |
| D-04 | Appendix E | — | There was no rev. 6 review log. | Added Appendix E with the verification log, the substantive fix list, and the updated verified/recommended/unresolved split. |

### 3.2 Non-negotiable requirements

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| R-01 | Section 2, requirement 1 | Critical | “Never rewrite content” contradicted the plan's own Markdown rendering and ANSI styling. A literal reading would forbid rendering. | Scoped the rule to **source data**: presentation may render Markdown and terminal styling, but the source string is unchanged and the explicit Copy action always returns it exactly. |
| R-02 | Section 2, requirement 2 | Critical | “Never insert invisible control characters” implied the companion must also strip source characters, contradicting requirement 1 and making byte-exact Copy impossible. The guard list also omitted U+200C/U+200D from one test. | Reworded to **never insert or synthesize** controls; source controls are preserved exactly and must not be added, removed, moved, or duplicated. Added U+200C/U+200D to the test guard. |
| R-03 | Section 2, requirement 3 | Substantive | “Supported, documented interfaces” excluded the experimental endpoints the plan relies on for the durable log and terminal read. | Allowed experimental endpoints only behind the adapter interface and documented fallback required by the gate; they are never the sole source of required data. |

### 3.3 Feasibility gate and API table

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| G-01 | Row 3 | Substantive | The row called `opencode.json(c)` a mangled rendering and named only `opencode.jsonc`. | Now states the notation is shorthand for either `opencode.json` or `opencode.jsonc`; the gate must verify which filenames the pinned release accepts and document both. |
| G-02 | Row 14 | Moderate | The terminal/read summary and description were paraphrased; the `lines` parameter's effect was unstated. | Replaced with the exact summary/description, including “Returns null when no current terminal exists”; clarified that `lines` only selects how much output is read. |
| G-03 | Row 18 | Substantive | The row conflated the local HTTP/SSE listener and browser launch (relevant to both options) with the plugin host's runtime and permissions (option B only). | Split the unknowns: option A needs listener/port/browser tests on Node LTS; option B additionally needs the plugin host runtime, permissions, HTTP/SSE serving, and browser launch verified. |
| G-04 | Row 19 | Critical | Rev. 5 used `Service.ensure()`/`Service.stop()` as part of normal operation. Starting or stopping OpenCode is outside read-only scope, and a newly started service has no existing session. Multiple registered services were unaddressed, and the manual pairing fallback was missing. | Default is now `Service.discover()` + `Service.headers()`; `ensure()`/`stop()` are explicitly forbidden in normal operation. Added multiple-service selection (criterion 4(f)) and the manual `GET /auth/connect/{code}` fallback, with a gate requirement to verify that user-facing pairing-code creation exists. |
| G-05 | Section 3.2 | Substantive | The criteria were an unlabeled block, and several references used the obsolete “3.2d”. Multi-service selection, browser launch, and per-OS config/plugin paths were missing. | Labeled criteria **(a)–(g)**; added (f) multi-service selection/`--endpoint` override and (g) browser launch/manual fallback/per-OS paths; replaced “3.2d” with “4(d)” and added 4(f). |
| G-06 | Section 3.3 | Minor | The 101-value list and the 106-member union were correct, but the `session.status` variant could be read as a 102nd filter value. | Clarified that `session.status` maps to `SessionStatusUpdated` and adds no value; re-counted the list after editing (101 values, 101 unique). |

### 3.4 Architecture

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| A-01 | Section 4.1 table | Moderate | The “Unknowns” cells were stale after row 18/19 changes: option A still implied discovery was unknown, and option B omitted multi-service selection. | Updated both cells: A's remaining unknowns are browser launch, port behavior, and multi-service selection; B additionally has plugin runtime/permissions/HTTP/SSE/browser launch. |
| A-02 | Section 4.1 recommendation | Critical | It recommended `ensure()` as a documented path and did not state that starting OpenCode is out of scope; the fallback was vague. | Recommendation now uses attach-only discovery, never starts/stops OpenCode, and defines the manual fallback as a user-created pairing code redeemed through `GET /auth/connect/{code}` in the isolated auth module. |
| A-03 | Section 4.2 | Substantive | There was no rule for an OpenCode restart with a new port/token; a cached endpoint or credential would fail silently. | Added: re-run `Service.discover()`/`Service.headers()` after disconnect, process exit, or endpoint change, and resynchronize from a fresh snapshot; never cache ports/tokens across restarts. |
| A-04 | Section 4.3 | Substantive | The bridge had no bridge-level event IDs, no bounded replay buffer, no backpressure rule, no heartbeats, and no session-switch reset; SSE resume could silently skip events. | Added monotonic bridge IDs, `Last-Event-ID`, bounded replay with “fresh snapshot on overflow”, heartbeat comments, one active session per viewer connection, and session-switch reset semantics; multiple tabs keep independent cursors. |
| A-05 | Section 4.5(1) | Critical | It said “all OpenCode access” goes through the read-only client, then carved out auth, but still prescribed `ensure()`/`stop()`; it also did not state that the CLI never starts a service. | Renamed the rule to **data-plane** access, moved discovery/auth into `src/opencode/auth.ts`, forbade `ensure()`/`stop()`, added the manual pairing fallback, and required “if discovery fails: print instructions and exit; never start a service.” |
| A-06 | Section 4.5(2) | Substantive | The explicit forbidden-route list omitted the verified mutating `DELETE /api/pty/{ptyID}`. | Added it to the list (the positive allowlist already covered it, but the explicit list is part of the reviewable contract). |
| A-07 | Section 4.6 | Moderate | WSL2 was not treated as a remote/VM case, even though OpenCode-in-WSL + browser-on-Windows is common. | Added WSL2 and the WSL port-forwarding equivalent. |
| A-08 | Section 4.3 | Minor | The plan said a WebSocket “conflicts with the read-only guarantee”; a transport does not by itself grant write access, so the justification was inaccurate. | Reworded: the viewer is one-way, so WebSocket bidirectionality is unnecessary and widens the attack surface; the choice remains SSE. |

### 3.5 Event and data model

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| E-01 | Section 5 | Critical | “Stable ID … otherwise a deterministic hash” would change on every streaming delta and break deduplication/update-in-place. | Stable IDs must come from source identifiers that do not change across partial updates (session/message/part ID or durable-log sequence); content hashes are only for immutable events with no source ID, never for streaming deltas. |
| E-02 | Section 5 | Substantive | Deduplication and partial-update replacement rules were not stated. | Added: dedupe by stable ID; a partial update with the same ID replaces the existing item rather than creating a new one. |
| E-03 | Section 5 | Substantive | Session scoping and multi-tab behavior were undefined; events from a previous session could leak into the next. | Added one active session per viewer, full reset on switch, and independent cursors per tab. |
| E-04 | Section 5 | Moderate | Only item counts were bounded; single oversized/binary outputs could exhaust memory or corrupt the DOM. | Added per-response/per-part caps (for example 1 MB), binary/non-UTF-8 detection, placeholder rendering, and “keep raw bytes out of the DOM.” |

### 3.6 Arabic and bidirectional rendering

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| B-01 | Sections 6.1, 6.2 | Critical | The plan used `dir="auto"` for blocks and simultaneously promised a streaming **lock**. `dir="auto"` cannot be locked: its direction is recomputed as text changes. | Compute the first strong character, set an explicit `dir` once known, and use `dir="auto"` only as the pre-first-strong-character fallback. Added a dedicated locking bullet and aligned the streaming test. |
| B-02 | Section 6.1 | Substantive | “Code and terminal panels stay LTR” contradicted Section 6.3's per-line plaintext mode for Arabic terminal output. | Code panels stay LTR; terminal/tool-output panels keep an LTR block for source order but use per-line plaintext so Arabic lines read naturally. |
| B-03 | Section 6.3 | Critical | Terminal/tool output can contain ANSI escapes and other control bytes; the plan had no rendering or copy rule, so raw escapes could reach the DOM or disappear from Copy. | Added an ANSI-aware renderer that emits only safe styled text, escapes/omits unknown sequences, and never injects raw escapes. Copy returns the raw source including escapes; selection returns visible characters after parsing. |
| B-04 | Section 6.5 | Moderate | Highlighting by wrapping matches in `<mark>` would split Arabic words and break shaping/joining. | Prefer the CSS Custom Highlight API (`::highlight`) or an overlay; do not wrap matches in `<mark>` inside Arabic words; never insert text or split shaped letters. |
| B-05 | Section 6.6 | Substantive | The corpus had no ANSI case and no source-bidi-control case; the control guard omitted ZWJ/ZWNJ; the copy-fidelity row said terminal/tool output must match the source exactly, contradicting the new ANSI selection rule. | Added ANSI/control and source-bidi rows; added U+200C/U+200D to the guard; rewrote copy fidelity to distinguish exact-source Copy from visible-selection Copy and to require exact matches only where that is true (code). |
| B-06 | Section 7 | Moderate | There was no way to reveal bidi controls already present in untrusted source (Trojan-Source-style spoofing). | Added an optional “show invisible characters” toggle, default off, that reveals code points without changing text or Copy output. |

### 3.7 UI and security

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| S-01 | Section 8 launch flow | Substantive | The heading claimed “no secrets in URLs or logs” while the one-time code is intentionally in the URL fragment; the actual risk is the server/application logs, not the fragment. | Reworded to “without secrets reaching the server or application logs”; stated that the fragment is not sent in HTTP requests and the CLI must not log the URL. |
| S-02 | Section 8 Host allowlist | Critical | The `localhost` rationale was wrong for a literal `127.0.0.1` URL (there is no DNS/Happy-Eyeballs path), and allowing `localhost` would receive no `127.0.0.1` cookie because cookies are host-scoped. | Allowlist is exactly `127.0.0.1:<port>` (`[::1]` only if IPv6 is enabled). `localhost` is rejected unless the bridge implements a canonical redirect to `127.0.0.1`. |
| S-03 | Section 8 credentials | Substantive | The bridge was told never to forward credentials but not to keep them memory-only or to avoid forwarding upstream error bodies/headers/stack traces. | Credentials are memory-only, never written to disk/logs/crash reports/URLs; upstream errors are reduced to a generic code and redacted local detail. |
| S-04 | Section 8 content handling | Substantive | Markdown link schemes were unrestricted; upstream JSON was implicitly trusted; existing source controls had no policy; the code-exchange POST had no body limit/timeouts. | Restricted schemes to `http:`, `https:`, `mailto:`; blocked `javascript:`/`data:`/`file:`; added runtime validation with fail-closed `unknown` items; documented source-control preservation and the show-invisibles aid; added a 4 KB POST limit and upstream timeouts. |
| S-05 | Section 8 CSP | Moderate | `style-src 'self'` forbids inline styles, but the plan allowed React without explaining how styles would be delivered; a casual implementation would relax the policy to `'unsafe-inline'`. | Added explicit guidance: external scripts/styles and classes; nonce/hash only if unavoidable; never `'unsafe-inline'`. |
| S-06 | Section 13/17 wording | Minor | “No secrets in URLs” and “no remote requests” were not consistently reflected in the Definition of Done and tests. | Added no-remote-request and no-service-start/stop checks to the acceptance tests and Definition of Done. |
| S-07 | Section 8 privacy; Section 4.1 table | Substantive | “Keep all traffic local unless the user explicitly configures otherwise” contradicted the no-remote-request guarantee. The option-A read-only summary also ignored the isolated auth module. | Traffic stays local; no remote-send option; remote/VM access is port forwarding only. The table now says “allowlisted GET requests plus an isolated discovery/auth module.” |
| S-08 | Section 8 Origin validation | Moderate | The rule said “reject mismatches” but never stated the expected origin or what to do when `Origin` is absent. | The only accepted origin is `http://127.0.0.1:<port>`; mismatches and unexpected missing `Origin` headers are rejected. |

### 3.8 Technology, platform, testing, and release

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| T-01 | Section 9 OpenAPI | Substantive | Official types are compile-time only; generated types could silently drift from the pinned document; no runtime validation was required. | Generate types from the pinned OpenAPI document, commit them, fail CI on drift, and add a runtime validator at the adapter boundary that fails closed to `unknown`. |
| T-02 | Section 9 `@opencode/client` | Substantive | The dependency list still advertised `ensure()` as part of normal operation. | Now lists only `discover()`/`headers()` and states that `ensure()`/`stop()` are not used in normal operation. |
| T-03 | Section 9 runtime/browser | Moderate | “Current LTS” is floating, and there was no browser baseline. | Pin a specific Node LTS major in the lockfile/CI; define the first-release browser baseline (latest two stable Chrome/Edge and Firefox on Linux/Windows); record it in `docs/compatibility.md`. |
| T-04 | Section 10 | Moderate | WSL2 was absent, and per-OS config/plugin paths were only a warning. | Added WSL2 as a remote/VM case and kept the requirement to verify actual per-OS config/plugin paths at the gate. |
| T-05 | Section 11 unit tests | Moderate | The list predated stable IDs, runtime validation, unknown events, ANSI, source controls, session switching, and caps. | Expanded the unit-test list accordingly. |
| T-06 | Section 11 integration/security | Substantive | No tests for restart/token rotation, multi-service selection, terminal/ANSI, oversized POST, `javascript:` links, log leakage, or forwarded error details. | Added all of them, including a real-release terminal/ANSI test and a no-remote-request assertion. |
| T-07 | Section 11 E2E/acceptance | Moderate | “Mobile and desktop” was out of scope; acceptance did not test ANSI or the no-remote-request guarantee. | Replaced with narrow/wide desktop; added ANSI/copy and no-remote-request acceptance steps. |
| T-08 | Section 13 | Moderate | Phases used the old criterion number and did not include multi-service, browser baseline, ANSI, or replay/backpressure work. | Phase 0 now includes 4(d)/4(f)/browser/config paths; Phase 1 includes multi-endpoint selection; Phase 2 includes SSE IDs/replay; Phase 4 includes ANSI; Phase 6 includes the browser baseline. |
| T-09 | Section 14 | Moderate | README requirements omitted the browser baseline, ANSI/copy semantics, source controls, both config filenames, and vulnerability reporting. | Added all of them, plus the remote/VM/WSL case and the no-telemetry/no-remote-request statement. |
| T-10 | Section 15 | Moderate | Bundled fonts needed the full OFL text and Reserved Font Name handling; there was no affiliation/trademark disclaimer. | Added both. The npm-shipped license of `@opencode/plugin` remains an explicit gate item. |
| T-11 | Section 16 | Moderate | The risk table lacked browser/font differences, ANSI injection, Trojan-Source spoofing, oversized/binary output, multi-service discovery, and restart/token rotation. | Added all six risk rows and mitigations. |
| T-12 | Section 17 | Critical | The Definition of Done said terminal output “remains LTR”, contradicting the per-line plaintext requirement, and omitted browser baseline, no-remote requests, no-start/stop, and memory caps. | Rewrote the terminal item (source order preserved, Arabic readable, exact Copy), added the browser/no-remote/no-lifecycle/caps items. |
| T-13 | Section 18 | Minor | The reference list lacked the HTML `dir` algorithm, the CSS Custom Highlight API, and Trojan Source; the verification note stopped at rev. 5 and claimed every link had been retrieved. | Added the three references; updated the note to rev. 3–6 / Appendix E.1 and limited the retrieval claim to the OpenCode documentation links, with a recheck note for standards/licensing links. |
| T-14 | Section 19 | Minor | Item 3 still used only rows 18–19; item 6 said “keep the no-control-characters rule”, which was ambiguous after R-02. | Item 3 now includes criterion 4(f); item 6 says “never add controls and preserve source controls exactly”. Added Appendix E to item 9. |

### 3.9 Appendix E

| ID | Location | Severity | Issue | Change made |
|---|---|---|---|---|
| AP-01 | Appendix E.1 | — | No rev. 6 verification log existed. | Added 14 checked claims with results and evidence, including the 101/106 arithmetic, the 48 disclaimers, the `Service` API, and `opencode.json(c)`. |
| AP-02 | Appendix E.2 | — | No summary of the rev. 6 fixes existed. | Added 19 substantive fix entries. |
| AP-03 | Appendix E.3 | — | The verified/recommended/unresolved split was stale. | Rebuilt it; every runtime-only item is explicitly marked unresolved. |

---

## 4. Claims that could not be verified

These are **not** presented as facts in rev. 6. Each is either marked “Needs investigation”, deferred to the gate, or recorded as a design requirement rather than an external claim.

### 4.1 OpenCode runtime and release-specific behaviour

1. **Exact v2 release to pin.** The docs do not state one release number. The pin must come from the installed binary (`opencode --version`) and the repository tag.
2. **Per-event payload field details.** Event *names* and the `V2EventEncoded` schema were verified, but the full field-level payload for every event was not enumerated. Section 3 row 6 requires copying them into `docs/compatibility.md` at the gate.
3. **Actual `Service.discover()` success against a running server.** The API and its documented contract were verified, but no runtime spike was run. The gate must prove discovery/authentication on Linux and Windows, including the failure mode. It must also verify that the pinned release exposes a user-facing way to create the pairing code used by the manual fallback; `POST /api/pair` alone cannot bootstrap it.
4. **Multi-service selection.** The documented `discover()` contract returns one healthy registered endpoint; behaviour with several registered services is not documented. Gate criterion 4(f) requires either selection logic or a documented single-endpoint limitation plus `--endpoint`.
5. **Restart/token rotation.** No runtime evidence confirms how OpenCode re-registers after a restart or whether the token changes. Rev. 6 therefore requires re-discovery and a fresh snapshot, not a cached endpoint.
6. **`role=observer` read-only behaviour.** The parameter is documented, but there is no proof that `observer` rejects every input path. It remains a gate-evaluable candidate, not an approved data source.
7. **Undocumented PTY/session-terminal routes.** `GET/DELETE /api/experimental/persistent-pty/{ptyID}`, `GET .../snapshot`, `POST .../connect-token`, `POST .../shutdown`, `POST .../handoff`, and `GET/POST /api/experimental/session/{sessionID}/terminal` have no descriptions. They are not allowlisted.
8. **Plugin host runtime and permissions.** Whether option B runs on Bun or Node, whether it can serve HTTP/SSE, and whether it can open a browser are not stated in the pages read.
9. **User-visible reasoning.** `session.reasoning.*` events exist, but whether the pinned release shows that content to its user is undecided; row 15 keeps it “Partially verified”.
10. **macOS support.** Not tested; evaluated only after Linux and Windows.
11. **Windows per-OS config/plugin paths.** `~/.config/opencode` is not the standard Windows location; the actual paths must be verified at the gate.

### 4.2 Browser, security, and rendering behaviour

12. **`Secure` cookie on `http://127.0.0.1`.** Browser behaviour differs; the plan requires per-browser testing because "loopback is a trustworthy origin" is not enough to assume `Secure` is accepted.
13. **`localhost` canonical redirect / cookie scoping.** The design rejects `localhost` by default, but the exact redirect and cookie behaviour was not tested in a browser. This is a design decision, not an externally verified fact.
14. **DNS-rebinding resistance.** The Host/Origin reasoning is standard, but no penetration test was run. It remains a security requirement and test case.
15. **CSP with the chosen UI framework.** The policy is a design requirement; whether the eventual React/Vite build emits inline styles or scripts must be checked in implementation, hence the explicit nonce/hash note.
16. **ANSI renderer behaviour.** No ANSI renderer was built or tested. The exact escaped-placeholder policy and the Copy/selection split are requirements to implement and test, not verified browser behaviour.
17. **Arabic terminal rendering hypothesis (Section 1.1).** The claim that OpenCode's terminal UI usually lacks full bidi/shaping is explicitly a hypothesis; `docs/architecture.md` must confirm it before it is stated as fact.
18. **Browser baseline.** The exact supported versions are a release decision; no browser matrix was executed in this review.
19. **No-remote-request guarantee.** This is a design/CI requirement; it was not measured in a built viewer.

### 4.3 Licensing and packaging

20. **npm-shipped license of `@opencode/plugin`.** The GitHub repository is MIT, but the npm tarball's license text/field was not verified. Section 15 keeps this as a gate item.
21. **Font licenses.** The plan requires the full OFL text and Reserved Font Name compliance per bundled font; the actual font files are not yet chosen.

### 4.4 Documentation wording

22. **`opencode.json(c)` is shorthand.** Both pages use it, but the pinned release's accepted filenames still need verification. Rev. 6 says this explicitly rather than asserting one filename.
23. **Session-log endpoint experimental status.** The endpoint's own description lacks the standard disclaimer, but its `experimental.` route prefix is documented. The plan treats it as experimental; this is an interpretation, not a verbatim disclaimer.

---

## 5. Consistency checks after editing

- **Event vocabulary:** Section 3.3 contains exactly **101** values, all unique, matching the filter enum order. The union is described as **106** members with the correct arithmetic.
- **Headings:** Sections 1–19 plus Appendices A–E are present; no duplicate or missing section numbers.
- **Tables:** all Markdown tables have consistent pipe counts for their column count (3, 4, or 5 pipes); no broken rows were introduced.
- **Terminology:** “criterion 4(d)”/“4(f)” is used in the live text; obsolete `3.2d`/`3.2(d)` references remain only in the historical appendices, with a note in Appendix D.
- **Contradictions removed:** Markdown/ANSI presentation vs exact source; source controls vs no-controls rule; `dir="auto"` vs streaming lock; terminal LTR vs per-line plaintext; “no secrets in URLs” vs fragment-based code; Host allowlist vs `localhost` cookie scope.
- **Backup:** `pplugin.rev5.backup.md` remains byte-identical: MD5 `9dab6dec1461ac4021a7b55024821a45`, 88,633 bytes.
- **No implementation code:** only Markdown was edited/created.

---

## 6. Files

| File | Status |
|---|---|
| `pplugin.md` | Updated to rev. 6; new Appendix E; corrected Appendix B.2 note; historical appendices otherwise preserved. |
| `pplugin.rev5.backup.md` | Unchanged backup of rev. 5; checksum verified before and after. |
| `review-report.md` | This report. |

**Next step:** stop here and wait for the user's approval of rev. 6 before any implementation work. Critical unresolved items remain the runtime gate items in Section 4.1 (pinned release, discovery spike, multi-service selection, browser/port/config-path verification) and the security/browser checks in Section 4.2.
