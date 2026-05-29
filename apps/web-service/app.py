"""Flask Web Service for CodeArts DevOps Demo."""

import math
import os
import socket
import time

import psutil
from flask import Flask, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# Prometheus metrics
REQUEST_COUNT = Counter("http_requests_total", "Total requests", ["method", "endpoint"])
REQUEST_LATENCY = Histogram("http_request_duration_seconds", "Request latency")


@app.route("/")
def index():
    REQUEST_COUNT.labels(method="GET", endpoint="/").inc()
    return jsonify({
        "service": "codearts-demo-web",
        "version": "1.0.0",
        "pod_ip": socket.gethostbyname(socket.gethostname()),
        "hostname": socket.gethostname(),
    })


@app.route("/health")
def health():
    REQUEST_COUNT.labels(method="GET", endpoint="/health").inc()
    return jsonify({"status": "ok"})


@app.route("/api/info")
def info():
    REQUEST_COUNT.labels(method="GET", endpoint="/api/info").inc()
    return jsonify({
        "hostname": socket.gethostname(),
        "pod_ip": socket.gethostbyname(socket.gethostname()),
        "cpu_percent": psutil.cpu_percent(interval=1),
        "memory_percent": psutil.virtual_memory().percent,
    })


@app.route("/api/compute", methods=["POST"])
def compute():
    REQUEST_COUNT.labels(method="POST", endpoint="/api/compute").inc()
    data = request.get_json() or {}
    duration = data.get("duration", 5)
    complexity = data.get("complexity", 10000)

    start = time.time()
    while time.time() - start < duration:
        [math.sqrt(i) for i in range(complexity)]

    return jsonify({
        "task": "compute",
        "duration": duration,
        "complexity": complexity,
        "status": "completed",
    })


@app.route("/api/memory", methods=["POST"])
def memory():
    REQUEST_COUNT.labels(method="POST", endpoint="/api/memory").inc()
    data = request.get_json() or {}
    size_mb = data.get("size_mb", 100)
    duration = data.get("duration", 10)

    buffer = bytearray(size_mb * 1024 * 1024)
    time.sleep(duration)
    del buffer

    return jsonify({
        "task": "memory",
        "size_mb": size_mb,
        "duration": duration,
        "status": "completed",
    })


@app.route("/metrics")
def metrics():
    REQUEST_COUNT.labels(method="GET", endpoint="/metrics").inc()
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(host="0.0.0.0", port=port)
