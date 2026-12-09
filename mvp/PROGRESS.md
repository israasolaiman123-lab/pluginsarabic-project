Scaffold: created mvp/ folder. Next: write the Python read-only server.
UI: wrote index.html (session list, message view, 3s polling, dir="auto", Arabic font, LTR code blocks). Next: write and run the Arabic-message test.
Test: wrote test_mvp.py; 5 checks pass, including Arabic text through content[], cursor pagination, dir="auto"/LTR code markup, no password exposure. Next: smoke-test against the live read-only service and write README.
Smoke test: default command reached the live service on 127.0.0.1:49374 and listed 19 sessions; wrote README.md with run/test steps. Next: final syntax and safety checks.
Done: syntax checked, real secret scan clean, 5/5 tests passed at that stage; README has exact run steps. Next: open http://127.0.0.1:8765/ in a desktop browser for a visual check.
Direction + visual: per-line dir="auto" blocks with text-align: start; LTR code fences; 6/6 tests pass. User opened the viewer in a browser and reported it working with no errors. Next: final docs/commit.
