# Cloudflare 2025 — Config Propagation Demo

Companion code for **Day 27/91 | The Incident: Cloudflare**

This is a local, illustrative simulation of the failure mode behind
Cloudflare's November 2025 outage: a hardcoded file-size limit that caused
a hard crash instead of a graceful rejection, once a corrupted "feature
file" exceeded it.

## The idea

A permissions change caused a database query to return duplicate rows,
which fed into a config file distributed network-wide. That file doubled
in size, blew past a hardcoded limit, and every server that received it
panicked instead of rejecting the bad data.

This demo compares two ways of handling that same scenario:

| Naive distributor                          | Validated distributor                          |
|----------------------------------------------|--------------------------------------------------|
| Pushes the file straight to every worker      | Validates the file size before distributing        |
| Oversized file crashes every worker            | Oversized file rejected before it reaches a worker |
| No fallback — workers just go down             | Workers keep serving the last known-good file       |

## Setup

```bash
python3 -m venv venv
source venv/bin/activate
python3 -m pip install flask requests
```

## Run it

**Terminal 1 — start the app:**
```bash
python3 app.py
```

**Terminal 2 — run the simulated incident:**
```bash
python3 load_test.py
```

You'll see a healthy file distributed successfully, followed by a corrupted
(oversized) file — and the very different outcomes between the naive and
validated distribution strategies.

## Try it live

```bash
curl -X POST http://localhost:7200/distribute/naive \
  -H "Content-Type: application/json" \
  -d '{"file_size_kb": 110}'

curl http://localhost:7200/status
```
