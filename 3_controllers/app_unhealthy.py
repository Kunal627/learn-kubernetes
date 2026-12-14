import time

from flask import Flask

app = Flask(__name__)
started_at = time.monotonic()
UNHEALTHY_AFTER_SECONDS = 120


@app.route("/")
def home():
	return {"message": "This app becomes unhealthy after 2 minutes."}


@app.route("/health")
def health():
	if time.monotonic() - started_at >= UNHEALTHY_AFTER_SECONDS:
		return {"status": "unhealthy"}, 503
	return {"status": "healthy"}, 200


if __name__ == "__main__":
	app.run(host="0.0.0.0", port=5000)
