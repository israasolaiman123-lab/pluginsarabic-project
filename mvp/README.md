# OpenCode Arabic/RTL Viewer — Linux MVP

A deliberately small, **read-only** viewer for OpenCode v2.4.3 on Linux. It lists sessions, opens one session, and shows its messages in a browser with Arabic/RTL support.

No dependencies outside the Python standard library. No build step.

## Scope

- **Verified environment:** Linux, OpenCode `v2.4.3`, the HTTP API behavior recorded in `../linux-checks.md`.
- **Read-only:** the viewer only sends `GET` requests upstream. It never sends prompts, creates sessions, or changes OpenCode state.
- **Included:** session list, text transcript (paginated; see Limits), 3-second polling of the session snapshot, per-message `dir="auto"`, Arabic-capable local font stack, LTR code blocks.
- **Not included (on purpose):** Windows, live event streaming, tool events/tool details, terminal view, Markdown beyond fenced code blocks.

## Requirements

- Linux
- Python 3.10 or newer
- A running OpenCode v2.4.3 service, normally on `127.0.0.1`

Check:

```bash
python3 --version
opencode --version
```

## Run it

```bash
git clone https://github.com/israasolaiman123-lab/pluginsarabic-project.git
cd pluginsarabic-project/mvp
python3 server.py
```

Then open this address in a browser:

```text
http://127.0.0.1:8765/
```

The server binds to `127.0.0.1` only. Press `Ctrl+C` to stop it.

If OpenCode runs on a remote/headless host, forward the viewer port from your desktop:

```bash
ssh -L 8765:127.0.0.1:8765 <host>
```

Then open `http://127.0.0.1:8765/` on your desktop.

By default it reads OpenCode's own registration file:

```text
$XDG_STATE_HOME/opencode/service.json
```

or, when `XDG_STATE_HOME` is unset:

```text
~/.local/state/opencode/service.json
```

That file is created and owned by OpenCode. The viewer reads it and keeps the password in memory; it does not copy the password anywhere.

### If the registration file is not found

Use the pairing flow that was already verified on Linux:

1. Run:

   ```bash
   opencode pair
   ```

2. Copy the printed single-use link immediately. It expires in 5 minutes.
3. Start the viewer with that link:

   ```bash
   python3 server.py --pair-url "http://127.0.0.1:<port>/auth/connect/<code>"
   ```

The viewer redeems the link with `Accept: application/json`, receives a token, and uses it as the Basic-auth password. **Do not save the link in a file or commit it.** Prefer the default `service.json` path when it exists.

### Options

```text
python3 server.py [--port PORT] [--state-file PATH] [--pair-url URL]
```

- `--port` — local viewer port, default `8765`.
- `--state-file` — explicit path to OpenCode's `service.json`.
- `--pair-url` — one-time link printed by `opencode pair`.

## Test it

From the `mvp/` directory:

```bash
python3 test_mvp.py
```

Expected result:

```text
Ran 6 tests in ...
OK
```

What the test does:

- Starts a fake OpenCode upstream on loopback and the **real** `server.py` against a temporary registration file.
- Uses a real Arabic user message and a real Arabic assistant reply (with an embedded code block).
- Checks the exact verified shapes: `text` for user messages, `content[]` for assistant messages, `outcome` for idle.
- Checks cursor pagination and confirms that `order` is **not** sent with a cursor.
- Checks `dir="auto"` and `text-align: start` per line block, the Arabic font stack, and LTR code-block markup.
- Checks that an English-first message with Arabic colon/period/bullet lines is split into per-line direction blocks and keeps its code fence LTR.
- Checks that the temporary test password is not exposed by any viewer endpoint.
- Checks the read-only `POST` rejection and the loopback `Host` check.

The test never contacts the real OpenCode service and uses no real password or pairing code; the fake upstream gets a temporary dummy credential in a temporary directory.

## What was verified on this machine

- `python3 test_mvp.py` passes all 6 tests.
- The viewer was also smoke-tested against the live service on `127.0.0.1:49374`: `GET /api/sessions` returned 19 sessions with the expected shape.
- The viewer was visually checked by the user in a browser on 2026-12-09; no errors were reported. The automated tests still run headless and check the HTML/JS contract, not pixel rendering.
- Windows was not tested.

See [`../docs/compatibility.md`](../docs/compatibility.md) for the verified API behavior and open items.

## Security notes

- Listens on `127.0.0.1` only.
- Read-only: `POST`, `PUT`, and `DELETE` return `405`.
- Rejects requests whose `Host` header is not `127.0.0.1` or `localhost`.
- Holds the upstream password only in memory.
- Does not log request headers or response bodies.
- No remote fonts, scripts, images, or analytics. The page has a restrictive Content-Security-Policy.
- Upstream text is inserted with `textContent`, never with `innerHTML`, so message content cannot inject HTML or scripts.

### Fonts

The page asks for `Noto Sans Arabic`, `Noto Naskh Arabic`, then common system fonts. It does not download fonts. If Arabic appears as empty boxes on a minimal Linux desktop, install an Arabic font, for example:

```bash
sudo apt install fonts-noto-naskh-arabic
```

Then reload the page.

## Limits

- Shows up to 50 sessions from the upstream list.
- Follows message pages in ascending order up to 2,500 messages; the page renders the last 500 of them.
- Only text content is displayed. Other assistant `content[]` entries are shown as a muted “omitted in this MVP” note.
- Fenced code blocks (triple backticks) are rendered LTR; other Markdown is shown as plain text.
- Polling is every 3 seconds, so updates can be up to 3 seconds late. `session.idle` is not used at all.

## Files

```text
mvp/
├── server.py       # local HTTP server + OpenCode read client
├── index.html      # one-page viewer (vanilla JS/CSS)
├── test_mvp.py     # end-to-end test with a real Arabic message
├── README.md       # this file
└── PROGRESS.md     # one-line progress log
```

## Troubleshooting

| Message | Fix |
|---|---|
| `OpenCode service registration not found` | Start OpenCode, or pass `--state-file`, or use `--pair-url` after `opencode pair`. |
| `OpenCode rejected the credentials` | The service may have restarted. Restart the viewer so it re-reads `service.json`, or pair again. |
| `Could not reach OpenCode` | Confirm OpenCode is running and the URL in `service.json` is reachable. |
| `could not bind 127.0.0.1:8765` | Another process uses the port; choose another with `--port 8766`. |
