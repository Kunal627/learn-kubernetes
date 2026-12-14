from flask import Flask
import os
import time

app = Flask(__name__)

ROLE = os.getenv("ROLE", "writer")

@app.route("/")
def home():
    return f"Hello from {ROLE} container!"

@app.route("/write")
def write():
    with open("/data/message.txt", "a") as f:
        f.write(f"Written by Flask! {time.time()}\n")
    return "Data written!"

@app.route("/read")
def read():
    if not os.path.exists("/data/message.txt"):
        return "No data found!"

    with open("/data/message.txt") as f:
        return f.read()

if ROLE == "reader":
    while True:
        if os.path.exists("/data/message.txt"):
            with open("/data/message.txt") as f:
                print("Shared file contents:", f.read())
        else:
            print("Waiting for file...")
        time.sleep(10)

else:
    app.run(host="0.0.0.0", port=5000)