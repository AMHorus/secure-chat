// Chat page (Milestone 2): show the messages and send new ones.

let lastData = "";

async function loadMessages() {
    const response = await fetch("/api/messages");
    if (response.status === 401) {
        window.location = "/login";
        return;
    }
    const messages = await response.json();

    // Only redraw if something changed
    const data = JSON.stringify(messages);
    if (data === lastData) return;
    lastData = data;

    const box = document.getElementById("messages");
    box.innerHTML = "";
    for (const msg of messages) {
        const div = document.createElement("div");
        div.className = "message";
        const name = document.createElement("b");
        name.textContent = msg.sender + ": ";
        const text = document.createElement("span");
        text.textContent = msg.text;   // textContent so HTML in a message is not run
        const time = document.createElement("div");
        time.className = "time";
        time.textContent = msg.time;
        div.append(name, text, time);
        box.appendChild(div);
    }
    box.scrollTop = box.scrollHeight;
}

async function sendMessage() {
    const input = document.getElementById("text");
    const response = await fetch("/api/messages", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({text: input.value})
    });
    const data = await response.json();
    if (response.ok) {
        input.value = "";
        document.getElementById("error").textContent = "";
        loadMessages();
    } else {
        document.getElementById("error").textContent = data.error;
    }
}

async function start() {
    const response = await fetch("/api/me");
    const me = await response.json();
    document.getElementById("me").textContent = me.username;
    document.getElementById("role").textContent = me.role;
    loadMessages();
    setInterval(loadMessages, 2000);   // check for new messages every 2 seconds
}

document.getElementById("send-button").onclick = sendMessage;
document.getElementById("text").onkeydown = function (event) {
    if (event.key === "Enter") sendMessage();
};
document.getElementById("logout-button").onclick = async function () {
    await fetch("/api/logout", {method: "POST"});
    window.location = "/login";
};

start();
