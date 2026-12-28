const chat = document.querySelector("#chat");
const messages = [];

function show(role, text) {
  const item = document.createElement("li");
  item.className = role;
  if (role === "user") item.textContent = text;
  else item.innerHTML = text;
  chat.append(item);
}

document.querySelector("#form").addEventListener("submit", async event => {
  event.preventDefault();
  const input = document.querySelector("#text");
  messages.push({ role: "user", content: input.value });
  show("user", input.value);
  input.value = "";
  const res = await fetch("/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ messages }),
  });
  const { text } = await res.json();
  messages.push({ role: "assistant", content: text });
  show("assistant", text);
});
