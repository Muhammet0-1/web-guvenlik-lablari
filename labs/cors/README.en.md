# CORS Local Lab

[Türkçe](README.md) · [Test report](TEST_REPORT.md)

A Turkish educational UI that separates **the server receiving a request** from **browser JavaScript being allowed to read its response**. It uses two real HTTP origins on loopback, synthetic data, and real server-side in-memory events.

## Run

Python 3.10+; no third-party packages:

```sh
python3 lab.py
```

Open **http://127.0.0.1:8765** (use this numeric address, not `localhost`). Stop with Ctrl+C. For occupied ports: `python3 lab.py --ui-port 8875 --api-port 8876`. Ports must be different and between 1024 and 65535. The bind address is fixed to `127.0.0.1`. Windows may use `py lab.py`; Windows and macOS have not been tested.

| Scenario | Real server events | Body readable in JavaScript |
| --- | --- | --- |
| Simple GET without permission | GET | No |
| Rejected PATCH preflight | OPTIONS only | No |
| Allowed preflight and response | OPTIONS → PATCH | Yes |
| Allowed preflight; missing CORS header on final response | OPTIONS → PATCH | No |

Each run gets a fresh random ID and URL and replaces the previous event list. Preflight max-age is zero; responses are no-store. There is one active run globally; a second tab can invalidate the first tab's run. Logs are memory-only and not written to the terminal.

## Scope

Only fixed exercises and `SYNTHETIC-LAB` data are accepted. Exact loopback Host validation and UI Origin checks are enforced. Foreign and null origins are rejected; the state-changing UI route requires an Origin header. There are no external targets, scanners, proxies, accounts, telemetry, cookies, CSRF or authentication exercises. CORS is not authorization. Do not expose this educational server to LAN/Internet or tunnel it. Keep browser security and sandbox enabled.

## Verify

Use a locally installed Chromium, optionally selected with `CHROMIUM_BIN`. No browser or packages are downloaded:

```sh
python3 -m unittest discover -s tests -v
```

The stdlib DevTools client drives the real UI and Fetch through all scenarios three times, checking method order, response readability, synthetic body, unique runs, stale-run rejection, and 390px layout. HTTP tests check Host/Origin rejection, body limits and fixed routes. Temporary servers and the isolated browser profile are closed at the end. See [TEST_REPORT.md](TEST_REPORT.md) for the actual verified platform. No GitHub Actions or paid services are configured.

MIT License · Copyright 2026 Muhammet0-1.
