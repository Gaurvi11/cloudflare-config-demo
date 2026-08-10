"""
Cloudflare Nov 2025 outage demo (illustrative, local-only simulation).

Simulates a "feature file" being distributed to a fleet of worker processes.
Two distribution strategies over the SAME simulated fleet:

  /distribute/naive     -> pushes the file straight to every worker.
                            If the file exceeds a hardcoded size limit,
                            EVERY worker panics and goes down (mirrors the
                            real failure mode: hard crash, not graceful
                            rejection).

  /distribute/validated -> checks the file against the size limit BEFORE
                            distributing. An oversized file is rejected at
                            the distributor; workers keep serving the last
                            known-good file instead of crashing.

GET /status returns current worker health + file version for both modes.
POST /reset restores everything to a healthy baseline.
"""

from flask import Flask, request, jsonify

app = Flask(__name__)

NUM_WORKERS = 5
MAX_FILE_SIZE_KB = 100  # hardcoded limit, mirrors Cloudflare's proxy limit

# naive fleet state
naive_workers_healthy = [True] * NUM_WORKERS
naive_current_file_kb = 50
naive_crash_count = 0

# validated fleet state
validated_workers_healthy = [True] * NUM_WORKERS
validated_current_file_kb = 50
validated_last_good_file_kb = 50
validated_rejected_count = 0


@app.route("/distribute/naive", methods=["POST"])
def distribute_naive():
    global naive_current_file_kb, naive_crash_count, naive_workers_healthy

    data = request.get_json()
    file_size_kb = data["file_size_kb"]
    naive_current_file_kb = file_size_kb

    if file_size_kb > MAX_FILE_SIZE_KB:
        # every worker receives the bad file and panics, all at once
        naive_workers_healthy = [False] * NUM_WORKERS
        naive_crash_count += 1
        return jsonify({
            "mode": "naive",
            "status": "distributed",
            "file_size_kb": file_size_kb,
            "result": "ALL WORKERS CRASHED",
        }), 500

    naive_workers_healthy = [True] * NUM_WORKERS
    return jsonify({
        "mode": "naive",
        "status": "distributed",
        "file_size_kb": file_size_kb,
        "result": "workers healthy",
    })


@app.route("/distribute/validated", methods=["POST"])
def distribute_validated():
    global validated_current_file_kb, validated_last_good_file_kb
    global validated_rejected_count, validated_workers_healthy

    data = request.get_json()
    file_size_kb = data["file_size_kb"]

    if file_size_kb > MAX_FILE_SIZE_KB:
        # rejected before it ever reaches a worker
        validated_rejected_count += 1
        return jsonify({
            "mode": "validated",
            "status": "rejected",
            "file_size_kb": file_size_kb,
            "result": f"rejected at distributor, workers still serving last good file ({validated_last_good_file_kb}KB)",
        }), 422

    validated_current_file_kb = file_size_kb
    validated_last_good_file_kb = file_size_kb
    validated_workers_healthy = [True] * NUM_WORKERS
    return jsonify({
        "mode": "validated",
        "status": "distributed",
        "file_size_kb": file_size_kb,
        "result": "workers healthy",
    })


@app.route("/status", methods=["GET"])
def status():
    return jsonify({
        "naive": {
            "current_file_kb": naive_current_file_kb,
            "workers_healthy": sum(naive_workers_healthy),
            "workers_total": NUM_WORKERS,
            "crash_events": naive_crash_count,
        },
        "validated": {
            "current_file_kb": validated_current_file_kb,
            "last_good_file_kb": validated_last_good_file_kb,
            "workers_healthy": sum(validated_workers_healthy),
            "workers_total": NUM_WORKERS,
            "rejected_events": validated_rejected_count,
        },
    })


@app.route("/reset", methods=["POST"])
def reset():
    global naive_workers_healthy, naive_current_file_kb, naive_crash_count
    global validated_workers_healthy, validated_current_file_kb
    global validated_last_good_file_kb, validated_rejected_count

    naive_workers_healthy = [True] * NUM_WORKERS
    naive_current_file_kb = 50
    naive_crash_count = 0

    validated_workers_healthy = [True] * NUM_WORKERS
    validated_current_file_kb = 50
    validated_last_good_file_kb = 50
    validated_rejected_count = 0

    return jsonify({"status": "reset"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=7200, debug=True)
