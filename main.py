"""One hello endpoint, served by Flask.

Run:  python main.py
Then GET http://127.0.0.1:8000/hello
"""

from flask import Flask, jsonify

app = Flask(__name__)


@app.get("/hello")
def hello():
    return jsonify(message="hello")


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000)
