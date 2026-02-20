/**
 * Handles the login page. 
 * We use a challenge-response flow so passwords aren't sent naively.
 */

document.addEventListener("DOMContentLoaded", () => {
    document.getElementById("login-form").addEventListener("submit", handleLogin);
});

async function handleLogin(e) {
    e.preventDefault();
    const ui = {
        error: document.getElementById("error-msg"),
        btn: document.getElementById("login-btn"),
        user: document.getElementById("username").value.trim(),
        pass: document.getElementById("password").value
    };

    if (!ui.user || !ui.pass) {
        return showError("Enter your username and password.");
    }

    setLoading(true);

    try {
        // 1. Get a fresh challenge nonce from the server
        const challengeResp = await API.post("/api/v1/auth/challenge", { username: ui.user });
        if (!challengeResp.ok) throw new Error("Could not reach server.");
        
        const { challenge } = await challengeResp.json();

        // 2. Send the credentials + challenge for validation
        const loginResp = await API.post("/api/v1/auth/login", {
            username: ui.user,
            password: ui.pass,
            challenge
        });

        if (!loginResp.ok) {
            const err = await loginResp.json();
            throw new Error(err.detail || "Login failed.");
        }

        // 3. Success! Store the token and redirect
        const session = await loginResp.json();
        sessionStorage.setItem("sessionToken", session.token);
        
        window.location.href = session.role === "admin" ? "admin.html" : "chat.html";

    } catch (err) {
        showError(err.message);
    } finally {
        setLoading(false);
    }

    function showError(msg) {
        ui.error.textContent = msg;
    }

    function setLoading(isLoading) {
        ui.btn.disabled = isLoading;
        ui.btn.textContent = isLoading ? "Signing in..." : "Sign In";
        if (isLoading) ui.error.textContent = "";
    }
}
