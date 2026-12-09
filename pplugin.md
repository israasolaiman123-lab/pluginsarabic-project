# pplugin.md — OpenCode Arabic/RTL Browser Companion (Revised Plan, rev. 7)

> Revision date: 2026-12-09.
> Status: **Plan only. Implementation must not start until the Feasibility Gate (Section 3) is closed.**
> Rev. 6 is an independent, section-by-section review of rev. 5. It fixes the errors, contradictions, gaps and unverifiable claims recorded in Appendix E and in `review-report.md`, and keeps every requirement of the original plan and of rev. 2–5 unless this revision explicitly narrows it. The external claims were re-verified against the official OpenAPI document and the official documentation on 2026-12-08. Findings of earlier revisions remain in Appendices A–D for traceability; the rev. 6 review log is Appendix E.
>
> **Spike addendum (2026-12-08):** the v2.4.3 feasibility spike is recorded in Appendix F, and only its five findings are applied here. Implementation has not started; the Feasibility Gate remains open.

## 1. Project Goal

Build an open-source, **read-only** companion for OpenCode v2 that displays, in a browser tab, the information OpenCode already shows to its own user (messages, tool activity, status, errors), with correct rendering of Arabic and mixed Arabic/English text.

### 1.1 Problem statement

Arabic text in OpenCode's terminal UI can appear disconnected or reordered when it is shown inside a terminal emulator (for example, the VS Code integrated terminal). Terminal UIs place text cell by cell and usually do not perform full Unicode bidirectional layout or Arabic letter shaping. This hypothesis must be confirmed and documented in `docs/architecture.md` before it is stated as fact. A browser performs bidi layout and Arabic shaping natively, so the companion shows the same content in a browser where it can be read correctly.

### 1.2 In scope

- Display user-visible OpenCode session content in a browser, correctly laid out.
- Work on Linux and Windows. Evaluate macOS.
- License: GNU AGPL-3.0-or-later.

### 1.3 Out of scope (non-goals)

- Fixing or replacing OpenCode's terminal UI.
- Sending prompts, approving permissions, answering forms, interrupting runs, editing files, or any other control of OpenCode.
- Showing hidden model reasoning, hidden prompts, or credentials.
- Persisting transcripts by default.

## 2. Non-Negotiable Requirements

1. Preserve the exact original Unicode text as source data. Never reverse strings, reorder characters manually, normalize, trim, or rewrite content to make it look right. Presentation may render Markdown structure and terminal styling (Sections 6.3 and 6.4), but the source string is kept unchanged and the explicit Copy action always returns it exactly.
2. **Never insert or synthesize invisible Unicode control characters** (LRM U+200E, RLM U+200F, ALM U+061C, LRE/RLE/PDF U+202A–202C, LRO/RLO U+202D–202E, LRI/RLI/FSI/PDI U+2066–2069, ZWJ/ZWNJ, or any other) into displayed or copied text. Direction is controlled only with markup and CSS (`dir`, `<bdi>`, `unicode-bidi`). Control characters already present in the source are preserved exactly by requirement 1: the companion must not add, remove, move, or duplicate them, and the Section 6.6 test compares output with the source to detect anything added by rendering.
3. Display only information available through documented OpenCode interfaces for the pinned release and actually exposed to the OpenCode user. Experimental endpoints may be consumed only behind the adapter interface and fallback required by Section 3 (rows 12 and 14); they are never the sole source of required data.
4. Do not attempt to extract hidden model chain-of-thought, private provider reasoning, hidden prompts, credentials, or internal data that OpenCode does not expose to the user.
5. Remain strictly read-only, and **enforce it technically** (Section 4.5), not only by convention.
6. Work on Linux and Windows, with clear setup and troubleshooting instructions.
7. Handle Arabic, English, and mixed-direction text, including punctuation, numbers, paths, URLs, Markdown, code, and streaming updates.
8. Do not assume an API, event name, plugin capability, or operating-system behavior without checking it against the exact OpenCode v2 release being targeted. Anything marked *experimental* in OpenCode's documentation is treated as unstable (Section 3).

## 3. Feasibility and API Verification Gate

Before implementation, pin one exact OpenCode v2 release (record the output of `opencode --version`) and verify everything below against that release's documentation, OpenAPI document, and source. The repository's README install instructions reference an `opencode-v2` tap as of 2026-12-08, which supports v2 being the current release; the pin itself must still come from the installed binary and the repository tag.

### 3.1 API compatibility table

Legend: **Verified** = confirmed in the official documentation retrieved on 2026-12-08 (re-verified for rev. 4, rev. 5 and rev. 6; see the verification logs in Appendix C.1, Appendix D.1 and Appendix E.1). **Not supported** = documented as unavailable. **Needs investigation** = not confirmed; do not build on it yet. **Partially verified** = part of the claim is confirmed, the remainder is listed explicitly. The 2026-12-08 local spike on v2.4.3 is recorded in Appendix F; rows that rely on it say so.

Target version: *OpenCode v2.x, exact version to be pinned at the gate.* The v2 documentation pages do not state a single release number, so the pin must come from the installed binary and the repository tag.

| # | Capability | Status | Evidence / notes |
|---|---|---|---|
| 1 | Plugin package layout: one package with optional `server`, `tui`, `gui-experimental`, `rpc` parts; SDK from `@opencode/plugin` | Verified | https://opencode.ai/docs/build/plugins/ — exports `"."` (or `"./server"`), `"./tui"`, `"./gui-experimental"`, `"./rpc"`; import `import { Plugin } from "@opencode/plugin"` |
| 2 | Server plugin entry point: `export default Plugin.define({ id, setup(ctx) { ... return cleanup } })` | Verified | https://opencode.ai/docs/build/plugins/server/ |
| 3 | Plugin config key is **`plugins`** (array) in `opencode.jsonc` (the docs also write `opencode.json(c)` as shorthand for either `opencode.json` or `opencode.jsonc`); local plugins auto-load from `.opencode/plugins/`; global from `~/.config/opencode/plugins/` | Verified | https://opencode.ai/docs/plugins/ (the V1 key was `plugin`; do not use it). The gate must verify which config filenames the pinned release accepts and document both; `opencode.json(c)` is not a literal filename. |
| 4 | Install / list / check / update / remove: `opencode plugin add\|list\|check\|update\|remove`; reload with `opencode service restart` | Verified | https://opencode.ai/docs/plugins/ |
| 5 | Event subscription from a server plugin: `ctx.event.subscribe({ types?, signal? })` returns an `AsyncIterable`; `server.connected` is never delivered to plugins | Verified (verbatim) | https://opencode.ai/docs/build/plugins/server/#events — documented interface: `subscribe<Type extends EventType = EventType>(options?: { types?: Type[]; signal?: AbortSignal }): AsyncIterable<Extract<OpenCodeEvent, { type: Type }>>`; "Plugins run inside the server, so unlike SDK clients they never receive `server.connected`"; schema is `V2EventEncoded`; unknown type names are ignored with a warning |
| 6 | Exact event type names and payload schemas (`V2EventEncoded`) | Verified (names) | The official OpenAPI document enumerates **101 event type values** and the `V2EventEncoded` schema; the full list is copied into Section 3.3. Rev. 2's prose candidates contained wrong event names (see Appendix B.2, item 1); the real names are `session.shell.started`/`session.shell.ended`. Per-event payload field details must still be copied from the pinned release into `docs/compatibility.md` |
| 7 | Ordering / delivery guarantees of the public event stream | Verified (documented) | `GET /api/event` is documented as **volatile by contract**: "a slow consumer overflows and fails the stream, and events during disconnection are missed". The experimental session log (row 12) provides an exclusive aggregate sequence and `follow=true`. Snapshot + durable-log resynchronization (Sections 4.2/4.3) is therefore mandatory, not optional |
| 8 | Session list: `ctx.session.list` and `GET /api/session` (query params: `limit`, `order`, `search`, `parentID`, `archived`, `directory`, `project`, `subpath`, `cursor`) | Verified | OpenAPI document; ordered cursor pagination (`cursor.next`/`cursor.previous`) |
| 9 | Historical messages: `GET /api/session/{sessionID}/message` (query params: `limit`, `order`, `cursor`, `type`; types: `user`, `assistant`, `system`, `synthetic`, `skill`, `shell`, `compaction`, `idle`, `agent-switched`, `model-switched`, `location-switched`); single message: `GET /api/session/{sessionID}/message/{messageID}` | Verified (verbatim) | OpenAPI document: "List a session's messages, optionally filtered by type. Follow cursor.next or cursor.previous with the same type filter. Items still in the inbox aren't included." The 11 type values match the documented enum exactly. **Gate check (v2.4.3, 2026-12-09):** message items use `text` for user messages, a `content` array for assistant messages, and `outcome` for `idle` items. Follow `cursor.next`/`cursor.previous` without `order`: combining a cursor with `order` returns `400 InvalidCursorError` ("Cursor cannot be combined with order"); the cursor already embeds order and direction. |
| 10 | `GET /api/session/{sessionID}/context` returns only messages **after the last compaction** | Verified | OpenAPI document: "Retrieve the active context messages for a session (all messages after the last compaction)." Must not be used as the full transcript. **Gate check (v2.4.3, 2026-12-09):** the response is `{ data }` only; it has no cursor and no pagination parameters (`limit` is ignored), and returns all active-context messages. |
| 11 | Running state: `GET /api/session/active` (sessions missing from the result are idle) | Verified (verbatim) | OpenAPI document: "List the sessions whose agent is running right now in this server process. Sessions missing from the result are idle." |
| 12 | Durable session event log with sequence numbers: `GET /api/experimental/session/{sessionID}/log?after=<seq>&follow=true` | Verified (exists) — **experimental** | OpenAPI document: "Experimental durable session event log. Reads events after an exclusive aggregate sequence and continues with live events when follow=true." The in-description disclaimer "Experimental: may change without compatibility guarantees" appears on 48 experimental endpoints (for example `POST /api/experimental/session/{sessionID}/wait` and `GET .../terminal/read`) but is applied inconsistently and is **not** part of this endpoint's own description; its experimental status follows from the documented `experimental.` route prefix. Candidate for replay and ordering; use behind an adapter with a fallback to the message endpoint |
| 13 | Tool activity visible to the user (tool name, input, output, status, errors) | Verified (schemas) | Assistant message `content` entries include tool entries (the runtime field is `content`, not `parts`; schemas `Session.Message.Assistant.Tool` and `Session.Message.ToolState.{Running,Streaming,Completed,Error}`); live events `session.tool.input.started/delta/ended`, `session.tool.called`, `session.tool.durable`, `session.tool.progress`, `session.tool.success`, `session.tool.failed`. Tool hooks exist (`ctx.tool.hook("execute.before", ...)`) but hooks **modify** live operations (the documented prompt hook rewrites `event.prompt.text`), so they are not used (Section 4.5) |
| 14 | Terminal/PTY output | Verified (routes) | Documented routes. PTY: `GET /api/pty` (list sessions, "including exited sessions retained until removal"), `POST /api/pty` (create), `GET /api/pty/{ptyID}` ("Get one PTY session, including its exit code once exited"), `PUT /api/pty/{ptyID}` ("Update the title or viewport size" — mutating, **not** keystrokes), `DELETE /api/pty/{ptyID}`, `GET /api/pty/{ptyID}/connect` ("Establish a WebSocket connection streaming PTY output and accepting terminal input" — forbidden by name, even though it is a GET), `POST /api/pty/{ptyID}/connect-token`. Persistent PTY: `GET/PUT/DELETE /api/experimental/persistent-pty/{ptyID}` (PUT is documented as "Resize when size is present and rename when title is present" — mutating; `GET`, `DELETE`, `GET .../snapshot`, and `POST .../connect-token` carry **no descriptions** in the OpenAPI document and are not allowlisted until the gate verifies them), `GET .../connect` ("Stream persistent PTY output through the OpenCode server" — its parameters document input support: `input_protocol` "framed input messages", `takeover`, and `role` "controller (the default) or observer", so it is **confirmed input-capable** and forbidden by evidence; `role=observer` is recorded as a gate-evaluable read-only candidate), top-level `POST /api/experimental/persistent-pty/shutdown` and `POST /api/experimental/persistent-pty/handoff` (no `{ptyID}` segment, no description). Session terminal: `GET /api/experimental/session/{sessionID}/terminal/read` — summary "Read the session's most recently controlled terminal"; description "Read the last physical rows without changing selection or taking control ... Returns null when no current terminal exists", carrying its own "Experimental: may change without compatibility guarantees" disclaimer — the **first verified read-only terminal source** (experimental; adapter-isolated; the documented `lines` query only selects how much output is read); `GET/POST /api/experimental/session/{sessionID}/terminal` carry no descriptions and are not allowlisted. Events: `pty.created/updated/exited/deleted`, `persistent-pty.added/removed/updated`. Creation, input, token, shutdown, handoff, resize/rename, and all undocumented routes are **forbidden**; the allowlist is by explicit route name (Section 4.5) |
| 15 | Visible reasoning/status content | Partially verified | Events `session.reasoning.started/delta/ended` and `session.status` are documented event types. Whether the reasoning content is shown to the OpenCode user in its own UI (and is therefore displayable here) is decided at the gate by comparing the pinned release's TUI behavior with the event payloads. Render only what is exposed to the user |
| 16 | Plugin `ctx` includes **mutating** methods (`session.prompt`, `session.command`, `session.compact`, `session.synthetic`, `session.interrupt`, `session.update`, `session.move`, `session.remove`, `session.create`, `session.generate`, `session.switchAgent`, `session.switchModel`, `session.wait`, `permission.assert`, `permission.reply`, `credential.activate`, integration `connect.key/oauth/command`, `experimental.generate.*`, `session.form.reply/cancel`, `session.instructions.entry.put/remove`, domain hooks, and `*.transform` registrations) | Verified | https://opencode.ai/docs/build/plugins/server/ . A plugin is therefore *able* to violate read-only, which is why enforcement is required (the rendered `SessionContext` interface confirms these names). The exact names feed the forbidden list in Section 4.5 |
| 17 | A plugin instance is created **per location** (`ctx.location`), not once per machine | Verified | Several instances (projects/workspaces) may exist at once. A plugin-hosted bridge needs a singleton strategy |
| 18 | Local HTTP/SSE server, port allocation and browser launch on Windows and Linux | Partially verified (Linux plugin host) | The 2026-12-08 spike on v2.4.3 confirmed that the option-B plugin host runs **Bun 1.4.4** (with `process.versions.node` 26.3.0), can import `node:http`, serve HTTP and SSE on loopback, and spawn child processes (`execFileSync`/`spawnSync`). **Not verified:** actual browser launch (headless environment: no `DISPLAY`, no `xdg-open`), Windows behavior, port-allocation conflicts, the plugin host's permissions under the pinned release, and option A's bridge. The plugin's privileged position and crash-isolation cost still favor option A (Section 4.1). |
| 19 | How a separate process discovers a running local OpenCode server (URL, port) and its credentials | Verified (mechanism) | The official JavaScript client documentation documents the mechanism: `import { Service } from "@opencode/client/service"` — `Service.discover()` "returns a healthy registered endpoint without starting a process", `Service.ensure()` "returns a compatible service, starting one when needed", `Service.headers(endpoint)` "creates the authentication headers for a client", with `opencode serve --service` as the standard command (https://opencode.ai/docs/build/client/). Note: this is the **Node** service API ("In a Node application, import the native Promise service API from `@opencode/client/service`"); the companion CLI is Node, so this fits, but it is not part of the browser-compatible entrypoints. Endpoints also verified: `GET /api/info` returns "the server identity, connection URLs, paths, and readiness status"; `POST /api/pair` creates "a short-lived, single-use code for a /auth/connect/:code pairing link"; `GET /auth/connect/{code}` redeems it ("Browsers receive a session cookie and a redirect to the web app; requests that accept JSON receive a session token to use as the password"). **Important: `POST /api/pair` cannot be the first credential** — its OpenAPI entry lists a `401 UnauthorizedError` response, i.e. it requires an already-authenticated caller. The companion uses `Service.discover()` and `Service.headers()` as its default; it must not call `Service.ensure()`/`Service.stop()` in normal operation, because starting or stopping OpenCode is outside the read-only scope and a newly started service has no existing user session to display. The documented `discover()` contract returns one healthy registered endpoint; how multiple registered services are selected is not documented, so the gate must determine it (criterion 4(f)). The gate spike (criterion 4(d)) tests the `Service` API, not pairing, as the bootstrap. **Spike (v2.4.3, 2026-12-08):** `Service.discover()` returned the running service with Basic auth; `Service.headers()` produced working headers (`GET /api/info` 200); a missing registration file and a wrong version predicate both returned `undefined`; no process was started or stopped. Discovery is **state-directory dependent**: it reads the XDG state registration file (on this Linux host `~/.local/state/opencode/service.json`); with an isolated `XDG_STATE_HOME` it returned `undefined`. The harness must use the real state path or pass `{ file }`. Multiple-service selection remains open. |
| 20 | Official JS client and OpenAPI document (`https://opencode.ai/docs/openapi.json`) usable for generated types | Verified (linked from docs) | https://opencode.ai/docs/build/client/ , https://opencode.ai/docs/build/api — the document was retrieved on 2026-12-08 (OpenAPI 3.1.0; 205 operations and 579 schemas as reported by the API reference page) |
| 21 | TUI plugin part (`./tui`) with Markdown renderers | Verified (exists) | https://opencode.ai/docs/build/plugins/cli/ — exports `"./tui"`; `context.markdown.registerCodeBlockRenderer(...)` and `registerInlineMathRenderer(...)`. Not a fix for terminal bidi by itself; evaluate only as an extra |
| 22 | macOS compatibility | Needs investigation | Evaluate after Linux and Windows |
| 23 | V1 compatibility | Not supported | Target is v2 only. V1 plugins use a different API: an exported `server()` function returning hooks, the `plugin` config key, and the `@opencode-ai/plugin` scope; V1 implementations do not run in V2 (paraphrase of the docs: "V2 reads the default export's `id` and `setup()` (or `effect()` for Effect plugins), ignoring `server()`.") |

### 3.2 Gate exit criteria

The gate is closed only when:

1. Every row above is either Verified or explicitly accepted as out of scope.
2. The event type names, payload schemas and message-part schemas needed for the Event Model (Section 5) are copied from the pinned release and stored in `docs/compatibility.md` with links. The event-type vocabulary in Section 3.3 was retrieved on 2026-12-08 and must be re-copied from the pinned release.
3. The architecture decision in Section 4.1 is recorded, based on rows 18 and 19 and criterion 4(f).
4. A throwaway spike confirms, on both Linux and Windows, that the chosen design can:
   - (a) read a session snapshot;
   - (b) receive live events;
   - (c) serve a page on loopback;
   - (d) discover and authenticate to the running OpenCode server from a separate process using the documented `@opencode/client/service` `Service.discover()`/`headers()` API (row 19), without starting or stopping OpenCode, including the registration-file location and the XDG-state dependency;
   - (e) read the session terminal through the documented read-only experimental endpoint `GET /api/experimental/session/{sessionID}/terminal/read` (row 14);
   - (f) select the intended endpoint when more than one OpenCode service is registered, or document a single-endpoint limitation and provide an explicit `--endpoint` override;
   - (g) launch the printed URL in a browser on both OSes, or fall back to printing the manual URL, and locate the per-OS config/plugin paths. The manual URL must always be printed. The 2026-12-09 Linux headless check verified the fallback: `opencode pair` printed the link and exited 0, and `POST /api/pair` returned `expires_in: 300` with auth (401 without auth). Actual browser launch, Windows, and per-OS config/plugin paths remain required.

   `POST /api/pair` is **not** the bootstrap, because it requires an existing credential (401).

   **Spike harness caution (2026-12-08):** some `opencode` CLI commands (for example `opencode plugin list`) try to ensure a managed service on the default port. Under an isolated `XDG_*` environment this can collide with an already-running service and fail. The gate harness must avoid such commands or use a separate service/port registration; it must not stop or reconfigure the user's running service.

Treat names or endpoints found in examples, blog posts, or V1 documentation as unverified. Note that `https://opencode.ai/docs/server/` now redirects to the V2 API reference at `https://opencode.ai/docs/build/api`.

### 3.3 Verified event-type vocabulary (retrieved 2026-12-08)

The official OpenAPI document (`https://opencode.ai/docs/openapi.json`) defines the `types` filter of `GET /api/event` as an enum of **101** event type values, listed below. **Scope note (rev. 4):** this is the *filter* enum, not the full set of types that can be delivered. The `V2Event` union has **106** members: the 101 filterable types, plus `server.connected` (SDK-client-only; never delivered to plugins, row 5), plus the `rpc.*` pattern (`V2Event.rpc`), plus three `experimental.space.*` types (`experimental.space.deleted`, `experimental.space.resync`, `experimental.space.updated`) that are deliverable over `/api/event` when `types` is omitted ("When omitted, all events are sent") but cannot be selected via the `types` filter. The 101 filterable types include `session.status`, whose union variant is the `SessionStatusUpdated` schema; it does not add a 102nd type value. The three space types are listed separately below the enum. This list must be re-copied from the pinned release at the gate.

```text
location.shutdown, models-dev.refreshed, credential.updated, credential.switched,
integration.updated, provider.updated, model.updated, agent.updated,
session.created, session.agent.selected, session.model.selected, session.moved,
session.renamed, session.metadata.updated, session.permissions, session.viewed,
session.archived, session.unarchived, session.usage.updated, session.deleted,
session.forked, session.inbox.delivered, session.inbox.enqueued,
session.inbox.cancelled, session.inbox.delivery.changed, session.execution.started,
session.execution.succeeded, session.execution.failed, session.execution.interrupted,
session.instructions.updated, session.synthetic, session.skill.activated,
session.shell.started, session.shell.ended, session.step.started,
session.step.first-token, session.step.streamed, session.step.ended,
session.step.failed, session.text.started, session.text.delta, session.text.ended,
session.reasoning.started, session.reasoning.delta, session.reasoning.ended,
session.tool.input.started, session.tool.input.delta, session.tool.input.ended,
session.tool.called, session.tool.durable, session.tool.progress, session.tool.success,
session.tool.failed, session.retry.scheduled, session.compaction.started,
session.compaction.delta, session.compaction.ended, session.compaction.failed,
session.revert.staged, session.revert.cleared, session.revert.committed,
filesystem.changed, reference.updated, permission.asked, permission.replied,
plugin.updated, project.updated, worktree.updated, worktree.resolved,
command.updated, config.updated, skill.updated, pty.created, pty.updated,
pty.exited, pty.deleted, persistent-pty.added, persistent-pty.removed,
persistent-pty.updated, shell.created, shell.exited, shell.deleted,
experimental.job.updated, form.created, form.replied, form.cancelled,
websearch.updated, experimental.push.updated, artifact.updated, session.status,
session.idle, tui.prompt.append, tui.command.execute, tui.toast.show,
tui.session.select, installation.updated, installation.update-available,
vcs.branch.updated, mcp.status.changed, mcp.resources.changed, experimental.mcp.event
```

**Deliverable but not filterable (not in the 101-value `types` enum):** `experimental.space.deleted`, `experimental.space.resync`, `experimental.space.updated` — members of the `V2Event` union; the API reference describes following a space by opening `/api/event`, reading the stream ID from `server.connected`, syncing, and subscribing, and notes "On `experimental.space.resync` it syncs and subscribes that space again". Treat them as `unknown` events unless the gate maps them (they carry space/sync data, not session content). `server.connected` (the initial marker on every `/api/event` stream) and `rpc.*` framework events are likewise outside the filter enum. **Runtime note (2026-12-09):** `session.idle` is in the documented filter enum but did not arrive on `/api/event` in three isolated Linux runs (12–50 s after `session.execution.succeeded`), while the snapshot contained an `idle` message with `outcome: "succeeded"`. Do not use `session.idle` as the sole completion signal; confirm it against the pinned release.

## 4. Architecture

OpenCode data source → Adapter (normalize) → Local read-only bridge → Browser viewer

### 4.1 Decision: standalone companion CLI vs. plugin-hosted bridge

| Criterion | A. Standalone CLI using the documented HTTP API | B. Bridge hosted inside a server plugin |
|---|---|---|
| Crash isolation from OpenCode | Strong (separate process) | Weak (runs inside the OpenCode server process) |
| Several projects/locations | One process, selects sessions | One plugin instance per location: needs a singleton lock |
| Remote or VM setups | Works against any reachable server | Runs where the server runs |
| Read-only enforcement | Easy: allowlisted `GET` requests plus an isolated discovery/auth module | Hard: the plugin `ctx` exposes mutating methods (row 16) |
| Privilege | Only what the API credentials grant | Full plugin privileges inside the server |
| Install friction | `npx`/global CLI | `opencode plugin add` |
| Unknowns | Browser launch and port behavior (row 18); multiple-service selection (row 19); discovery/auth otherwise verified via the `Service` API | Plugin permissions and browser launch, plus Windows behavior (row 18); multiple-service selection (row 19); runtime and HTTP/SSE are verified on Linux |

**Recommendation (to be confirmed at the gate): build A as the default.** The 2026-12-08 verification strengthens this: the documented `@opencode/client/service` `Service.discover()`/`Service.headers()` API gives a documented path for discovery and credentials for a separate Node process, while option B now has a verified Linux runtime, HTTP/SSE and child-process capability but still lacks a verified browser launch, Windows behavior, and a solution to the crash-isolation and privilege objections in the table. The companion must not call `Service.ensure()` to start OpenCode; it attaches to a service that is already running. Add B only as an optional thin plugin whose sole job is to print or open the viewer URL and to hand the server address to the CLI, using no mutating `ctx` methods. If discovery fails at the gate, the fallback is the manual pairing flow: the user runs `opencode pair` in a terminal (verified on v2.4.3; a web-UI creation screen was not verified) and pastes the resulting single-use, 5-minute link or code into the CLI, which redeems it through `GET /auth/connect/{code}` inside the isolated auth module. `POST /api/pair` cannot bootstrap the first credential on its own, because it requires an existing credential. The gate must verify the code-creation flow on each pinned OS release; if it is unavailable, a discovery failure is fatal and the CLI must say so instead of offering a non-working fallback.

### 4.2 Adapter

- Consume only documented, user-visible events and read-only endpoints.
- **The live HTTP event stream is volatile by contract (row 7):** a slow consumer overflows and fails the stream, and events during disconnection are missed. Treat `GET /api/event` as best-effort delivery and prefer the durable experimental session log (row 12) for ordering, replay, and resynchronization.
- **`GET /api/event` always opens with `server.connected`**, even when `types` is specified ("Only send events of these types, plus the initial server.connected event. When omitted, all events are sent."). The adapter uses it as the stream identity marker: a new `server.connected` means a new stream and triggers gap detection and resynchronization.
- **Discovery and credentials are ephemeral:** on upstream disconnect, process exit, or a changed endpoint after restart, re-run `Service.discover()` and `Service.headers()` and resynchronize from a fresh snapshot. Never cache a port or token across OpenCode restarts.
- **Discovery is state-directory dependent:** `Service.discover()` reads the XDG state registration file. Use the real state path (or pass an explicit `{ file }`); an isolated `XDG_STATE_HOME` returns `undefined`, not a service.
- Normalize into the internal event format (Section 5). Preserve the original text and metadata untouched.
- Keep source event type, source sequence number (if present) and timestamps.
- **Durability is per event:** in the 2026-12-09 Linux check, `session.text.delta` and `session.usage.updated` carried no `durable` object, while `session.text.started`/`ended` and execution events did. Do not assume `durable.seq` exists on every live event; take final text from `session.text.ended` or the snapshot, and fall back to message/ordinal IDs plus timestamps for ordering.
- Unknown event types are kept as `unknown` events and never crash the adapter.
- Isolate every experimental endpoint behind an interface with a documented fallback.

### 4.3 Local bridge

- Bind to **`127.0.0.1` only** by default (a single listener). Do not bind `0.0.0.0` or `::`. Print the literal `127.0.0.1` URL (not `localhost`, which may resolve to `::1`). IPv6 loopback is optional and off by default.
- Use **Server-Sent Events (SSE)** for streaming. The viewer is one-way by design; a WebSocket would add a bidirectional transport the bridge does not need and widen the attack surface. Assign a monotonically increasing bridge event ID to every message and support `Last-Event-ID` for resume.
- Keep a bounded replay buffer. If a client's `Last-Event-ID` is older than the buffer or unknown, require a fresh snapshot instead of silently skipping events; if the browser is too slow, disconnect it and let it resynchronize, rather than dropping events.
- Provide a snapshot endpoint so a browser opened mid-session can catch up, then continue from the last sequence number.
- Detect gaps (missing sequence, reconnect after a drop) and resynchronize from a fresh snapshot. Send periodic SSE comment heartbeats so dead connections are noticed.
- Stream one active session per viewer connection. Switching sessions closes the old stream, clears the previous session's window, takes a new snapshot, and starts a new bridge sequence; multiple browser tabs stay independent.
- Authentication, Host and Origin validation, and headers: see Section 8.
- Port allocation: default to an ephemeral free port; allow `--port`; report conflicts clearly.

### 4.4 Browser viewer

- Show the selected session and all available user-visible activity.
- Clearly distinguish user messages, assistant messages, tool calls, tool results, status, errors, and terminal output when available.
- Show an explicit "not available from OpenCode" state instead of inventing data.
- No controls that send anything back to OpenCode.

### 4.5 Read-only enforcement (technical, not just a promise)

1. **Allowlist client.** All OpenCode **data-plane** access goes through one `ReadOnlyClient` that exposes only explicitly listed read operations. Data-plane requests are `GET` requests to an allowlist of **explicitly named paths** and query parameters — method alone is not the test (row 14: `GET /api/pty/{ptyID}/connect` accepts terminal input and is excluded by name). The only exceptions are **authentication bootstrap** and **service discovery**, isolated in `src/opencode/auth.ts`: the CLI calls `Service.discover()` and `Service.headers(endpoint)` from `@opencode/client/service` to obtain an already-running endpoint and its credentials. It must **not** call `Service.ensure()`/`Service.stop()` in normal operation: starting or stopping OpenCode is outside the read-only scope, and a newly started service has no existing session to display. `POST /api/pair` is not used as a bootstrap because it requires an existing credential; the manual fallback redeems a code created by `opencode pair` (a single-use, 5-minute link) through `GET /auth/connect/{code}` in the same auth module. The auth module contains no read or data operations, and every request it makes is on the recorded-request allowlist. If `Service.discover()` finds no healthy endpoint, the CLI prints instructions and exits; it never starts a service.
2. **Never use** these verified mutating capabilities on any code path: `session.prompt`, `session.command`, `session.synthetic`, `session.compact`, `session.interrupt`, `session.update`, `session.remove`, `session.move`, `session.create`, `session.generate`, `session.switchAgent`, `session.switchModel`, `session.wait`, `permission.reply`, `permission.assert`, `credential.activate`, integration `connect.key`/`oauth`/`command`, `experimental.generate.*`, inbox update/cancel, PTY input/connect/mutating routes (`GET /api/pty/{ptyID}/connect`, `GET /api/experimental/persistent-pty/{ptyID}/connect`, `POST /api/pty/{ptyID}/connect-token`, `POST /api/experimental/persistent-pty/{ptyID}/connect-token`, `PUT /api/pty/{ptyID}`, `DELETE /api/pty/{ptyID}`, `PUT /api/experimental/persistent-pty/{ptyID}`, `DELETE /api/experimental/persistent-pty/{ptyID}`, `POST /api/pty`, `POST /api/experimental/persistent-pty/shutdown`, `POST /api/experimental/persistent-pty/handoff`, and the undocumented `GET/POST /api/experimental/session/{sessionID}/terminal`), `session.form.reply/cancel`, `session.instructions.entry.put/remove`, `shell.hook`, `session.hook`, `tool.hook`, and every `*.transform` registration (names re-verified on 2026-12-08; re-check against the pinned release at the gate). (`session.fork` is **not** a `ctx` method — it exists only as the hook name `session.hook("fork", …)` and as HTTP `POST /api/session/{sessionID}/fork`; both are forbidden here, but do not cite it as a verified `ctx` method.) **The allowlist is positive:** if a method or route is not explicitly allowlisted, it is not called — this covers names the list does not mention.
3. **Static check in CI:** a lint rule (restricted properties/imports) built from the verified list above that fails the build if a forbidden method name or a non-allowlisted HTTP method is used outside the auth module and test code.
4. **Runtime test:** run the bridge against a recording mock server and assert that every request received is on the allowlist (including the auth-bootstrap calls, if any).
5. **Viewer side:** the bridge exposes `GET` routes plus exactly one `POST` route (the one-time code exchange, Section 8). Every other method returns `405`.
6. If option B is used, register no hooks and no transforms; use only `ctx.event.subscribe` and read methods.

### 4.6 Remote and VM setups

If OpenCode runs inside a Linux VM, WSL2, or a remote host while the browser is on another machine (for example, VS Code Remote-SSH or WSL from Windows), a loopback-only bridge is not reachable from the browser's machine. Supported solution: keep the bridge on loopback and forward the port (VS Code's automatic port forwarding, `ssh -L`, or the WSL port-forwarding equivalent). Do not "fix" this by binding to all interfaces. In headless sessions (no display, `SSH_CONNECTION` set), do not try to launch a browser; print the URL. The 2026-12-08 spike environment was headless (`DISPLAY` unset, `xdg-open` absent, no Chrome/Firefox), so actual launch remains unverified; always print the manual URL and require a desktop Linux/Windows launch test before claiming support.

## 5. Event and Data Model

The categories below are **proposals** that must be mapped to the verified event names and message types (Section 3, rows 6, 9, 13–15; the verified vocabulary is in Section 3.3).

- `session`: created, selected, updated, idle.
- `message`: user, assistant, system, synthetic, skill, shell, compaction, partial update, completed (source types: the verified 11-value enum of row 9).
- `reasoning_visible`: only if OpenCode exposes it to its user (row 15).
- `tool`: started, progress, completed, failed; tool name and visible input/output (row 13).
- `terminal`: output chunks from the documented read-only experimental endpoint `GET /api/experimental/session/{sessionID}/terminal/read` ("without changing selection or taking control", row 14), behind the adapter interface with a documented fallback; the PTY `connect` routes are excluded by name even though they are GETs.
- `status`: running, waiting, idle, retrying (only verified states; e.g. `session.status`, `session.execution.succeeded`, `session.retry.scheduled`). Idle must be derived from the snapshot `idle` message (`outcome`) or `session.execution.succeeded`; `session.idle` is documented but was not observed in the 2026-12-09 Linux check, so it must not be the sole completion signal.
- `error`: visible error details.
- `snapshot`: initial or resynchronized state.
- `unknown`: any unrecognized source event, kept without interpretation.

Each event carries: a stable ID derived from source identifiers that do not change across partial updates (session ID plus message ID and, for text, the content ordinal; a tool/part ID where present; or the durable-log sequence when present). Live text events use `assistantMessageID` + `ordinal`, not a separate part ID. A content hash is used only for events that have no source identifier and are known to be immutable, never for streaming deltas. Also: session ID, timestamp, category, payload, `rawSourceType`, and the raw source text next to normalized display metadata. Deduplication uses the stable ID; a partial update with the same ID replaces the existing item rather than creating a new one.

Handle: duplicates (dedupe by stable ID), out-of-order events (order by source sequence, else by timestamp plus arrival index), partial/streaming messages (update the same node), reconnect and replay, unknown future types, large tool outputs and long transcripts. Because the live stream is volatile (row 7), every reconnect must resynchronize through the snapshot or the durable log, never by assuming the stream was gapless.

Only one session is active in the viewer at a time. Switching sessions closes the current stream, clears the session window, takes a fresh snapshot, and starts a new bridge sequence; events from the previous session are never merged into the new one. Multiple browser tabs maintain independent cursors.

**Bounded memory (defaults, configurable):** keep a bounded in-memory window per session (for example 2,000 timeline items), truncate display of any single tool output above a limit (for example 256 KB) with a "load full output" action that re-reads the single message on demand via the verified endpoint `GET /api/session/{sessionID}/message/{messageID}` (row 9), and never keep older items that can be re-fetched by pagination. Also cap each upstream response and each rendered item (for example 1 MB per message part), detect non-UTF-8 or binary payloads, and do not render binary data: show a placeholder and keep the raw bytes out of the DOM.

Do not persist transcripts by default. If persistence is added later, it must be opt-in, documented, and easy to clear.

## 6. Arabic and Bidirectional Text Rendering

This is a core requirement. The plan below uses the browser's native Unicode Bidirectional Algorithm (UAX #9) and never touches the text.

### 6.1 General rules

- Keep the original text unchanged (see Non-Negotiables 1 and 2).
- Use native bidi layout. For natural-language blocks, compute the direction from the first strong character (Section 6.2) and set an explicit `dir="rtl"` or `dir="ltr"` once it is known; use `dir="auto"` only as the pre-first-strong-character fallback, because a `dir="auto"` element's direction can change as text streams and cannot be locked. Use explicit `dir` when the content type is known.
- Isolate embedded opposite-direction fragments with `<bdi>` (or `unicode-bidi: isolate` on an inline element). Do not use `unicode-bidi: bidi-override`.
- Use CSS logical properties (`margin-inline-start`, `padding-inline-end`, `text-align: start`, `inset-inline-*`).
- Do not make the entire application RTL. Chrome/navigation follows the UI language. Message bodies choose direction per block. Code panels stay LTR; terminal/tool-output panels keep source order in an LTR block but use the per-line `unicode-bidi: plaintext` mode from Section 6.3 so Arabic lines read naturally.
- Set `lang="ar"` on Arabic blocks (font selection, line breaking) and `lang="en"` on English blocks when the language is known; do not guess from a few characters.

### 6.2 Direction selection (concrete algorithm)

- **Block-level direction** = direction of the **first strong character** in the block (UAX #9 rules P2/P3), skipping leading whitespace, digits, punctuation, Markdown markers and isolated fragments. Implement by computing that character per block and setting an explicit `dir`; use `dir="auto"` only as the initial fallback before the first strong character arrives. Unit tests compare the implementation with an independent reference implementation of "first strong character".
- **Markdown is rendered per block** (paragraph, heading, each list item, each table cell, block quote) and each block gets its own computed direction and explicit `dir`; `dir="auto"` is only the pre-first-strong-character fallback. A message that mixes Arabic paragraphs and English paragraphs therefore lays out correctly paragraph by paragraph.
- **Locking:** `dir="auto"` alone is not lockable; once the first strong character is known, set the explicit `dir` attribute (or an equivalent computed direction) and never let later streamed text change it.
- **Streaming:** update the same DOM node. Until the first strong character arrives, keep the block's provisional direction equal to the previous block's direction (or the UI default). Once a strong character has appeared, **lock** the block direction for the rest of the stream so it cannot flip. Add a test that streams a message one character at a time and records every direction change (expected: at most one, and none after lock).
- **Lists and tables:** the marker/bullet side and column order follow the block direction (logical properties), not a global setting.

### 6.3 Content-specific behavior

- Arabic prose: RTL, natural wrapping, correct punctuation placement.
- English prose: LTR.
- Mixed Arabic/English: direction-aware block plus isolated inline fragments.
- Numbers, dates, currency, phone-like strings: keep original characters and order; keep both Western (0–9) and Arabic-Indic (٠–٩) digits exactly as given; test their visual placement in context.
- URLs, email addresses, file paths, command lines, code, stack traces: `dir="ltr"`, isolated, selectable, with `overflow-wrap: anywhere` for long tokens.
- Markdown: render safely; code fences and inline code are LTR.
- **Code blocks and tool/terminal output:** the block is LTR, but Arabic text inside tool output or logs must still read correctly. Offer a per-line `unicode-bidi: plaintext` mode for non-code output, and keep strict LTR for source code. Arabic comments or strings inside code must not break the code's own order.
- **ANSI and control sequences in terminal/tool output:** terminal output may contain ANSI escape sequences (colors, cursor movement) and other control bytes. Render it through an ANSI-aware renderer that emits only safe styled text; never inject raw escape sequences into DOM text or HTML. Unknown or unsafe sequences are shown as a visible escaped placeholder (for example `␛[31m`) or omitted with an indicator, never executed. The explicit Copy action returns the raw source including those sequences; selection copy returns the visible characters.
- **Copy (two distinct guarantees):**
  1. The explicit **Copy action** always copies the exact underlying source string, kept as data and never rebuilt from the DOM.
  2. **Selection and Ctrl+C** must produce exactly the rendered characters: rendering must not add, remove, reorder, or substitute characters inside message text, and must not insert invisible characters or generated glyphs (`::before`/`::after` content, decorative separators) into text nodes. For preformatted content without escape sequences (code), selection must reproduce the source exactly. For terminal/tool output, selection yields the visible characters after ANSI parsing, while the Copy action returns the raw source including escape sequences. For rendered Markdown prose, selection naturally yields the rendered characters (for example without the `**` markers); the exact source text remains available through the Copy action. Both guarantees are tested in Section 6.6.

### 6.4 Arabic typography

- Never apply `letter-spacing` (or `text-justify: inter-character`) to Arabic text; it breaks letter joining.
- Do not disable ligatures or contextual shaping (`font-variant-ligatures` stays default; avoid `font-feature-settings` overrides for Arabic).
- **Bundle the fonts.** Remote fonts are forbidden, so ship at least one self-hosted Arabic-capable font (for example a Noto Arabic family under the SIL Open Font License) plus a fallback stack, and record the licenses in `NOTICE`. Playwright tests must use the bundled fonts so screenshots are deterministic across machines.
- Keep diacritics (tashkeel) and tatweel exactly as given.
- Use a font stack where the code font is monospace Latin and Arabic falls back to the Arabic font; test the alignment of Arabic inside monospace panels.

### 6.5 Search

In-page search must be **Arabic-aware without changing displayed text**: compare using a folded copy (case folding for Latin; for Arabic optionally ignore tashkeel and tatweel and unify alef/yeh/teh-marbuta variants, toggleable), then highlight on the original text using a mechanism that does not split text nodes or re-shape letters. Prefer the CSS Custom Highlight API (`::highlight`) or an overlay; do not wrap matches in `<mark>` elements inside Arabic words. Highlighting must not insert text or split shaped letters.

### 6.6 Test corpus

Use real representative strings and assert the copy guarantees defined in Section 6.3. Required cases (examples are test inputs, not translations):

| Case | Example input |
|---|---|
| Arabic-only paragraph | `افتح الملف ثم شغّل البرنامج وانتظر النتيجة.` |
| English-only paragraph | `Open the file, then run the program.` |
| Arabic then English / English then Arabic | `شغّل الأمر opencode --version` / `Run this: شغّل الأمر الآن` |
| Mixed punctuation, brackets, quotes, colons | `النتيجة: "تم" (Done), ثم [التالي].` |
| Latin product names inside Arabic | `استخدم VS Code مع OpenCode على Ubuntu.` |
| Numbers, dates, currency | `السعر 1,250.50 جنيه (EGP) بتاريخ 2026-12-07 وأرقام ٢٠٢٦` |
| URL and email inside Arabic | `زور https://opencode.ai/docs أو راسل test@example.com اليوم.` |
| Windows and Linux paths inside Arabic | `الملف في C:\Users\Test\app.py وأيضًا /home/test/app.py` |
| Markdown: lists, headings, tables, inline code, fences | Arabic list items, a table with Arabic headers, a fenced `bash` block |
| Tool names and JSON-like payloads | `{"tool":"read","path":"/home/test/ملف.txt"}` |
| ANSI/control bytes in terminal output | `\x1b[31mخطأ\x1b[0m` plus a cursor-movement sequence; assert safe rendering and exact raw Copy |
| Source bidi/format control characters | Text containing existing RLO/PDF, ZWJ/ZWNJ and LRM; assert preserved byte-for-byte in Copy and not duplicated |
| Long message and streaming partial | 20 KB mixed text streamed character by character |
| Copy fidelity | For every case: the Copy action returns the exact source code points; selection copy returns the rendered characters with no added, removed, reordered, or invisible characters; code blocks match the source exactly; for terminal/tool output the Copy action returns the raw source including escape sequences, while selection returns the visible characters after ANSI parsing |
| Control-character guard | Assert no U+200E/200F/061C/202A–202E/2066–2069, U+200C or U+200D were added to the DOM text or the clipboard; controls present in the source must remain identical. |

## 7. User Interface

Provide a clean, responsive browser interface with:

- Session selector or list (the session list API is verified).
- Main chronological timeline.
- Distinct treatments for user and assistant messages.
- Expandable tool cards showing only visible, available input/output.
- Separate terminal/output presentation when supported.
- Status and error indicators.
- Search within the loaded transcript (Section 6.5).
- Copy action for messages and outputs (exact source text).
- An optional "show invisible characters" toggle that reveals bidi/format control code points without modifying the text; default off.
- A permanent, clear "read-only companion" indicator.
- Empty, loading, disconnected, reconnecting, and unsupported-feature states.

### Accessibility

- Keyboard navigation, visible focus indicators, semantic headings and landmarks.
- Sufficient contrast (WCAG 2.2 AA), screen-reader labels, reduced-motion support.
- Set `lang` and `dir` on message content so screen readers pick the right voice and reading order. Test with at least one screen reader on Windows and one on Linux if practical.

### Performance

- Stream incremental updates; do not re-render the whole transcript per token.
- Virtualize long timelines. Make sure virtualization keeps per-block `dir` stable when blocks are recycled.
- Bound memory (Section 5).

## 8. Security and Privacy

Threat-model the bridge and the viewer (write `docs/security.md` before coding the bridge). Minimum safeguards:

**Network and authentication**

- Loopback binding only (`127.0.0.1`).
- **Launch flow without secrets reaching the server or application logs:** the CLI prints/opens `http://127.0.0.1:<port>/#<one-time-code>`. The code is in the URL **fragment**, which browsers do not send in HTTP requests; the CLI must not write the URL to any log file (printing it to the terminal is the intended delivery channel, and shell scrollback is outside the application's control). The page script exchanges the code with a `POST` for an `HttpOnly; SameSite=Strict; Path=/` session cookie, then removes the fragment with `history.replaceState`. The code is single-use and expires quickly. Browsers may keep the fragment in local history until the page replaces it; this residual window is mitigated because the exchange happens immediately on load, the code is single-use, and it expires quickly.
- Modern browsers treat `http://127.0.0.1` as a trustworthy origin: set `Secure` on the cookie when the tested browser accepts it on loopback and fall back to a cookie without `Secure` if a tested browser rejects it; record the per-browser behavior in `docs/security.md`.
- Per-run random secrets generated with a cryptographically secure generator (at least 128 bits). Rotate on restart.
- **Host header allowlist** (exactly `127.0.0.1:<port>`; add `[::1]:<port>` only if IPv6 loopback is explicitly enabled): reject everything else. The printed URL is `http://127.0.0.1:<port>/`, so normal requests carry `Host: 127.0.0.1:<port>`; there is no DNS/Happy Eyeballs path for a literal IPv4 address. Do not allow `localhost` unless the bridge also implements a canonical redirect to `127.0.0.1` and the cookie is set on that canonical origin, because cookies are host-scoped and a `localhost` page would not receive the `127.0.0.1` cookie. Rejecting unknown Host values is what stops DNS rebinding; Origin checks alone are not enough because same-origin `GET` requests do not carry `Origin`.
- **Origin validation** on every request that carries `Origin`, and on the SSE connection; the only accepted origin is `http://127.0.0.1:<port>`. Reject mismatches and reject a missing `Origin` where the request type is expected to carry one.
- No permissive CORS (no `Access-Control-Allow-Origin: *`; ideally no CORS headers at all).
- Only `GET` (plus the single `POST` for the code exchange) is accepted; everything else is `405`.
- Never forward the OpenCode server's own credentials to the browser. The bridge holds them in memory only; never write them to disk, logs, crash reports or URLs. Do not forward upstream error bodies, headers or stack traces to the browser; return a generic error code and keep details in redacted local logs.

**Response headers**

- `Content-Security-Policy: default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'`
- The CSP above forbids inline scripts and inline styles. The viewer must ship external scripts and stylesheets and use classes rather than `style=` attributes; if an inline style is unavoidable, use a per-response nonce or hash. Do not relax the policy to `'unsafe-inline'`.
- `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `Cross-Origin-Resource-Policy: same-origin`, `Cross-Origin-Opener-Policy: same-origin`, `Cache-Control: no-store` for API responses.

**Content handling**

- Escape all untrusted text. Use a safe Markdown renderer with raw HTML **disabled**; if HTML is ever enabled, sanitize it with a maintained sanitizer. Do not execute code or HTML contained in tool output.
- Do not load remote scripts, fonts, images or analytics. Links in content open with `rel="noopener noreferrer"`; do not auto-fetch URLs found in content.
- Restrict Markdown link schemes to `http:`, `https:` and `mailto:`. Reject `javascript:`, `data:`, `file:` and other schemes. Blocked images render as a placeholder, not a network request.
- Treat content as untrusted even though it is local: runtime-validate upstream JSON at the adapter boundary and fail closed to an `unknown` item rather than rendering unchecked data.
- Content may contain existing bidi/format controls; the viewer preserves them (requirement 1) and never adds them. The optional "show invisible characters" toggle (Section 7) is the only display aid; it must not change Copy output.
- Enforce a small request-body limit on the code-exchange `POST` (for example 4 KB) and timeouts on upstream requests; reject oversized or slow requests.

**Logging, redaction, privacy**

- Do not log prompts, transcripts, secrets, or tokens. Logs contain event counts, error codes, and timings only.
- Tool inputs and outputs may contain secrets (for example a read `.env` file). Provide an **optional, clearly labeled "redacted view"** that masks common credential patterns; the default view shows the exact source text because it never leaves the machine, and Copy always offers the exact original. Redaction never silently modifies the displayed source text.
- Keep all traffic local. Do not provide an option to send data to a remote service; remote/VM access is port forwarding of the loopback listener (Section 4.6), not a network binding. Document the data flow and privacy implications.

**Supply chain**

- Pin exact dependency versions and commit the lockfile; no install/postinstall scripts in the package; run `npm audit` and license checks in CI; publish with provenance where available.

The viewer must never be reachable from the public internet or the local network by default.

## 9. Technology Choices

Choose tools only after the Feasibility Gate. Candidate stack:

- TypeScript for shared types and bridge logic.
- **Types and validation from OpenCode itself:** use the official client/SDK types and the OpenAPI document of the pinned release (Section 3, row 20 — confirmed present on 2026-12-08: OpenAPI 3.1.0, 205 operations, 579 schemas) instead of hand-writing schemas. Generate types from the pinned OpenAPI document as a build step, commit the result, and fail CI if it differs from the pinned document. Official TypeScript types are compile-time only: add a small runtime validator (for example Zod or TypeBox) at the adapter boundary for the upstream fields the viewer uses, and fail closed to an `unknown` item on a mismatch. Use the validator for the bridge's own SSE messages too. The official docs use the Effect ecosystem, but the companion does not need Effect.
- `@opencode/plugin` only if option B is built.
- `@opencode/client` (and its Node service API `@opencode/client/service`: `Service.discover()`/`Service.headers()`) for discovery and authentication of the CLI against an already-running OpenCode server (row 19). `Service.ensure()`/`Service.stop()` are not used in normal operation.
- A lightweight UI framework (React is acceptable) with Vite; a virtual list library for long timelines.
- SSE for streaming (no WebSocket dependency).
- A Markdown renderer with HTML disabled (for example `markdown-it` with `html: false`), plus a sanitizer only if HTML is ever enabled.
- Vitest for unit tests; Playwright for browser and RTL visual tests.
- Bundled, OFL-licensed Arabic font files.
- Node.js: pin a specific LTS major at the gate and record it in the lockfile and CI (do not rely on the floating phrase "current LTS"). Confirm the plugin host runtime at the gate if option B is built.
- Supported browser baseline for the first release: the latest two stable versions of Chrome/Edge and Firefox on Linux and Windows. Safari/macOS is evaluated only when macOS support is evaluated (Section 10). Record the exact baseline in `docs/compatibility.md` and test it.

Pin versions and explain why each dependency is needed. Keep the footprint small.

## 10. Cross-Platform Requirements

Test and document on:

- Linux: supported distribution(s) (for example Ubuntu LTS), installation, startup, browser launch, shutdown.
- Windows: supported version(s) (for example Windows 11), installation, startup, browser launch, shutdown.
- macOS: evaluate and document.
- WSL2: treat it as a remote/VM setup when OpenCode runs in WSL and the browser runs on Windows; document port forwarding (Section 4.6).

Account for: path separators; process spawning differences (use `child_process` with argument arrays, never shell-concatenated strings); browser discovery and launch (use a maintained cross-platform opener such as the `open` package, with the manual-URL fallback always printed); port allocation and conflicts; firewall prompts (loopback usually does not prompt; document it); shell and environment differences (PowerShell, cmd, bash); Unicode filenames and paths; Windows line endings; headless and SSH/VM sessions (Section 4.6). **Config and plugin directory locations differ per OS** (for example `~/.config/opencode` is not the standard Windows configuration location): verify the actual local and global plugin/config paths on each supported OS at the gate before documenting them.

Do not hard-code a shell command that works on one OS only.

## 11. Testing Strategy

### Unit tests

Event normalization; runtime schema validation and fail-closed handling; stable-ID derivation and deduplication; duplicate and out-of-order handling; unknown event types; reconnect and snapshot/gap logic; session switching; direction selection and the streaming lock; exact text preservation (code points); preservation of source bidi controls; safe rendering and escaping; ANSI parsing; Arabic-aware search folding; allowlist client; Host/Origin/token checks; one-time code exchange; output/response size caps.

### Integration tests

- Connect to a real supported OpenCode v2 release (the pinned version): receive a snapshot, then new message and tool events.
- Recover after browser disconnect/reconnect and after the bridge loses its upstream connection.
- Recover after OpenCode restarts with a new port or token; rediscovery must find the new endpoint and resynchronize.
- Run discovery with the real XDG state path and with an explicit `{ file }`; an isolated state directory must return `undefined` rather than attach to an unrelated service.
- Recover from missed events caused by the documented volatility of `GET /api/event` (row 7), resynchronizing through the snapshot or the experimental session log.
- Select the intended endpoint when more than one OpenCode service is registered, or use the explicit `--endpoint` override.
- When a test uses an isolated `XDG_*` state, avoid CLI commands that try to ensure a managed service on the default port; they can collide with an already-running service (Section 3.2).
- Read terminal output through `terminal/read` and render ANSI and Arabic safely.
- **Read-only proof:** a recording mock server asserts that only allowlisted `GET` requests (and, if the gate requires them, the isolated auth-bootstrap calls) arrive, and the static lint check passes.
- Security tests: wrong Host, wrong Origin, missing cookie, reused one-time code, non-GET methods, oversized POST body, a `javascript:` Markdown link, forwarded upstream error details, a token appearing in logs, and a cross-origin page attempting to read the SSE stream must all fail.

### Browser tests

Arabic/English corpus (Section 6.6) with pixel baselines using bundled fonts; copy fidelity via the clipboard; ANSI-safe terminal rendering; long-transcript performance; keyboard and screen-reader basics; narrow and wide desktop viewport layouts (mobile devices are out of scope); no network requests other than to the bridge.

### CI

A matrix of Linux and Windows (and macOS if supported) running lint, unit, integration, and Playwright tests, with the Playwright browsers and fonts pinned.

### Acceptance tests

1. Start OpenCode using the documented workflow.
2. Start the companion.
3. Open the browser viewer using the printed URL.
4. Send a test prompt through OpenCode itself.
5. Confirm that all supported user-visible events appear.
6. Confirm that Arabic and mixed content is readable.
7. Confirm that code, commands, URLs, and paths stay correctly ordered.
8. Confirm that terminal/tool output containing ANSI and Arabic renders safely and that Copy returns the exact source.
9. Confirm that the viewer cannot send commands or modify the OpenCode session.
10. Confirm that the viewer makes no network requests except to the local bridge (no remote fonts, scripts, images or analytics).
11. Repeat on Linux and Windows.

## 12. Suggested Repository Layout

Adapt to the verified packaging requirements and the architecture decision (Section 4.1).

```text
pluginarabic/
├── README.md
├── LICENSE
├── NOTICE
├── SECURITY.md
├── CONTRIBUTING.md
├── CHANGELOG.md
├── pplugin.md
├── package.json
├── tsconfig.json
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   ├── cli/
│   │   ├── main.ts
│   │   └── launch.ts
│   ├── opencode/
│   │   ├── readonly-client.ts
│   │   ├── auth.ts                # auth bootstrap only (row 19); no data operations
│   │   ├── adapter.ts
│   │   ├── capabilities.ts
│   │   └── plugin-entry.ts        # optional thin plugin (option B)
│   ├── bridge/
│   │   ├── server.ts              # serves the built viewer assets from src/viewer/dist
│   │   ├── auth.ts
│   │   ├── host-guard.ts
│   │   └── sse.ts
│   ├── shared/
│   │   ├── events.ts
│   │   └── validation.ts
│   └── viewer/
│       ├── app/
│       ├── components/
│       ├── bidi/
│       ├── fonts/
│       └── styles/
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── bidi/
│   └── e2e/
└── docs/
    ├── architecture.md
    ├── security.md
    ├── compatibility.md
    └── troubleshooting.md
```

## 13. Implementation Phases

1. **Phase 0 — Feasibility Gate (Section 3).** Pin the version, close the table, and run the remaining spike items (discovery/auth on each OS, multi-service selection, browser launch, and per-OS config paths; Appendix F records what the v2.4.3 Linux spike already covered), then record the architecture decision.
2. **Phase 1 — Read path.** `ReadOnlyClient`, discovery/auth module, adapter, snapshot and live events, multi-endpoint selection, unit tests, read-only proof test.
3. **Phase 2 — Bridge.** Loopback server, one-time code exchange, Host/Origin guards, SSE with IDs, replay buffer and resume, security tests.
4. **Phase 3 — Viewer core.** Timeline, per-block direction, streaming lock, Markdown, copy fidelity, bundled fonts.
5. **Phase 4 — Tools, status, errors, terminal.** Only the parts verified at the gate; ANSI-safe terminal output.
6. **Phase 5 — Search, accessibility, performance.** Arabic-aware search, virtualization, screen-reader checks.
7. **Phase 6 — Cross-platform and release.** Browser baseline, CI matrix, docs, packaging, AGPL review, first tagged release.

## 14. Documentation Requirements

README must explain:

- What the project does and does not do.
- Supported OpenCode versions, operating systems, and browser baseline.
- Installation and configuration (including the correct V2 `plugins` key in `opencode.jsonc` or `opencode.json` if option B is used).
- How to start the viewer and open the browser, including the manual URL fallback and the remote/VM/WSL port-forward case.
- Which event categories are supported, and which are unavailable because OpenCode does not expose them.
- How terminal/tool output is rendered, and the Copy versus selection semantics for ANSI and source control characters.
- The security and privacy model and data flow, including the no-telemetry/no-remote-request guarantee and how to report a vulnerability (`SECURITY.md`).
- How to stop and uninstall.
- Troubleshooting for port conflicts, browser launch failures, and connection loss.
- How to run tests and contribute.

Include a clear statement: this tool displays only information OpenCode exposes to its user; it does not reveal hidden model reasoning.

## 15. Licensing

Use AGPL-3.0-or-later consistently:

- Full license text in `LICENSE`; `"license": "AGPL-3.0-or-later"` in `package.json`.
- SPDX headers (`SPDX-License-Identifier: AGPL-3.0-or-later`) in source files.
- Review dependency licenses for compatibility, including the licenses of `@opencode/plugin` and any OpenCode SDK packages the project imports. The `anomalyco/opencode` repository page currently shows an MIT license (retrieved 2026-12-08), which is compatible as a dependency; the npm package's shipped license must still be **verified at the gate; do not assume it**.
- Document third-party assets (bundled fonts under their own licenses) in `NOTICE`; include the full OFL text for each bundled font and respect any Reserved Font Name.
- Add an affiliation/trademark disclaimer: the project is not affiliated with or endorsed by OpenCode or Anomaly.
- Contribution guidance consistent with AGPL (inbound = outbound; consider a DCO sign-off).

## 16. Risks and Mitigations

| Risk | Mitigation |
|---|---|
| OpenCode API differs by release; V2 docs changed from V1 | Pin the release; verify exact types and schemas; keep an adapter layer; document compatibility; do not use V1 keys or hooks |
| Experimental endpoints change without notice | Isolate them behind interfaces; keep a fallback to stable message endpoints; contract tests against the pinned release |
| Live event stream drops updates (documented volatility of `/api/event`, row 7) | Mandatory snapshot + durable experimental log resynchronization (rows 7, 12); deduplicate by stable ID |
| Discovery/auth from a separate process fails (row 19) | Use the documented `@opencode/client/service` `Service.discover()`/`Service.headers()` path; the v2.4.3 Linux spike has verified single-service discovery, and the gate must repeat it on Windows. Fallback is the manual flow (`opencode pair` creates a single-use, 5-minute link/code, verified on v2.4.3; web-UI creation not verified; the CLI redeems it through `GET /auth/connect/{code}` in the auth module), but the gate must verify the code-creation flow on each pinned OS release. `POST /api/pair` alone cannot bootstrap, because it needs an existing credential |
| More than one OpenCode service is registered | Gate test (criterion 4(f)); explicit `--endpoint` override or documented single-endpoint limitation |
| OpenCode restarts with a new port/token | Re-run discovery and resynchronize from a snapshot (Section 4.2); never cache endpoints or credentials |
| Plugin runtime cannot host a server | The v2.4.3 Linux spike confirms the Bun plugin host can serve HTTP/SSE and spawn processes; still default to the standalone CLI (option A) because of crash isolation and privilege, and verify the pinned release on Windows |
| A plugin-hosted bridge crashes or blocks OpenCode | Prefer option A; if B, keep it minimal and wrap everything in error boundaries |
| Multiple plugin instances (one per location) start several bridges | Singleton lock or port registry; or option A |
| Plugin `ctx` can mutate OpenCode | `ReadOnlyClient`, positive allowlist, lint rule, recorded-request test, no hooks/transforms |
| Visible UI data is not exposed through APIs | Mark unsupported; never scrape private internals or fabricate data |
| Mixed-direction rendering inconsistent | Per-block explicit `dir` computed from the first strong character, `dir="auto"` only as fallback, isolation, streaming lock, bundled fonts, automated corpus |
| Browser/font differences change bidi rendering | Pin the browser baseline and bundled fonts; pixel/visual tests plus manual checks |
| Invisible bidi characters corrupt copied text | Non-negotiable 2 and a control-character test that compares output with the source; preserve existing source controls, never add new ones |
| Source text uses bidi controls to spoof displayed text (Trojan-Source style) | Display source as given (requirement 1); never add controls; offer the optional "show invisible characters" toggle and document the limitation |
| ANSI/control sequences in terminal output inject markup or corrupt copy | ANSI-aware renderer, no raw HTML, visible escaping of unknown sequences, exact-source Copy, tests |
| Oversized or binary tool output exhausts memory | Response/item caps, binary detection, placeholders, on-demand fetch (Section 5) |
| Tool output contains malicious HTML or scripts | Escape, safe Markdown, strict CSP |
| Another website reads the local bridge | Loopback, Host allowlist, Origin check, cookie from one-time code, no CORS |
| Secrets appear in tool output | Optional labeled redaction; no logging of content; local-only traffic |
| VM/remote setups cannot reach loopback | Documented port forwarding; never bind all interfaces |
| Windows/Linux startup differs | Cross-platform adapters, argument-array spawning, CI matrix |
| Dependency or license problems | Pin, audit, license check in CI, `NOTICE` |

## 17. Definition of Done

The project is complete only when:

- It installs and runs on the pinned OpenCode v2 release.
- Linux and Windows workflows are tested and documented.
- The browser shows all supported user-visible OpenCode activity available through official interfaces.
- Unsupported or inaccessible data is clearly identified.
- Arabic, English, and mixed-direction text render correctly without modifying source text, and no control characters were added.
- Code, URLs, and file paths remain LTR; terminal and tool output use per-line plaintext direction when needed so Arabic reads correctly while source order is preserved. All of them copy correctly.
- Terminal/tool output with ANSI escapes renders safely, and Copy returns the exact raw source.
- The viewer makes no network requests except to the local bridge (no remote fonts, scripts, images or analytics).
- The supported browser baseline is tested and documented.
- The viewer is strictly read-only, proven by the lint check and the recorded-request test; the CLI discovers an existing service and never starts or stops it.
- The bridge is local-only and protected by the documented controls (Section 8).
- Memory and output caps are enforced and tested.
- Unit, integration, security, RTL, and end-to-end tests pass in CI.
- AGPL-3.0-or-later licensing, `NOTICE`, and documentation are complete.

## 18. Official References to Verify

Recheck every link against the pinned release before relying on it; documentation moves. The OpenCode documentation links below were retrieved successfully on 2026-12-08 during the rev. 3–6 verifications (Appendices B.1, C.1, D.1 and E.1). The standards and licensing links are stable references, but recheck them before release.

OpenCode v2:

- Docs home: https://opencode.ai/docs/
- Plugins (configure, discover, manage): https://opencode.ai/docs/plugins/
- Building plugins (overview): https://opencode.ai/docs/build/plugins/
- Server plugin API (context, events, hooks): https://opencode.ai/docs/build/plugins/server/
- TUI plugins: https://opencode.ai/docs/build/plugins/cli/
- HTTP API reference (replaces the V1 `docs/server` page): https://opencode.ai/docs/build/api
- OpenAPI document: https://opencode.ai/docs/openapi.json
- JavaScript client: https://opencode.ai/docs/build/client/
- Migrating from V1: https://opencode.ai/docs/build/plugins/migrate-v1/
- Repository: https://github.com/anomalyco/opencode

Standards and licensing:

- Unicode Bidirectional Algorithm (UAX #9): https://www.unicode.org/reports/tr9/
- Unicode bidi guidance for HTML/CSS (W3C i18n): https://www.w3.org/International/articles/inline-bidi-markup/
- MDN `dir` attribute: https://developer.mozilla.org/en-US/docs/Web/HTML/Global_attributes/dir
- MDN CSS `direction` and `unicode-bidi`: https://developer.mozilla.org/en-US/docs/Web/CSS/direction
- HTML Standard, `dir` auto-directionality: https://html.spec.whatwg.org/multipage/dom.html#the-dir-attribute
- CSS Custom Highlight API: https://developer.mozilla.org/en-US/docs/Web/API/CSS_Custom_Highlight_API
- Trojan Source (bidi control-character attacks): https://trojansource.codes/
- GNU AGPL: https://www.gnu.org/licenses/agpl-3.0.html
- SIL Open Font License: https://openfontlicense.org/

## 19. Instructions for the Plan-Reviewing AI

Review this plan critically before coding.

1. Verify every OpenCode API, plugin capability, event, endpoint, and payload against the exact pinned v2 release.
2. Identify unsupported assumptions and replace them with verified alternatives. Update the table in Section 3.
3. Confirm or overturn the architecture recommendation in Section 4.1 (standalone CLI vs. plugin-hosted bridge) using rows 18 and 19 and criterion 4(f).
4. Check whether the requested user-visible content (tools, terminal, reasoning) can actually be accessed through supported, read-only interfaces.
5. Preserve the strict read-only and privacy requirements, including the technical enforcement in Section 4.5.
6. Improve the BiDi strategy and propose concrete tests; keep the rule that the companion never adds control characters and preserves source controls exactly.
7. Check Windows and Linux implementation details, including headless, SSH and VM sessions.
8. Review security, dependency choices, AGPL compliance, packaging, and the release process.
9. Separate verified facts, recommendations, and unresolved questions (see Appendix A for the rev. 2 split, Appendix B for rev. 3, Appendix C for rev. 4, Appendix D for rev. 5, and Appendix E for rev. 6).
10. Return a complete revised `pplugin.md`, not merely a list of comments.
11. Do not start implementation until the Feasibility Gate is complete and critical uncertainties are resolved.

---

## Appendix A — Review findings recorded in rev. 2 (historical record)

> **Historical records.** Appendices A–D document earlier revisions and are kept for traceability. Where they conflict with the current plan (for example the old `dir="auto"` locking recommendation or the `Service.ensure()`/`stop()` lifecycle), the current sections and Appendix E govern.

### A.1 Errors fixed in the text

| # | Error in the previous version | Fix |
|---|---|---|
| 1 | Section 13 was missing (numbering jumped from 12 to 14) | Reconstructed as "Implementation Phases"; marked so it can be replaced |
| 2 | The repository-layout code block was never closed; a stray `<badge>` line and a stray ```` ```markdown ```` fence (leftovers from splitting the file in chat) swallowed the rest of the document when rendered | Removed; the code block is closed with a `text` fence |
| 3 | References pointed to V1-era pages (`/docs/server/`, `/docs/plugins/`) and the repo layout had no CI, `NOTICE`, `SECURITY.md`, `CONTRIBUTING.md` | Updated to V2 pages; layout extended |
| 4 | Section 3 asked whether a plugin entry point exists, but V2 documents it | Entry point, config key (`plugins`), install commands and event API recorded as Verified |

### A.2 Technical errors and gaps fixed

| # | Problem | Fix |
|---|---|---|
| 5 | "Read-only" was a promise, but the plugin `ctx` exposes mutating methods (prompt, interrupt, update, remove, permission reply, hooks) | Technical enforcement: allowlist client, lint, recorded-request test (Section 4.5) |
| 6 | Architecture left open (plugin vs. CLI) although Section 19 asks for a recommendation | Decision table and recommendation (Section 4.1) |
| 7 | Plugins load **per location**, so a plugin-hosted bridge could start several servers | Singleton requirement or CLI default |
| 8 | "Random token" and "no secrets in URLs" contradicted each other | Fragment-based one-time code exchanged for an HttpOnly cookie (Section 8) |
| 9 | Origin validation alone does not stop DNS rebinding (same-origin GETs carry no `Origin`) | Host header allowlist added |
| 10 | WebSocket or SSE left open; WebSocket is bidirectional | SSE chosen, with `Last-Event-ID` resume |
| 11 | "Stable direction strategy" for streaming was vague | First-strong-character rule with a lock and a test (Section 6.2) |
| 12 | Nothing forbade inserting LRM/RLM/isolate characters, which would alter copied text | Non-negotiable 2 and a clipboard test |
| 13 | "Terminal output is LTR" would misdisplay Arabic inside tool output | Code stays LTR; non-code output gets per-line plaintext mode |
| 14 | Arabic typography not addressed; remote fonts were banned without a replacement | Bundled OFL fonts, no letter-spacing, deterministic screenshots |
| 15 | Search ignored Arabic variants (tashkeel, alef forms) | Folded comparison with highlighting on the original text |
| 16 | Using `/context` as the "history" would silently drop everything before the last compaction | Message endpoint with pagination is the history source |
| 17 | Experimental endpoints (event log, wait) were not flagged | Treated as unstable behind an interface with fallback |
| 18 | Redaction rule conflicted with "preserve exact text" | Optional labeled redacted view; default shows source |
| 19 | Zod/TypeBox suggested without checking that OpenCode ships types and an OpenAPI document | Prefer official types/OpenAPI; validator only for the bridge's own messages |
| 20 | Remote/VM setups (browser and OpenCode on different machines) unaddressed | Section 4.6: port forwarding, no all-interface binding |
| 21 | No concrete bounds for memory or large outputs | Defaults and on-demand loading (Section 5) |
| 22 | License compatibility with `@opencode/plugin` assumed | Marked as to-be-verified at the gate |

### A.3 Split of statuses (as recorded in rev. 2, 2026-12-07)

**Verified (from official V2 docs, 2026-12-07):** plugin entry point and parts; `plugins` config key; plugin CLI commands; `ctx.event.subscribe`; session list and message endpoints with types and pagination; `/context` semantics; `/api/session/active`; presence of the experimental session log; mutating methods on `ctx`; per-location plugin instances; server pairing endpoints; OpenAPI document link; `/docs/server/` now redirects to the API reference.

**Recommendations (not yet proven):** standalone CLI as default; SSE over WebSocket; fragment-based one-time code; Host allowlist; per-block `dir="auto"` with a streaming lock; bundled Arabic fonts; Arabic-aware search folding; singleton strategy if a plugin hosts the bridge.

**Unresolved (must be closed at the gate):** exact event names and payload schemas; ordering guarantees; tool, terminal/PTY and visible-reasoning data shapes; how a separate process finds and authenticates to a running local OpenCode server; plugin host runtime and ability to serve HTTP and open a browser; macOS; licenses of the OpenCode SDK packages; the exact v2 release to pin.

## Appendix B — Review findings and verification log for rev. 3 (2026-12-08)

### B.1 Verification log

Method: the official documentation pages and the official OpenAPI document (`https://opencode.ai/docs/openapi.json`) were retrieved and inspected directly on 2026-12-08, in the spirit of Section 19. Quoted strings below are from those retrieved sources.

| # | Claim (rev. 2 row) | Result on 2026-12-08 | Evidence |
|---|---|---|---|
| 1 | Row 1: package parts and `@opencode/plugin` | Confirmed | https://opencode.ai/docs/build/plugins/ |
| 2 | Row 2: `Plugin.define({ id, setup })` with cleanup | Confirmed | https://opencode.ai/docs/build/plugins/server/ |
| 3 | Row 3: `plugins` key, local and global dirs | Confirmed; the docs' config file is `opencode.jsonc` | https://opencode.ai/docs/plugins/ |
| 4 | Row 4: `opencode plugin add\|list\|check\|update\|remove`, `opencode service restart` | Confirmed | https://opencode.ai/docs/plugins/ |
| 5 | Row 5: `ctx.event.subscribe({ types?, signal? })`, `AsyncIterable`, no `server.connected` for plugins | Confirmed verbatim, including the documented `EventContext` interface | https://opencode.ai/docs/build/plugins/server/#events |
| 6 | Row 6: event names and `V2EventEncoded` | Names confirmed: a 101-value enum in the OpenAPI document (Section 3.3). Rev. 2's candidates `shell.started`/`shell.ended` were wrong; actual names are `session.shell.started`/`session.shell.ended` | OpenAPI document |
| 7 | Row 7: delivery guarantees | Confirmed documented: `GET /api/event` is "Volatile by contract: a slow consumer overflows and fails the stream, and events during disconnection are missed" | OpenAPI document, `/api/event` description |
| 8 | Rows 8–11: session list, messages, context, active | Confirmed verbatim, including the exact 11-value message-type enum and the inbox note | OpenAPI document |
| 9 | Row 12: experimental session log (`after`, `follow`) | Confirmed ("exclusive aggregate sequence") | OpenAPI document |
| 10 | Row 13: tool activity | Confirmed at schema level: `Session.Message.Assistant.Tool`, `Session.Message.ToolState.{Running,Streaming,Completed,Error}`, `session.tool.*` events | OpenAPI document |
| 11 | Row 14: PTY routes | Confirmed; input routes identified and forbidden (`PUT /api/pty/{ptyID}`, `POST` creation/token routes); read routes are the `GET` set | OpenAPI document |
| 12 | Row 15: reasoning | Event names `session.reasoning.started/delta/ended` confirmed; user-visibility still decided at the gate | OpenAPI document |
| 13 | Row 16: mutating `ctx` methods and hooks | Confirmed and expanded: hooks verified as modifying (`session.hook("prompt", ...)` rewrites `event.prompt.text`; `tool.hook("execute.before", ...)`; `shell.hook("create.before", ...)`); new mutating names added to the forbidden list | https://opencode.ai/docs/build/plugins/server/ |
| 14 | Row 19: `/api/info`, `POST /api/pair`, `GET /auth/connect/{code}` | Endpoints confirmed verbatim; the bootstrap (first credential) remains open | OpenAPI document |
| 15 | Row 20: OpenAPI document | Confirmed retrieved (OpenAPI 3.1.0; the API page reports 205 operations and 579 schemas) | https://opencode.ai/docs/openapi.json |
| 16 | Row 21: TUI part (`./tui`) and Markdown renderers | Confirmed (`registerCodeBlockRenderer`, `registerInlineMathRenderer`) | https://opencode.ai/docs/build/plugins/cli/ |
| 17 | Row 23: V1 = `server()` hooks, `plugin` key, `@opencode-ai/plugin` scope | Confirmed; "V1 plugin implementations do not run in V2" | https://opencode.ai/docs/build/plugins/migrate-v1/ and the server page's "Support V1" section |
| 18 | Repository link | Confirmed: exists, described as "The open source coding agent", MIT license shown; `opencode-v2` referenced in install instructions | https://github.com/anomalyco/opencode |
| 19 | Row 18: plugin host runtime and browser launch | Not documented on the pages read; remains Needs investigation | — |

### B.2 Errors found in rev. 2 and fixed in rev. 3

| # | Error or gap in rev. 2 | Fix in rev. 3 |
|---|---|---|
| 1 | Event-name candidates `shell.started`/`shell.ended` do not exist in the verified vocabulary | Corrected to `session.shell.started`/`session.shell.ended` (row 6); full verified vocabulary added as Section 3.3 |
| 2 | "`opencode.json(c)`" was a mangled rendering of the config file name | Written explicitly as `opencode.jsonc` (rows 1, 3; Section 14). **Correction (rev. 6):** this diagnosis was wrong; the docs use `opencode.json(c)` as shorthand for either `opencode.json` or `opencode.jsonc`. Row 3 now states this and requires the gate to verify both filenames. |
| 3 | Section 4.5(5) said the bridge exposes only `GET` routes and everything else is `405`, contradicting Section 8's `POST` code exchange | Section 4.5(5) now allows exactly one `POST` route (the code exchange); everything else `405` |
| 4 | Section 4.5(1) said the client "sends only `GET` requests", contradicting the verified pairing flow (`POST /api/pair`) needed for auth | Data plane (GET allowlist) separated from an isolated auth-bootstrap module (`src/opencode/auth.ts`), covered by the same recorded-request test |
| 5 | The forbidden-method list in 4.5(2) missed verified mutating capabilities (`session.create`, `session.generate`, `session.switchAgent`, `session.switchModel`, `session.wait`, `permission.assert`, `credential.activate`, integration connect flows, `experimental.generate.*`) | List replaced with the verified names plus a **positive allowlist** rule: anything not explicitly allowlisted is never called |
| 6 | Copy fidelity required mouse selection and Ctrl+C to reproduce "the exact original text" — impossible for rendered Markdown (formatting markers disappear) and collapsed whitespace | Guarantee split and scoped (Section 6.3): explicit Copy = exact source always; selection = exact rendered characters; preformatted blocks byte-exact; corpus row updated (Section 6.6) |
| 7 | The documented volatility of `GET /api/event` (overflow, missed events during disconnection) was not captured | Row 7 verified; Section 4.2 and Section 5 now mandate snapshot/durable-log resynchronization on every reconnect; risk table updated |
| 8 | One-time-code flow lacked details: the fragment can persist in browser history; `Secure` cookie behavior on loopback varies by browser; `Path` unspecified | Section 8 hardened: immediate exchange, short expiry, `Path=/`, per-browser `Secure` handling recorded in `docs/security.md` |
| 9 | Host allowlist (`localhost` allowed) sat unexplained next to "print the literal `127.0.0.1` URL" | Section 8 explains the resolution nuance (`::1` fails before the bridge; the IPv4 Happy Eyeballs path arrives with `Host: localhost`) |
| 10 | "Load full output" had no verified endpoint to re-read from | Bound to the verified `GET /api/session/{sessionID}/message/{messageID}` (Section 5) |
| 11 | Gate exit criteria had no authentication check | Added criterion 3.2(d): the spike must authenticate from a separate process using documented mechanisms |
| 12 | Section 13 still carried a rev. 2 reconstruction note ("replace it with the original if you have it") | Removed; the historical record stays in Appendix A |
| 13 | Repository layout lacked an auth module and the served-viewer location | `src/opencode/auth.ts` added; bridge `server.ts` noted to serve `src/viewer/dist` (Section 12) |
| 14 | Windows paths for config/plugins were assumed | Section 10 and the gate checklist now require verifying the actual config/plugin directory paths per OS |
| 15 | License evidence for OpenCode packages was missing | Observed MIT on the repository (2026-12-08); npm package license still verified at the gate (Section 15) |
| 16 | Session-list query parameters were unspecified | Row 8 now lists the verified parameters (`limit`, `order`, `search`, `parentID`, `archived`, `directory`, `project`, `subpath`, `cursor`) |

### B.3 Split of statuses after the rev. 3 verification

**Verified on 2026-12-08:** plugin package layout and `@opencode/plugin` (row 1); `Plugin.define` entry point (row 2); `plugins` key in `opencode.jsonc` and plugin directories (row 3); plugin CLI commands and `opencode service restart` (row 4); `ctx.event.subscribe({ types?, signal? })` as an `AsyncIterable` with `server.connected` excluded for plugins (row 5, verbatim); the full 101-value event-type vocabulary and `V2EventEncoded` (row 6, Section 3.3); documented delivery guarantees including the volatility of `GET /api/event` (row 7); all four read endpoints with exact parameters and the exact message-type enum (rows 8–11); the experimental durable session log (row 12); tool schemas and tool events (row 13); PTY routes with the input routes identified (row 14); the expanded mutating `ctx` surface and hook behavior (row 16); per-location plugin instances (row 17); pairing/info/connect endpoints (row 19, endpoints only); the OpenAPI document (row 20); the TUI part and Markdown renderers (row 21); the V1/V2 split (row 23); the repository link (Section 18).

**Recommendations (not yet proven by a spike):** standalone CLI as default; SSE over WebSocket; fragment-based one-time code; Host allowlist; per-block `dir="auto"` with a streaming lock; bundled Arabic fonts; Arabic-aware search folding; singleton strategy if a plugin hosts the bridge; the positive-allowlist enforcement approach.

**Unresolved (must be closed at the gate):** per-event payload field details copied into `docs/compatibility.md` (row 6); user-visibility of reasoning content (row 15); the plugin host runtime, its permissions, HTTP serving, and browser launch (row 18); macOS (row 22); the npm-shipped license of `@opencode/plugin` (Section 15); the exact v2 release to pin (Section 3). **Resolved since rev. 3 (see Appendix C):** the discovery/auth bootstrap (row 19) — the documented `Service` API; what remains is proving it in the gate spike, including the registration-file location and version predicate on each OS.


---

## Appendix C — Review findings and verification log for rev. 4 (2026-12-08)

### C.1 Verification log

Method: independent re-verification against the official sources on 2026-12-08, not trusting rev. 3's citations. The official OpenAPI document (`https://opencode.ai/docs/openapi.json`, 1,047,755 bytes) was downloaded and analysed programmatically; the official documentation pages were re-fetched (`/docs/build/plugins/`, `/docs/plugins/`, `/docs/build/plugins/server/`, `/docs/build/plugins/cli/`, `/docs/build/api`, `/docs/build/client/`, `/docs/build/plugins/migrate-v1/`, `/docs/server/`, `github.com/anomalyco/opencode`); the two most consequential findings (the `Service` discovery/auth API and the persistent-PTY shutdown path) were spot-checked a second time against the live pages.

**Re-confirmed as correct in rev. 3:** the 101-value `types` filter enum (set-for-set identical to Section 3.3, no duplicates, no omissions); OpenAPI 3.1.0 with 166 paths, **205 operations, 579 schemas**; the 11-value message-type enum; all read-endpoint descriptions and parameters (rows 8–11, verbatim); the volatility wording of `GET /api/event`; the experimental session log wording; the plugin package layout, `Plugin.define` entry point, `plugins` key in `opencode.jsonc`, plugin CLI commands, `ctx.event.subscribe` signature with the `server.connected` exclusion; the mutating `ctx` surface and hook behaviour; per-location plugin instances; the TUI part and Markdown renderers; the repository link, MIT license, and the `anomalyco/tap/opencode-v2` install reference.

### C.2 Errors found in rev. 3 and fixed in rev. 4

| # | Error in rev. 3 | Severity | Fix in rev. 4 |
|---|---|---|---|
| 1 | Row 14 listed `POST /api/experimental/persistent-pty/{ptyID}/shutdown\|handoff` — those paths do not exist | Substantive | Replaced with the real top-level routes `POST /api/experimental/persistent-pty/shutdown` and `POST /api/experimental/persistent-pty/handoff`; flagged that their request shape is undocumented in the OpenAPI document |
| 2 | Row 14 / Section 4.5 treated "only documented `GET` routes" as the read-only test, but `GET /api/pty/{ptyID}/connect` is a GET that "accept[s] terminal input" | **Security** | Allowlist is now by explicit route name; the connect routes are excluded by name, and the persistent-PTY connect route is not allowlisted because its input behaviour is unverified |
| 3 | Section 3.3 presented the 101-value `types` filter enum as the full delivered event vocabulary; three real types were missing | Substantive | Section 3.3 re-scoped to the filter enum; the full `V2Event` union (106 members) is now stated, with `experimental.space.deleted` / `experimental.space.resync` / `experimental.space.updated` listed as deliverable but not filterable |
| 4 | Section 4.5(2) listed `session.fork` as a verified `ctx` method — it is not in the rendered `SessionContext` interface | Minor | Removed from the `ctx`-method list; noted it exists only as hook name `session.hook("fork", …)` and HTTP `POST /api/session/{sessionID}/fork`, both still forbidden |
| 5 | Rows 9, 10, 12 used the wrong path-parameter name `{id}` for session paths | Minor | Changed to `{sessionID}` everywhere, matching the OpenAPI document (Section 5 already used `{sessionID}`) |
| 6 | Row 12 attributed "May change without compatibility guarantees" to the session-log endpoint's own description | Minor | Attributed correctly to the generic disclaimer appended to experimental endpoints throughout the API reference |
| 7 | Row 19 missed the documented discovery/auth mechanism and proposed a circular bootstrap: `POST /api/pair` requires an existing credential (401), so it cannot be the first credential | **Substantive — changes the gate** | Row 19 rewritten around the documented `@opencode/client/service` `Service.discover()`/`ensure()`/`headers()` API; gate criterion 3.2(d), Section 4.1, Section 4.5(1), Section 9 and the Section 16 risk row re-scoped to test the `Service` API; manual pairing kept only as fallback |
| 8 | Row 14 omitted `GET /api/pty` (list PTY sessions), a legitimate read-only candidate | Minor | Added to the route inventory |

### C.3 Split of statuses after the rev. 4 verification

**Verified on 2026-12-08:** everything listed in C.1, plus: the `Service` discovery/auth API (`@opencode/client/service`) and the `opencode serve --service` command (row 19); the corrected PTY route inventory including the top-level shutdown/handoff routes and the input-accepting `GET /api/pty/{ptyID}/connect` route (row 14); the three `experimental.space.*` event types as members of the `V2Event` union, deliverable over `/api/event` when `types` is omitted (Section 3.3).

**Recommendations (not yet proven by a spike):** standalone CLI as default (strengthened by the verified `Service` API); SSE over WebSocket; fragment-based one-time code; Host allowlist; per-block `dir="auto"` with a streaming lock; bundled Arabic fonts; Arabic-aware search folding; singleton strategy if a plugin hosts the bridge; the positive-allowlist enforcement approach.

**Unresolved (must be closed at the gate):** per-event payload field details copied into `docs/compatibility.md` (row 6); user-visibility of reasoning content (row 15); the plugin host runtime, its permissions, HTTP serving, and browser launch (row 18); macOS (row 22); the npm-shipped license of `@opencode/plugin` (Section 15); the exact v2 release to pin (Section 3); proving the `Service` API in the gate spike on Linux and Windows, including the registration-file location and version predicate on each OS.

---

## Appendix D — Review findings and verification log for rev. 5 (2026-12-08)

> Historical record of rev. 5, kept for traceability. The gate criterion numbering used here (`3.2(d)`, `3.2(4e)`) was replaced in rev. 6 by `4(d)`/`4(e)`; the `Service.stop()` lifecycle advice in D.2 item 6 is superseded by the attach-only rule in Section 4.5(1). See Appendix E.

### D.1 Verification log

Method: independent re-verification, not trusting rev. 4's citations. The official OpenAPI document (`https://opencode.ai/docs/openapi.json`, 1,047,755 bytes, the same retrieval recorded in C.1) was re-analysed programmatically; the official JavaScript client page (`https://opencode.ai/docs/build/client/`) was fetched fresh; the retrieved `/docs/build/api` and `/docs/build/plugins/server` pages were re-inspected; and the rev. 4 text was diffed against rev. 3 to confirm that only the documented changes were made and no content was dropped.

| # | Claim (rev. 4) | Result on 2026-12-08 | Evidence |
|---|---|---|---|
| 1 | Row 19: `Service.discover()`/`ensure()`/`headers()` quotes, `opencode serve --service`, Node vs. browser entrypoints | Confirmed verbatim; additionally documented: `Service.stop()` "stops the exact registered service instance", a registration example with `file: "/var/run/opencode/service.json"` and a `version` compatibility predicate, and "Omit these options to use the standard registration path and `opencode serve --service` command" | https://opencode.ai/docs/build/client/ |
| 2 | Row 19: `POST /api/pair` requires an existing credential | Confirmed: the response list is `200/400/401`, the 401 described as `UnauthorizedError` (schema `UnauthorizedErrorEncoded`) | OpenAPI document |
| 3 | Row 14: PTY route descriptions | Confirmed verbatim: list "including exited sessions retained until removal"; PUT "Update the title or viewport size"; connect "Establish a WebSocket connection streaming PTY output and accepting terminal input" | OpenAPI document |
| 4 | Row 14: persistent-PTY connect input behaviour | **Corrected**: the route's parameters state input support — `input_protocol` ("send framed input messages instead of raw terminal input"), `takeover`, and `role` ("controller (the default) or observer") — so the route is confirmed input-capable; `role=observer` is a gate-evaluable read-only candidate | OpenAPI document |
| 5 | Row 14: persistent-PTY route documentation | Confirmed and completed: only the PUT carries a description ("Resize when size is present and rename when title is present"); `GET/DELETE /api/experimental/persistent-pty/{ptyID}`, `GET .../snapshot`, `POST .../connect-token`, `POST .../shutdown`, and `POST .../handoff` have none | OpenAPI document |
| 6 | Row 14 gap: session terminal routes | Discovered and verified: `GET /api/experimental/session/{sessionID}/terminal/read` — "Read the session's most recently controlled terminal ... without changing selection or taking control", with the in-description experimental disclaimer; `GET/POST .../terminal` are undocumented | OpenAPI document |
| 7 | Section 3.3: `V2Event` union = 106 members | Confirmed exactly: the 101 filterable types + `experimental.space.resync/updated/deleted` + `V2Event.rpc` (pattern `^rpc.`) + `V2Event.server.connected`; the remaining union member (`SessionStatusUpdated`) carries type `session.status`, so no additional type value exists | OpenAPI document |
| 8 | Section 3.3: `types` filter semantics | Confirmed verbatim: "Only send events of these types, plus the initial server.connected event. When omitted, all events are sent." — `server.connected` opens every stream even when filtered | OpenAPI document |
| 9 | Row 12: disclaimer attribution | Corrected: the in-description suffix "Experimental: may change without compatibility guarantees" appears on 48 experimental endpoints and is applied inconsistently; the session-log endpoint's own description does not carry it | OpenAPI document |
| 10 | C.1 counts | Confirmed: 166 paths, 205 operations, 579 schemas, OpenAPI 3.1.0 | OpenAPI document |
| 11 | C.2 item 4: `session.fork` not a `ctx` method | Confirmed against the rendered `SessionContext` interface (create, get, list, remove, context, `form.{list,create,get,reply,cancel}`, `instructions.entry.{list,put,remove}`, switchAgent, switchModel, update, move, prompt, generate, command, compact, synthetic, interrupt, wait — no fork); `form.reply/cancel` and `instructions.entry.put/remove` are verified mutating methods | https://opencode.ai/docs/build/plugins/server/ |
| 12 | Rev. 3 → rev. 4 integrity | Confirmed: the diff contains only the documented changes; no sections, corpus rows, or appendix entries were dropped | Local diff |

### D.2 Errors and gaps found in rev. 4 and fixed in rev. 5

| # | Error or gap in rev. 4 | Severity | Fix in rev. 5 |
|---|---|---|---|
| 1 | Row 14 claimed the persistent-PTY connect route's input behaviour is "not stated" | Substantive | The OpenAPI parameters state it (`input_protocol`, `takeover`, `role`): the route is confirmed input-capable and forbidden by evidence; `role=observer` is recorded as a gate-evaluable read-only candidate (row 14) |
| 2 | Row 14 and Section 5 omitted the session-scoped terminal routes, including the documented read-only `GET /api/experimental/session/{sessionID}/terminal/read` | Substantive — closes a capability gap | Added as the first verified read-only terminal source (experimental, adapter-isolated) in row 14, Section 5, and gate criterion 3.2(4e) |
| 3 | Row 14 flagged only shutdown/handoff as undocumented; `GET/DELETE /api/experimental/persistent-pty/{ptyID}`, `GET .../snapshot`, and `POST .../connect-token` equally carry no descriptions | Minor | Uniform rule stated in row 14: no description in the OpenAPI document → not allowlisted until the gate verifies the route against the pinned release |
| 4 | Row 12 / C.2 item 6 attributed the disclaimer to "experimental endpoints throughout the API reference" | Minor | Ground truth recorded: the in-description suffix appears on 48 experimental endpoints, is applied inconsistently, and is absent from the session-log endpoint's own description (row 12) |
| 5 | Section 4.5(2) missed the verified mutating routes `PUT/DELETE /api/experimental/persistent-pty/{ptyID}` and the verified mutating `ctx` methods `session.instructions.entry.put/remove` | Minor | Added to the forbidden list (row 16 and Section 4.5(2)); the positive allowlist is unchanged |
| 6 | The documented `Service.stop()` and the service lifecycle were not covered | Minor | Section 4.5(1): the CLI stops only instances it started via `ensure()` and never stops a discovered user-owned service. **Superseded in rev. 6:** the companion never calls `ensure()` or `stop()`; it attaches to an already-running service. |
| 7 | The verified fact that `GET /api/event` opens with `server.connected` even when `types` is specified was not captured | Minor (addition) | Section 4.2: the adapter uses it as the stream identity marker |
| 8 | Section 3.1 legend still referenced the rev. 3 verification | Editorial | Now references the rev. 4 and rev. 5 logs (Appendices C.1 and D.1) |
| 9 | Section 18 note referenced only the rev. 3 verification | Editorial | Updated to the rev. 3–5 verification logs |
| 10 | Section 19 item 9 listed only the rev. 2 and rev. 3 status splits | Editorial | Updated to include Appendices C and D |
| 11 | Appendix B.3 (a historical record) had been edited to include the `Service` API in its rev. 3-verified list, contradicting its own "Resolved since rev. 3" annotation | Editorial | Reverted to the historical text; the annotation remains, and the `Service` verification stays in Appendix C |

### D.3 Split of statuses after the rev. 5 verification

**Verified on 2026-12-08:** everything listed in C.1 and C.3, plus: the `Service.stop()` lifecycle method and the registration example (registration file, `version` compatibility predicate, standard `opencode serve --service` path) (row 19); the persistent-PTY connect route's documented input capability (`input_protocol`, `takeover`, `role`) (row 14); the session terminal routes, including the documented read-only `GET /api/experimental/session/{sessionID}/terminal/read` (row 14); the `V2Event` union's exact membership (106) and type-value set (Section 3.3); the `types` filter's "plus the initial server.connected event" behaviour (Section 4.2); the disclaimer's actual distribution (48 endpoints, inconsistently applied); the 166/205/579 counts; and the full rendered `SessionContext` surface including `form.reply/cancel` and `instructions.entry.put/remove` (row 16).

**Recommendations (not yet proven by a spike):** standalone CLI as default (strengthened by the verified `Service` API); SSE over WebSocket; fragment-based one-time code; Host allowlist; per-block `dir="auto"` with a streaming lock; bundled Arabic fonts; Arabic-aware search folding; singleton strategy if a plugin hosts the bridge; the positive-allowlist enforcement approach; using `role=observer` as the terminal display source instead of `terminal/read`.

**Unresolved (must be closed at the gate):** per-event payload field details copied into `docs/compatibility.md` (row 6); user-visibility of reasoning content (row 15); the plugin host runtime, its permissions, HTTP serving, and browser launch (row 18); macOS (row 22); the npm-shipped license of `@opencode/plugin` (Section 15); the exact v2 release to pin (Section 3); proving the `Service` API in the gate spike on Linux and Windows, including the registration-file location and version predicate on each OS; verifying the undocumented persistent-PTY routes (`GET/DELETE .../{ptyID}`, `GET .../snapshot`, `POST .../connect-token`, `POST .../shutdown`, `POST .../handoff`) and the undocumented `GET/POST .../terminal` routes against the pinned release before any of them is allowlisted; and choosing between `terminal/read` and a verified `role=observer` persistent-PTY connection as the terminal display source (row 14).

---

## Appendix E — Review findings and verification log for rev. 6 (2026-12-08)

### E.1 Verification log

Method: independent, section-by-section review of rev. 5, not trusting its citations. The official OpenAPI document (`https://opencode.ai/docs/openapi.json`, 1,047,755 bytes) was downloaded and analysed programmatically; the official pages for plugins, the server plugin API, the JavaScript client, TUI plugins, and V1 migration were re-fetched; and the relevant claims were checked against the retrieved text. The detailed issue list and every edit are in `review-report.md`.

| # | Claim checked | Result | Evidence |
|---|---|---|---|
| 1 | OpenAPI 3.1.0; 166 paths; 205 operations; 579 schemas | Confirmed exactly | OpenAPI document |
| 2 | 101 filterable event types; `V2Event` has 106 union members | Confirmed exactly; the 101-value list in Section 3.3 matches the enum set-for-set and in order | OpenAPI document, `/api/event` `types` enum and `V2Event` schema |
| 3 | `V2Event` membership arithmetic | Correct: 101 filterable + `server.connected` + `rpc.*` + three `experimental.space.*` = 106. `session.status` is represented by `SessionStatusUpdated` and adds no extra type value | OpenAPI document |
| 4 | `GET /api/event` volatility and `server.connected` behaviour | Confirmed verbatim: "Volatile by contract: a slow consumer overflows and fails the stream, and events during disconnection are missed"; the `types` filter "plus the initial server.connected event" | OpenAPI document |
| 5 | 11 message types and message/context/active descriptions | Confirmed verbatim | OpenAPI document |
| 6 | PTY routes and descriptions | Confirmed, including `PUT` title/viewport, `DELETE` terminate/remove, the input-accepting `GET .../connect`, and the persistent-PTY `input_protocol`/`takeover`/`role` parameters | OpenAPI document |
| 7 | Session terminal routes | Confirmed: `terminal/read` summary "Read the session's most recently controlled terminal" and description "Read the last physical rows without changing selection or taking control"; `GET/POST .../terminal` have no descriptions | OpenAPI document |
| 8 | `POST /api/pair` requires an existing credential | Confirmed: responses `200/400/401`, the 401 is `UnauthorizedError` | OpenAPI document |
| 9 | `Service` discovery/auth API | Confirmed verbatim: `discover()`, `ensure()`, `headers()`, `stop()`, `opencode serve --service`, the registration-file/version example | https://opencode.ai/docs/build/client/ |
| 10 | `opencode.json(c)` in the docs | Confirmed as shorthand for either `opencode.json` or `opencode.jsonc` (used in both the plugins and server pages); rev. 5's "mangled rendering" claim was wrong | https://opencode.ai/docs/plugins/ , https://opencode.ai/docs/build/plugins/server/ |
| 11 | 48 experimental endpoints carry the disclaimer | Confirmed exactly | OpenAPI document |
| 12 | Plugin package parts, `plugins` key, CLI commands, `ctx.event.subscribe`, hooks, `SessionContext`, per-location instances | Confirmed; `session.fork` is not a `ctx` method (it is a hook and an HTTP route) | https://opencode.ai/docs/build/plugins/ , https://opencode.ai/docs/build/plugins/server/ , https://opencode.ai/docs/plugins/ |
| 13 | TUI Markdown renderers and V1/V2 split | Confirmed | https://opencode.ai/docs/build/plugins/cli/ , https://opencode.ai/docs/build/plugins/migrate-v1/ |
| 14 | Repository MIT license and `opencode-v2` tap | Confirmed on the repository page | https://github.com/anomalyco/opencode |

### E.2 Issues found in rev. 5 and fixed in rev. 6

The complete list is in `review-report.md`. The substantive changes are:

1. Corrected the `opencode.json(c)` claim and required the gate to verify both filenames.
2. Made discovery attach-only (`discover()`/`headers()`); removed `ensure()`/`stop()` from normal operation, so the companion never starts or stops OpenCode.
3. Added multi-service selection and browser-launch/config-path criteria to the gate.
4. Distinguished the data-plane allowlist from the isolated auth module and added the manual `GET /auth/connect/{code}` fallback; the gate must verify that user-facing pairing-code creation exists.
5. Added the missing `DELETE /api/pty/{ptyID}` to the forbidden route list.
6. Clarified that existing source control characters are preserved while new ones are never added; aligned this with the control-character test.
7. Scoped the no-rewriting rule: Markdown/ANSI presentation is allowed, but the source is preserved and Copy returns it exactly.
8. Fixed the `dir="auto"` streaming contradiction: compute the direction, set an explicit `dir`, and use `dir="auto"` only as a fallback.
9. Added ANSI/control-sequence handling, exact-source Copy for terminal output, and corpus/security tests.
10. Fixed the Host allowlist rationale and cookie-origin inconsistency; the default origin is exactly `127.0.0.1:<port>`.
11. Fixed the "no secrets in URLs" heading; the one-time code is intentionally in the fragment and must not reach logs.
12. Added stable-ID rules that prevent content hashes from breaking streaming deduplication.
13. Added bridge sequence IDs, bounded replay, backpressure and session-switch behaviour.
14. Added runtime validation, OpenAPI type-generation drift checks, response/output caps, binary detection and a browser baseline.
15. Added link-scheme restrictions, credential-in-memory rules, no upstream error forwarding, request size limits and timeouts.
16. Added the optional "show invisible characters" aid and the Trojan-Source limitation.
17. Removed the out-of-scope mobile test, fixed the terminal-LTR contradiction in the Definition of Done and Section 6.1, and added tests for restart, unknown events, ANSI, source controls and no remote requests.
18. Added licensing/NOTICE details for bundled fonts and an affiliation disclaimer.
19. Added CSP guidance against inline scripts/styles, aligned the Section 6.6 copy-fidelity row with the ANSI copy semantics, and annotated the superseded rev. 5 lifecycle advice in Appendix D instead of silently rewriting the historical record.

### E.3 Split of statuses after the rev. 6 verification

**Verified on 2026-12-08:** the verified claims listed in C.1, C.3 and D.3, plus the E.1 checks: the 166/205/579 counts, the 101/106 event vocabulary, the `types`/`server.connected` behaviour, the PTY/terminal route descriptions, the `POST /api/pair` 401, the `Service` API quotes, the `opencode.json(c)` shorthand, and the 48-endpoint disclaimer count. The project-specific design fixes above are requirements, not external facts.

**Recommendations (not yet proven by a spike):** standalone CLI as default; attach-only discovery; SSE with bridge sequence IDs and a bounded replay buffer; fragment-based one-time code; exact-origin Host allowlist; per-block direction computed from the first strong character and set as an explicit `dir`, with a streaming lock and `dir="auto"` only as the pre-first-strong-character fallback; bundled Arabic fonts; Arabic-aware search via the CSS Custom Highlight API; singleton strategy if a plugin hosts the bridge; the positive-allowlist enforcement approach; and choosing `terminal/read` as the default terminal source, with `role=observer` only if the pinned release proves it rejects all input.

**Unresolved (must be closed at the gate):** per-event payload field details copied into `docs/compatibility.md` (row 6); user-visibility of reasoning content (row 15); the plugin host runtime, its permissions, HTTP serving, and browser launch (row 18); macOS (row 22); the npm-shipped license of `@opencode/plugin` (Section 15); the exact v2 release to pin (Section 3); proving `Service.discover()` when OpenCode is already running and defining its failure mode; verifying that the pinned release exposes user-facing pairing-code creation for the manual fallback; selecting among multiple registered services (criterion 4(f)); browser launch and per-OS config/plugin paths (criterion 4(g)); the browser `Secure`-cookie-on-loopback behaviour; runtime validation of the upstream payloads; ANSI renderer behaviour and its Copy/selection guarantees; the source-bidi spoofing policy and the optional "show invisibles" UX; verifying the undocumented persistent-PTY routes (`GET/DELETE .../{ptyID}`, `GET .../snapshot`, `POST .../connect-token`, `POST .../shutdown`, `POST .../handoff`) and the undocumented `GET/POST .../terminal` routes against the pinned release before any of them is allowlisted; and choosing between `terminal/read` and a verified `role=observer` persistent-PTY connection as the terminal display source (row 14).

**Spike update (2026-12-08):** Appendix F resolves the Linux plugin-host runtime/HTTP/SSE portion of row 18, the single-service `Service.discover()` proof in row 19, and pairing-code creation via `opencode pair`; the remaining items above stay open.
**Linux gate checks (2026-12-09):** Appendix F.2 closes 4(a) and 4(b) on Linux and the print-only part of 4(g); Windows, actual browser launch, and per-OS config/plugin paths remain open.

## Appendix F — Feasibility spike log (2026-12-08 and 2026-12-09)

Method: a throwaway project at `/tmp/opencode/spike/project`, isolated `XDG_*` directories, and a test server on `127.0.0.1:51999`, using the installed `opencode v2.4.3` and `@opencode/client@2.4.3`. The user's managed service on `127.0.0.1:49374` was never started, stopped, or reconfigured. The test server was stopped afterwards. Full results are in `spike-report.md`.

| # | Check | Result |
|---|---|---|
| 1 | Pairing-code creation and redemption | `opencode pair` (CLI) prints a single-use link valid for 5 minutes; `Accept: application/json` returns a token that works as the Basic-auth password; a browser-style request returns `302 /` and sets OpenCode's own session cookie (`SameSite=Lax`, 30 days, `HttpOnly`, no `Secure` on loopback). A web-UI creation screen was not verified. |
| 2 | Plugin host runtime and serving | The direct plugin at `.opencode/plugins/spike.js` loaded and ran; the configured package was discovered but rejected with the expected duplicate-ID error when both were enabled. Runs Bun 1.4.4 (Node 26.3.0 compatibility); `node:http` serves HTTP and SSE on loopback; `node:child_process` works. Browser launch was not verifiable. |
| 3 | Discovery and authentication | `Service.discover()` finds the running service; `Service.headers()` produces working Basic auth (`GET /api/info` 200); missing file and wrong version return `undefined`; attach-only. Discovery reads the XDG state registration file, so an isolated `XDG_STATE_HOME` returns `undefined`; use the real path or `{ file }`. |
| 4 | Browser launch | Unresolved: headless environment (`DISPLAY` unset, no `xdg-open`, no Chrome/Firefox). The manual URL fallback is mandatory; desktop Linux/Windows testing remains. |
| 5 | Spike-harness isolation | Some `opencode` CLI commands try to ensure a managed service on the default port and collide with an already-running service under an isolated XDG state. The harness must avoid them or use a separate port/service registration. |

**Effect on the gate:** row 18 is partially verified for Linux (plugin runtime, HTTP/SSE, child processes), but browser launch, Windows, port conflicts, and plugin permissions remain open. Row 19's single-service discovery is verified on Linux, but multi-service selection and Windows remain open. Pairing-code creation is verified via `opencode pair`, not via a web UI. The plugin remains privileged and crash-coupled, so option A stays the default. No secret, pairing code, token, or password is recorded here. The 2026-12-09 Linux checks close 4(a) and 4(b) on Linux and the print-only part of 4(g); Windows, actual browser launch, and per-OS config/plugin paths remain open.

### F.2 — Linux gate checks (2026-12-09)

Method: a throwaway project at `/tmp/opencode/linux-checks/project`, isolated `XDG_*` directories, and a test server on `127.0.0.1:52011`, using the installed `opencode v2.4.3` and the free model `opencode/deepseek-v4.1-flash-free`. The user's service on `127.0.0.1:49374` was never started, stopped, or reconfigured; the test server was stopped afterwards. Full results are in `linux-checks.md`.

| # | Check | Result |
|---|---|---|
| 6 | Session snapshot (4(a)) | `GET /api/session`, `GET /api/session/{id}`, `GET .../message`, `GET .../context`, and `GET .../message/{messageID}` all returned 200. Messages use `text` (user), `content[]` (assistant), and `outcome` (idle). Pagination works; a cursor cannot be combined with `order` (400 `InvalidCursorError`). `context` returns `{ data }` only, with no cursor. |
| 7 | Live events (4(b)) | `GET /api/event` opened with `server.connected` and then real `session.*` events; durable sequence 1–11 was observed. `session.text.delta` and `session.usage.updated` carry no `durable`; final text is in `session.text.ended`. `session.idle` did not arrive within 12–50 s, while the snapshot contained an `idle` item with `outcome: "succeeded"`. |
| 8 | Manual URL fallback (4(g), Linux) | In a headless isolated environment, `opencode pair` printed the single-use link and exited 0 without launching a browser; `POST /api/pair` returned `expires_in: 300` with auth and 401 without auth. Actual browser launch remains open. |
