const messages = document.getElementById("messages");
const form = document.getElementById("composer");
const input = document.getElementById("message");
const sendButton = form.querySelector(".send");
let level = "beginner";

const post = async (url, body) => {
  const response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.error || "Something went wrong.");
  return data;
};

const setLevel = (value) => {
  level = value;
  document.querySelectorAll(".level").forEach((button) => button.classList.toggle("is-active", button.dataset.level === value));
};

const addMessage = (text, who, extra = {}) => {
  const article = document.createElement("article");
  article.className = `msg msg--${who}` + (extra.alert ? " msg--alert" : "");
  article.dataset.dynamic = "1";
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  article.appendChild(paragraph);
  if (extra.feedback) {
    const meta = document.createElement("div");
    meta.className = "meta";
    meta.append(`${extra.source === "model" ? "AI" : "Offline"} · ${extra.level}`);
    [["too_hard", "Too hard"], ["too_easy", "Too easy"]].forEach(([value, label]) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = label;
      button.addEventListener("click", async () => {
        const data = await post("/api/feedback", { feedback: value });
        setLevel(data.level);
        meta.querySelectorAll("button").forEach((b) => b.remove());
        meta.append(` · next answers: ${data.level}`);
      });
      meta.appendChild(button);
    });
    article.appendChild(meta);
  }
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
  return article;
};

const ask = async (text) => {
  addMessage(text, "user");
  const typing = addMessage("MediGuide is thinking…", "bot");
  typing.classList.add("typing");
  sendButton.disabled = true;
  try {
    const data = await post("/api/chat", { message: text, level });
    typing.remove();
    addMessage(data.reply, "bot", { alert: data.source === "safety", feedback: data.source !== "safety", source: data.source, level: data.level });
  } catch (error) {
    typing.remove();
    addMessage(error.message, "bot", { alert: true });
  } finally {
    sendButton.disabled = false;
    input.focus();
  }
};

form.addEventListener("submit", (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  input.value = "";
  ask(text);
});
document.querySelectorAll(".level").forEach((button) => button.addEventListener("click", () => setLevel(button.dataset.level)));
document.querySelectorAll(".chip").forEach((chip) => chip.addEventListener("click", () => ask(chip.textContent)));
document.getElementById("reset").addEventListener("click", async () => {
  await post("/api/reset");
  messages.querySelectorAll("article:not(:first-child)").forEach((node) => node.remove());
});
