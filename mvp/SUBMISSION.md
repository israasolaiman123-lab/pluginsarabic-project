# Submission — OpenCode Arabic/RTL Viewer (Linux MVP)

## What was built

A small, read-only Linux viewer for OpenCode v2.4.3: a Python standard-library HTTP server (`server.py`) that binds only to `127.0.0.1` and serves one HTML page (`index.html`). It discovers a running OpenCode service through OpenCode's `service.json` (or redeems the single-use link printed by `opencode pair`), keeps the password in memory, lists sessions, opens a session, and displays its messages using the verified v2.4.3 shapes (`text` for user messages, `content[]` for assistant messages, `outcome` for idle). The page polls the session snapshot every 3 seconds, renders each text line with `dir="auto"` and `text-align: start`, uses an Arabic-capable local font stack, keeps fenced code blocks LTR, and never sends prompts or changes OpenCode state. It has no dependencies outside the Python standard library and no build step.

## Run

```bash
cd ~/pluginsarabic-project/mvp
python3 server.py
```

Open:

```text
http://127.0.0.1:8765/
```

Stop with `Ctrl+C`.

If OpenCode runs on a remote/headless host, forward the port:

```bash
ssh -L 8765:127.0.0.1:8765 <host>
```

Then open `http://127.0.0.1:8765/` on the desktop.

If the registration file is not found, use the verified pairing flow:

```bash
opencode pair
python3 server.py --pair-url "http://127.0.0.1:<port>/auth/connect/<code>"
```

The printed link is single-use and expires in 5 minutes. Do not save it in a file.

## Tests

Run:

```bash
cd ~/pluginsarabic-project/mvp
python3 test_mvp.py
```

| # | Test | Result |
|---|---|---|
| 1 | `test_01_session_list_is_arabic_and_authenticated` — session list is Arabic and authenticated | PASS |
| 2 | `test_02_messages_follow_cursor_without_order` — messages follow the cursor without sending `order` with it | PASS |
| 3 | `test_03_page_has_rtl_and_ltr_rules` — page has `dir="auto"`, the Arabic font stack, and LTR code-block rules | PASS |
| 4 | `test_04_password_is_not_exposed` — the temporary password is not exposed by `/`, `/api/sessions`, or `/api/session/ses_test` | PASS |
| 5 | `test_05_read_only_and_host_check` — non-loopback `Host` is rejected and `POST` returns `405` | PASS |
| 6 | `test_06_direction_uses_per_line_blocks` — an English-first message with Arabic colon/period/bullet lines and a code fence is served intact and uses per-line direction blocks | PASS |

Command result:

```text
Ran 6 tests in 0.758s
OK
```

### Additional verified checks

- The viewer was smoke-tested against the live service on `127.0.0.1:49374`: `GET /api/sessions` returned 19 sessions with the expected shape.
- The viewer was visually checked by the user in a browser on 2026-12-09; no errors were reported.
- Linux checks in `linux-checks.md` verified 4(a) snapshot reads, 4(b) live SSE events, and the print-only part of 4(g). The Linux 4(g) browser-launch check remains unverified; the MVP viewer was checked separately as noted above.

## Known limits

- Verified only on Linux with OpenCode `v2.4.3`; Windows was not tested.
- Shows up to 50 sessions from the upstream list.
- Follows message pages in ascending order up to 2,500 messages; the page renders the last 500 of them.
- Only text content is displayed. Other assistant `content[]` entries are shown as a muted “omitted in this MVP” note.
- Fenced code blocks (triple backticks) are rendered LTR; other Markdown is shown as plain text.
- Polling is every 3 seconds, so updates can be up to 3 seconds late. `session.idle` is not used.
- Visual rendering is verified manually, not by the automated tests; the automated tests cover the HTML/JS contract.
- The live-service smoke test covered session listing; the full viewer path, including messages, is covered by the deterministic tests with a fake upstream.
- The viewer binds to loopback only; remote use requires SSH port forwarding.

## What is NOT included

- Windows support or testing.
- Live event streaming.
- Tool events or tool details.
- Terminal view.
- Markdown beyond fenced code blocks.
- Any write operations: the viewer does not send prompts, create sessions, or change OpenCode state.
