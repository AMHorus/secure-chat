// Chat page: shows the messages, sends new ones, and shows the
// users panel to moderators and admins.

let me = null;
let lastData = "";
let lastUsers = "";

function can(permission) {
    return me.permissions.includes(permission);
}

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
        div.append(name, text);

        // Show a delete button if this user is allowed to delete the message
        if (can("delete_any_message") || (msg.sender === me.username && can("delete_own_message"))) {
            const button = document.createElement("button");
            button.className = "delete";
            button.textContent = "x";
            button.title = "Delete";
            button.onclick = function () { deleteMessage(msg.id); };
            div.appendChild(button);
        }
        div.appendChild(time);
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
        setTimeout(loadMessages, 300);   // give the server a moment to save it
    } else {
        document.getElementById("error").textContent = data.error;
        if (response.status === 503) setTimeout(function () { window.location = "/login"; }, 2000);
    }
}

async function deleteMessage(id) {
    const response = await fetch("/api/messages/" + id, {method: "DELETE"});
    const data = await response.json();
    if (!response.ok) document.getElementById("error").textContent = data.error;
    setTimeout(loadMessages, 300);
}

// ---------- users panel (moderator and admin) ----------

async function postJSON(url, body) {
    const response = await fetch(url, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) document.getElementById("error").textContent = data.error;
    setTimeout(loadUsers, 300);
}

async function loadUsers() {
    const response = await fetch("/api/users");
    if (!response.ok) return;
    const users = await response.json();

    // Only redraw if something changed (so a drop-down is not reset while you use it)
    const data = JSON.stringify(users);
    if (data === lastUsers) return;
    lastUsers = data;

    const table = document.getElementById("users-table");
    table.innerHTML = "";

    for (const user of users) {
        const row = document.createElement("tr");
        const nameCell = document.createElement("td");
        nameCell.textContent = user.username + (user.banned ? " (banned)" : "");
        const roleCell = document.createElement("td");
        const actionCell = document.createElement("td");

        // Admins can change roles and ban, but only for users with a lower role
        if (can("change_role") && user.level < me.level) {
            const select = document.createElement("select");
            for (const role of ["user", "moderator", "admin"]) {
                const option = document.createElement("option");
                option.value = role;
                option.textContent = role;
                if (role === user.role) option.selected = true;
                select.appendChild(option);
            }
            select.onchange = function () {
                postJSON("/api/users/" + user.username + "/role", {role: select.value});
            };
            roleCell.appendChild(select);
        } else {
            roleCell.textContent = user.role;
        }

        if (can("ban_user") && user.level < me.level) {
            const button = document.createElement("button");
            button.textContent = user.banned ? "Unban" : "Ban";
            button.onclick = function () {
                postJSON("/api/users/" + user.username + "/ban", {banned: !user.banned});
            };
            actionCell.appendChild(button);
        }

        row.append(nameCell, roleCell, actionCell);
        table.appendChild(row);
    }
}

async function start() {
    const response = await fetch("/api/me");
    if (!response.ok) {
        window.location = "/login";
        return;
    }
    me = await response.json();
    document.getElementById("me").textContent = me.username;
    document.getElementById("role").textContent = me.role;

    if (can("view_users")) {
        document.getElementById("admin-panel").style.display = "block";
        loadUsers();
        setInterval(loadUsers, 5000);
    }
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
