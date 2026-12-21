const el = (id) => document.getElementById(id);
let current = null;
let timer = null;
let lastContent = "";
let loading = false;

function showError(message) {
  el("error").textContent = message;
}

function renderMessages(messages) {
  const signature = JSON.stringify(messages);
  if (signature === lastContent) return;
  const log = el("messages");
  const nearBottom = log.scrollHeight - log.scrollTop - log.clientHeight < 60;
  const fragment = document.createDocumentFragment();
  for (const message of messages) {
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    const meta = document.createElement("div");
    meta.className = "meta";
    const time = new Date(message.time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
    meta.textContent = message.name + " · " + time;
    const body = document.createElement("div");
    body.className = "body";
    body.textContent = message.text;
    bubble.append(meta, body);
    fragment.append(bubble);
  }
  log.replaceChildren(fragment);
  if (nearBottom || !lastContent) log.scrollTop = log.scrollHeight;
  lastContent = signature;
}

async function refresh() {
  const session = current;
  if (!session || loading) return;
  loading = true;
  try {
    const response = await fetch("/api/messages?room=" + encodeURIComponent(session.room), { cache: "no-store" });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Błąd połączenia.");
    if (current !== session) return;
    renderMessages(data.messages);
    el("status").textContent = "Połączono";
  } catch (error) {
    if (current === session) el("status").textContent = "Brak połączenia. Ponawiam…";
  } finally {
    loading = false;
  }
}

el("join-form").addEventListener("submit", (event) => {
  event.preventDefault();
  const name = el("name").value.trim();
  const room = el("room").value.trim();
  if (!name || !room) return showError("Podaj nick i nazwę pokoju.");
  current = { name, room };
  lastContent = "";
  el("messages").replaceChildren();
  el("room-title").textContent = room;
  el("status").textContent = "Łączenie…";
  el("join-panel").hidden = true;
  el("chat-panel").hidden = false;
  showError("");
  refresh();
  clearInterval(timer);
  timer = setInterval(refresh, 2500);
  el("message").focus();
});

el("leave").addEventListener("click", () => {
  current = null;
  clearInterval(timer);
  el("chat-panel").hidden = true;
  el("join-panel").hidden = false;
  showError("");
});

el("send-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const session = current;
  const text = el("message").value.trim();
  if (!session || !text) return;
  const button = el("send-form").querySelector("button");
  button.disabled = true;
  try {
    const response = await fetch("/api/messages", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...session, text }),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "Nie wysłano wiadomości.");
    if (current === session) {
      el("message").value = "";
      showError("");
      refresh();
    }
  } catch (error) {
    if (current === session) showError("Nie udało się wysłać wiadomości. Spróbuj ponownie.");
  } finally {
    button.disabled = false;
    el("message").focus();
  }
});
