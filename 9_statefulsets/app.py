# A StatefulSet toy app that identifies its pod and stores messages on disk.
# GET / reports the hostname; GET /health provides a health check.
# GET /messages reads messages; POST /messages adds a JSON {"message": "..."}.
# GET /cluster/messages discovers ready pods via the headless service's SRV record.
# Mount a per-pod persistent volume at /data to retain messages across restarts.
# Set DATA_DIR to use a different storage directory.
import json
import os
import socket
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

import dns.exception
import dns.resolver
from flask import Flask, jsonify, request

app = Flask(__name__)
data_dir = Path(os.environ.get("DATA_DIR", "/data"))
messages_file = data_dir / "messages.txt"
headless_service = os.environ.get("HEADLESS_SERVICE", "my-flask")


@app.get("/")
def home():
    return jsonify(hostname=socket.gethostname(), data_dir=str(data_dir))


@app.get("/health")
def health():
    return "OK\n"


@app.get("/messages")
def read_messages():
    if not messages_file.exists():
        return jsonify(hostname=socket.gethostname(), messages=[])

    return jsonify(
        hostname=socket.gethostname(),
        messages=messages_file.read_text(encoding="utf-8").splitlines(),
    )


@app.get("/cluster/messages")
def read_cluster_messages():
    srv_name = f"_flask._tcp.{headless_service}"
    try:
        records = dns.resolver.resolve(srv_name, "SRV", search=True)
    except dns.exception.DNSException as error:
        return jsonify(error=f"Could not resolve {srv_name}: {error}"), 503

    peers = []
    opener = build_opener(ProxyHandler({}))
    for record in sorted(records, key=lambda record: str(record.target)):
        target = str(record.target).rstrip(".")
        url = f"http://{target}:{record.port}/messages"
        try:
            with opener.open(url, timeout=2) as response:
                result = json.load(response)
            peers.append({"pod": target, "data": result})
        except (URLError, OSError, ValueError) as error:
            peers.append({"pod": target, "error": str(error)})

    return jsonify(complete=all("error" not in peer for peer in peers), peers=peers)


@app.post("/messages")
def write_message():
    payload = request.get_json(silent=True)
    message = payload.get("message") if isinstance(payload, dict) else None
    if not isinstance(message, str) or not message.strip() or "\n" in message or "\r" in message:
        return jsonify(error="Provide a non-empty, single-line message"), 400

    data_dir.mkdir(parents=True, exist_ok=True)
    with messages_file.open("a", encoding="utf-8") as file:
        file.write(message + "\n")
    return jsonify(hostname=socket.gethostname(), message=message), 201


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)