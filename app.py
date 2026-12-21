from collections import deque
from datetime import datetime, timezone
from http import HTTPStatus
import json
import os
from pathlib import Path
from socketserver import ThreadingMixIn
from threading import Lock
from urllib.parse import parse_qs
from wsgiref.simple_server import WSGIServer, make_server

BASE = Path(__file__).resolve().parent
FILES = {
    "/": ("templates/index.html", "text/html; charset=utf-8"),
    "/static/style.css": ("static/style.css", "text/css; charset=utf-8"),
    "/static/chat.js": ("static/chat.js", "text/javascript; charset=utf-8"),
}
messages = deque(maxlen=500)
messages_lock = Lock()


def application(environ, start_response):
    def respond(status, body, content_type):
        start_response(
            f"{status} {HTTPStatus(status).phrase}",
            [("Content-Type", content_type), ("Content-Length", str(len(body)))],
        )
        return [body]

    def reply(status, data):
        return respond(status, json.dumps(data, ensure_ascii=False).encode("utf-8"),
                       "application/json; charset=utf-8")

    path = environ.get("PATH_INFO", "/")
    method = environ.get("REQUEST_METHOD", "GET")
    if path in FILES and method == "GET":
        filename, content_type = FILES[path]
        return respond(200, (BASE / filename).read_bytes(), content_type)
    if path != "/api/messages":
        return reply(404, {"error": "Nie znaleziono strony."})

    if method == "GET":
        room = parse_qs(environ.get("QUERY_STRING", "")).get("room", [""])[0].strip()
        if not 1 <= len(room) <= 32:
            return reply(400, {"error": "Podaj nazwę pokoju (1–32 znaki)."})
        with messages_lock:
            result = [m for m in messages if m["room"] == room][-100:]
        return reply(200, {"messages": result})

    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or "0")
            if not 1 <= length <= 16384:
                raise ValueError
            data = json.loads(environ["wsgi.input"].read(length))
            if not isinstance(data, dict):
                raise ValueError
            fields = [data.get(key, "") for key in ("room", "name", "text")]
            if not all(isinstance(value, str) for value in fields):
                raise ValueError
            room, name, text = (value.strip() for value in fields)
            if not (1 <= len(room) <= 32 and 1 <= len(name) <= 24 and 1 <= len(text) <= 1000):
                raise ValueError
        except (ValueError, UnicodeError):
            return reply(400, {"error": "Sprawdź nazwę pokoju, nick i wiadomość."})
        message = {"room": room, "name": name, "text": text,
                   "time": datetime.now(timezone.utc).isoformat()}
        with messages_lock:
            messages.append(message)
        return reply(201, {"message": message})
    return reply(405, {"error": "Nieobsługiwana metoda."})


class LocalServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    with make_server("127.0.0.1", port, application, server_class=LocalServer) as server:
        print(f"Orbit Chat: http://127.0.0.1:{port}", flush=True)
        server.serve_forever()
