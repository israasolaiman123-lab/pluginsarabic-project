# OpenCode Arabic/RTL Viewer

[![tests](https://github.com/israasolaiman123-lab/pluginsarabic-project/actions/workflows/tests.yml/badge.svg)](https://github.com/israasolaiman123-lab/pluginsarabic-project/actions/workflows/tests.yml)

A local, read-only browser companion for OpenCode v2.4.3 on Linux. It reads OpenCode session snapshots over the verified HTTP API and displays session messages in a browser page, giving Arabic and mixed Arabic/English content a browser rendering path with native bidi layout. The repository contains the planning and verification documents and the working MVP under `mvp/`.

## How to run

Requirements:

- Linux
- Python 3.10 or newer
- OpenCode v2.4.3 running, normally on `127.0.0.1`

```bash
git clone https://github.com/israasolaiman123-lab/pluginsarabic-project.git
cd pluginsarabic-project/mvp
python3 server.py
```

Open:

```text
http://127.0.0.1:8765/
```

Stop with `Ctrl+C`.

If OpenCode runs on a remote/headless host, forward the viewer port:

```bash
ssh -L 8765:127.0.0.1:8765 <host>
```

Then open `http://127.0.0.1:8765/` on the desktop.

If OpenCode's registration file is not found, use the verified pairing flow:

```bash
opencode pair
python3 server.py --pair-url "http://127.0.0.1:<port>/auth/connect/<code>"
```

The printed link is single-use and expires in 5 minutes. Do not save it in a file.

Run the tests with:

From the repository root:

```bash
cd pluginsarabic-project/mvp
python3 test_mvp.py
```

GitHub Actions runs the same 6 tests on every push and pull request: [tests workflow](https://github.com/israasolaiman123-lab/pluginsarabic-project/actions/workflows/tests.yml).

## Verified results

- All 6 MVP tests pass:
  - Session list is Arabic and authenticated.
  - Messages follow the cursor without sending `order` with it.
  - The page has `dir="auto"`, the Arabic font stack, and LTR code-block rules.
  - The temporary test password is not exposed by the viewer endpoints.
  - Non-loopback `Host` requests are rejected and `POST` returns `405`.
  - An English-first message with Arabic colon/period/bullet lines and a code fence is served intact and uses per-line direction blocks.
- The viewer was smoke-tested against the live service on `127.0.0.1:49374`: `GET /api/sessions` returned 19 sessions with the expected shape.
- The viewer was visually checked by the user in a browser on 2026-12-09; no errors were reported.
- Linux checks verified 4(a) snapshot reads, 4(b) live SSE events, and the print-only part of 4(g). The Linux 4(g) browser-launch check remains unverified; the MVP viewer was checked separately as noted above.

For the verified API behavior and remaining compatibility items, see [`docs/compatibility.md`](docs/compatibility.md).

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

## What is not included

- Windows support or testing.
- Live event streaming.
- Tool events or tool details.
- Terminal view.
- Markdown beyond fenced code blocks.
- Any write operations: the viewer does not send prompts, create sessions, or change OpenCode state.

## License

AGPL-3.0-or-later. See the [LICENSE](LICENSE) file.
