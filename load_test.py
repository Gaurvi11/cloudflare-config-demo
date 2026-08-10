"""
Simulates the exact sequence behind the Cloudflare Nov 2025 outage:

  1. A normal, healthy feature file gets distributed (50KB).
  2. A permissions bug causes duplicate rows, doubling the file size (110KB) —
     over the hardcoded 100KB limit.

Runs this sequence through BOTH the naive distributor and the validated one,
so we can see the difference in outcome.
"""

import requests

BASE_URL = "http://localhost:7200"

GOOD_FILE_KB = 50
BAD_FILE_KB = 110  # duplicated rows doubled the file size, past the 100KB limit


def run_sequence(strategy: str):
    print(f"\n--- {strategy.upper()} distributor ---")

    print(f"Step 1: distributing healthy file ({GOOD_FILE_KB}KB)...")
    r = requests.post(f"{BASE_URL}/distribute/{strategy}", json={"file_size_kb": GOOD_FILE_KB})
    print(f"  -> {r.status_code}: {r.json()['result']}")

    print(f"Step 2: distributing corrupted file ({BAD_FILE_KB}KB, duplicated rows)...")
    r = requests.post(f"{BASE_URL}/distribute/{strategy}", json={"file_size_kb": BAD_FILE_KB})
    print(f"  -> {r.status_code}: {r.json()['result']}")


if __name__ == "__main__":
    print("Resetting state...")
    requests.post(f"{BASE_URL}/reset")

    run_sequence("naive")
    run_sequence("validated")

    print("\nFinal status:\n")
    status = requests.get(f"{BASE_URL}/status").json()

    print("NAIVE distributor (no validation):")
    n = status["naive"]
    print(f"  Workers healthy: {n['workers_healthy']}/{n['workers_total']}")
    print(f"  Crash events:    {n['crash_events']}")

    print("\nVALIDATED distributor (checks before pushing):")
    v = status["validated"]
    print(f"  Workers healthy: {v['workers_healthy']}/{v['workers_total']}")
    print(f"  Rejected events: {v['rejected_events']}")
    print(f"  Still serving last good file: {v['last_good_file_kb']}KB")
