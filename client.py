"""Klient okienkowy Orbit Chat. Python 3 + Tkinter."""
import json
import queue
import threading
import time
import tkinter as tk
from tkinter import ttk
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def api_call(base, room, payload=None):
    if payload is None:
        url = base + "/api/messages?" + urlencode({"room": room})
        request = Request(url)
    else:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = Request(base + "/api/messages", data=data,
                          headers={"Content-Type": "application/json"}, method="POST")
    with urlopen(request, timeout=70) as response:
        return json.load(response)


class OrbitClient:
    def __init__(self, root):
        self.root = root
        self.events = queue.Queue()
        self.outbox = None
        self.stop_event = None
        self.session = 0
        self.last_messages = None
        root.title("Orbit Chat")
        root.geometry("740x540")
        root.minsize(540, 380)
        root.protocol("WM_DELETE_WINDOW", self.close)
        frame = ttk.Frame(root, padding=18)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Orbit Chat", font=("TkDefaultFont", 20, "bold")).pack(anchor="w")
        ttk.Label(frame, text="Czat internetowy").pack(anchor="w", pady=(0, 14))
        form = ttk.Frame(frame)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        self.address = tk.StringVar(value="http://127.0.0.1:5000")
        self.name = tk.StringVar()
        self.room = tk.StringVar(value="Znajomi")
        self.fields = []
        for row, (label, variable) in enumerate((
            ("Adres serwera", self.address), ("Nick", self.name), ("Pokój", self.room)
        )):
            ttk.Label(form, text=label).grid(row=row, column=0, sticky="w", padx=(0, 12), pady=4)
            entry = ttk.Entry(form, textvariable=variable)
            entry.grid(row=row, column=1, sticky="ew", pady=4)
            self.fields.append(entry)
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=10)
        self.join_button = ttk.Button(buttons, text="Połącz", command=self.join)
        self.join_button.pack(side="left", padx=(0, 8))
        self.leave_button = ttk.Button(buttons, text="Rozłącz", command=self.leave, state="disabled")
        self.leave_button.pack(side="left")
        self.status = tk.StringVar(value="Niepołączony")
        ttk.Label(frame, textvariable=self.status, wraplength=650).pack(anchor="w", pady=(0, 6))
        log_frame = ttk.Frame(frame)
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Text(log_frame, state="disabled", wrap="word", font="TkTextFont")
        scrollbar = ttk.Scrollbar(log_frame, command=self.log.yview)
        self.log.configure(yscrollcommand=scrollbar.set)
        scrollbar.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)
        compose = ttk.Frame(frame)
        compose.pack(fill="x", pady=(12, 0))
        self.text = tk.StringVar()
        self.entry = ttk.Entry(compose, textvariable=self.text, state="disabled")
        self.entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.entry.bind("<Return>", self.send)
        self.send_button = ttk.Button(compose, text="Wyślij", command=self.send, state="disabled")
        self.send_button.pack(side="right")
        ttk.Label(frame, text="Pokoje są publiczne dla osób znających nazwę. Nie wysyłaj danych poufnych.",
                  wraplength=650).pack(anchor="w", pady=(10, 0))
        root.after(100, self.poll)

    def controls(self, active):
        self.join_button.configure(state="disabled" if active else "normal")
        self.leave_button.configure(state="normal" if active else "disabled")
        for field in self.fields:
            field.configure(state="disabled" if active else "normal")
        for widget in (self.entry, self.send_button):
            widget.configure(state="normal" if active else "disabled")

    def join(self):
        base = self.address.get().strip().rstrip("/")
        name, room = self.name.get().strip(), self.room.get().strip()
        try:
            url = urlsplit(base)
            valid = url.scheme in ("http", "https") and bool(url.netloc) and not url.query and not url.fragment
        except ValueError:
            valid = False
        if not valid or not 1 <= len(name) <= 24 or not 1 <= len(room) <= 32:
            self.status.set("Podaj adres serwera, nick (1–24 znaki) i pokój (1–32 znaki).")
            return
        self.session += 1
        session = self.session
        stop = self.stop_event = threading.Event()
        outbox = self.outbox = queue.Queue()
        self.last_messages = None
        self.log.configure(state="normal")
        self.log.delete("1.0", "end")
        self.log.configure(state="disabled")
        self.controls(True)
        self.status.set("Łączenie… Pierwsze uruchomienie serwera może potrwać chwilę.")

        def worker():
            next_poll = 0.0
            while not stop.is_set():
                try:
                    try:
                        text = outbox.get_nowait()
                    except queue.Empty:
                        text = None
                    if text is not None:
                        try:
                            api_call(base, room, {"room": room, "name": name, "text": text})
                            self.events.put((session, "sent", text))
                        except (OSError, ValueError, HTTPError, URLError):
                            self.events.put((session, "send_error", text))
                        next_poll = 0.0
                    if time.monotonic() >= next_poll:
                        data = api_call(base, room)
                        self.events.put((session, "messages", data["messages"]))
                        next_poll = time.monotonic() + 2.5
                except (OSError, ValueError, KeyError, HTTPError, URLError):
                    self.events.put((session, "offline", None))
                    next_poll = time.monotonic() + 5
                stop.wait(0.2)

        threading.Thread(target=worker, daemon=True).start()

    def send(self, event=None):
        text = self.text.get().strip()
        if self.outbox is not None and 1 <= len(text) <= 1000:
            self.outbox.put(text)
            self.text.set("")
        elif len(text) > 1000:
            self.status.set("Wiadomość może mieć do 1000 znaków.")
        return "break"

    def poll(self):
        try:
            while True:
                session, kind, value = self.events.get_nowait()
                if session != self.session:
                    continue
                if kind == "messages":
                    self.status.set("Połączono")
                    if value != self.last_messages:
                        lines = []
                        for item in value:
                            lines.append(f'{item["name"]}: {item["text"]}')
                        self.log.configure(state="normal")
                        self.log.delete("1.0", "end")
                        self.log.insert("end", "\n\n".join(lines))
                        self.log.configure(state="disabled")
                        self.log.see("end")
                        self.last_messages = value
                elif kind == "offline":
                    self.status.set("Brak połączenia. Ponawiam próbę…")
                elif kind == "send_error":
                    if not self.text.get():
                        self.text.set(value)
                    self.status.set("Nie potwierdzono wysłania. Sprawdź czat przed ponowną próbą.")
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def leave(self):
        self.session += 1
        if self.stop_event:
            self.stop_event.set()
        self.stop_event = None
        self.outbox = None
        self.controls(False)
        self.status.set("Niepołączony")

    def close(self):
        self.leave()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    OrbitClient(root)
    root.mainloop()
