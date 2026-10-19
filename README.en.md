# Cache Isolation Lab

[Türkçe](README.md) · [Actual test report](TEST_REPORT.md)

A Turkish local learning UI asking: **we got a cache HIT, but whose data is it?** ALICE-LAB and BOB-LAB are fixed synthetic selectors, not real accounts or authentication.

## Run

Python 3.10+, standard library only:

```sh
python3 lab.py
```

Open **http://127.0.0.1:8767**, using the numeric address rather than `localhost`. Stop with Ctrl+C. Use `python3 lab.py --port 8877` if occupied; ports must be 1024–65535. The bind address is fixed to `127.0.0.1`. Windows may use `py lab.py`; Windows and macOS were not tested.

## Experiments

- **Broken path-only cache:** `/profile` returns the first selector's marker to the other selector on HIT. Both A→B and B→A demonstrate the error.
- **Context partitioning:** `/profile|user=ALICE-LAB` and its BOB-LAB counterpart store separate data. Repeats HIT the correct partition.
- **Shared public catalog:** `/catalog` returns `PUBLIC-CATALOG` for both selectors. Shared HIT is expected and is not a data isolation violation here.
- **No-store model:** bypasses cache reads and writes. Every request is MISS and produces a new origin result; stored entries stay at zero.

The UI shows request order, selector, key, HIT/MISS, the marker newly produced by the origin on this request, and the returned marker. HIT does not call the origin, so its origin column is blank. The returned marker still identifies the original synthetic producer. A generation counter and cache entry count help explain this difference.

Reset clears all entries, events, and counters. Changing scenarios also starts fresh; changing selectors preserves the cache to demonstrate order effects. Tabs share one global in-memory model. Only the last 200 events are retained; the sequence counter continues until reset. At most two cache entries exist. No events are persisted.

## Limits and safety

This is an **educational in-memory cache model**, not a real CDN or authentication system. All actual HTTP responses to the browser use `Cache-Control: no-store`; displayed HIT/MISS values belong to the Python model. Adding a user to a cache key does not solve authorization. Origin access checks, tenant/role/permission context, invalidation and storage policies still need independent design. The context scenario only demonstrates these synthetic ownership partitions.

Exact loopback Host validation, same-Origin POST requirements, foreign/null Origin rejection, fixed routes and enum inputs, and a 128-byte body limit keep the scope local. There are no external targets, scanners, proxies, cookies, real accounts, telemetry or persisted user data. Keep browser security and sandbox enabled. Do not expose this educational server to a LAN or the Internet or tunnel it.

## Verify

```sh
python3 -m unittest discover -s tests -v
```

Requires installed Chromium, optionally selected by `CHROMIUM_BIN`. No browser or packages are downloaded. A stdlib DevTools client drives the real UI. Model and browser checks cover both request orders, repeat HITs, shared public data, no-store, full reset, fixed inputs, Host/Origin guards, body/event bounds, and 390px overflow. Temporary processes and profile are closed at the end. See [TEST_REPORT.md](TEST_REPORT.md) for platform limits. No GitHub Actions or paid services are configured.

MIT License · Copyright 2026 Muhammet0-1.
