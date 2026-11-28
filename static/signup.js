// Password strength checker for the signup page.
// It uses the same rules as passwords.py. The backend checks again,
// because a user can skip JavaScript checks.

const COMMON_PASSWORDS = ["123456", "12345678", "123456789", "password", "password1",
    "password123", "qwerty", "qwerty123", "abc123", "111111",
    "123123", "admin", "admin123", "letmein", "welcome", "iloveyou"];
const LABELS = ["Very weak", "Very weak", "Weak", "Medium", "Strong", "Very strong"];
const COLORS = ["red", "red", "orange", "gold", "yellowgreen", "green"];

function passwordStrength(password) {
    let score = 0;
    let tips = [];
    if (password.length >= 8) score++; else tips.push("Use at least 8 characters");
    if (/[A-Z]/.test(password)) score++; else tips.push("Add a capital letter");
    if (/[a-z]/.test(password)) score++; else tips.push("Add a small letter");
    if (/[0-9]/.test(password)) score++; else tips.push("Add a number");
    if (/[^A-Za-z0-9]/.test(password)) score++; else tips.push("Add a symbol like ! @ # $");
    if (COMMON_PASSWORDS.includes(password.toLowerCase())) {
        score = 0;
        tips.unshift("This password is too common");
    }
    return {score: score, tips: tips};
}

// Update the bar every time the user types
document.getElementById("password").oninput = function () {
    const password = document.getElementById("password").value;
    const result = passwordStrength(password);
    const fill = document.getElementById("bar-fill");
    fill.style.width = (result.score * 20) + "%";
    fill.style.background = COLORS[result.score];
    document.getElementById("strength-label").textContent = "Strength: " + LABELS[result.score];

    const list = document.getElementById("tips");
    list.innerHTML = "";
    for (const tip of result.tips) {
        const item = document.createElement("li");
        item.textContent = tip;
        list.appendChild(item);
    }
};

document.getElementById("signup-button").onclick = async function () {
    const username = document.getElementById("username").value;
    const password = document.getElementById("password").value;
    const message = document.getElementById("message");

    if (password !== document.getElementById("password2").value) {
        message.textContent = "The two passwords are not the same";
        return;
    }
    if (passwordStrength(password).score < 3 || password.length < 8) {
        message.textContent = "Please choose a stronger password";
        return;
    }

    const response = await fetch("/api/signup", {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({username: username, password: password})
    });
    const data = await response.json();
    if (response.ok) {
        message.style.color = "green";
        message.textContent = "Account created! Going to the login page...";
        setTimeout(function () { window.location = "/login"; }, 1500);
    } else {
        message.style.color = "red";
        message.textContent = data.error;
    }
};
