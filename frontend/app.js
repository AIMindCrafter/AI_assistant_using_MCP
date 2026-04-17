const chatWindow = document.getElementById("chatWindow");
const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("message");
const clearBtn = document.getElementById("clearBtn");
const template = document.getElementById("messageTemplate");

function pushMessage(role, text) {
  const node = template.content.firstElementChild.cloneNode(true);
  node.classList.add(role);
  node.querySelector(".role").textContent = role;
  node.querySelector(".text").textContent = text;
  chatWindow.appendChild(node);
  chatWindow.scrollTop = chatWindow.scrollHeight;
}

async function sendMessage(message) {
  const res = await fetch("/api/chat", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });

  if (!res.ok) {
    throw new Error(`Request failed with status ${res.status}`);
  }

  const data = await res.json();
  return data.response;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = messageInput.value.trim();
  if (!message) {
    return;
  }

  messageInput.value = "";
  pushMessage("user", message);
  pushMessage("assistant", "Thinking...");

  const placeholder = chatWindow.lastElementChild;

  try {
    const reply = await sendMessage(message);
    placeholder.querySelector(".text").textContent = reply;
  } catch (error) {
    placeholder.querySelector(".text").textContent = `Error: ${error.message}`;
  }
});

clearBtn.addEventListener("click", async () => {
  try {
    const res = await fetch("/api/clear", { method: "POST" });
    const data = await res.json();
    pushMessage("assistant", data.status || "Conversation cleared.");
  } catch (error) {
    pushMessage("assistant", `Error clearing conversation: ${error.message}`);
  }
});

pushMessage("assistant", "Welcome. Ask a question to start.");
