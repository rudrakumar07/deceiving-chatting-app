/**
 * Logic for the Admin Dashboard.
 * We've split this into State, UI, and Actions to keep it manageable.
 */

// --- Dashboard state ---
const State = {
    currentPage: { users: 1, logs: 1 },
    pageSize: 20
};

// --- Check permissions before doing anything ---
(async function checkSession() {
    const token = sessionStorage.getItem("sessionToken");
    if (!token) {
        // No token, no admin access.
        window.location.href = "index.html";
        return;
    }

    // Double check with the server that we are actually an admin.
    // The backend already enforces this, but this keeps the UI clean.
    try {
        const resp = await API.get("/api/v1/users/me");
        if (!resp.ok) throw new Error("Unauthorized");
        
        const user = await resp.json();
        if (user.role !== 'admin') {
            console.error("Non-admin access attempt blocked.");
            window.location.href = "chat.html";
        }
    } catch (err) {
        window.location.href = "index.html";
    }
})();

/**
 * Setup the page once the browser is ready.
 */
document.addEventListener("DOMContentLoaded", async () => {
    // Wire up the buttons and forms
    setupEventListeners();
    
    try {
        // Fetch everything we need for the initial view
        await Promise.all([
            loadUsers(), 
            loadLogs(), 
            checkLockdownStatus(), 
            loadSettings()
        ]);
    } catch (err) {
        console.error("Failed to load admin dashboard:", err);
    }
});

// --- API Helpers ---

async function loadUsers(page = 1) {
    State.currentPage.users = page;
    const resp = await API.get(`/api/v1/admin/users?page=${page}&per_page=${State.pageSize}`);
    if (resp.ok) UI.renderUsersTable(await resp.json());
}

async function loadLogs(page = 1) {
    State.currentPage.logs = page;
    const resp = await API.get(`/api/v1/admin/logs?page=${page}&per_page=${State.pageSize}`);
    if (resp.ok) UI.renderLogsTable(await resp.json());
}

async function loadSettings() {
    const resp = await API.get("/api/v1/admin/settings");
    if (resp.ok) UI.populateSettingsForm(await resp.json());
}

async function checkLockdownStatus() {
    // See if the server is currently blocking non-admin traffic
    try {
        await API.get("/api/v1/health");
        const testResp = await API.get("/api/v1/admin/users?page=1");
        // 503 means the lockdown middleware is active
        UI.updateLockdownButton(testResp.status === 503);
    } catch (e) { /* ignore */ }
}

// --- UI Rendering ---
const UI = {
    renderUsersTable(data) {
        const tbody = document.getElementById("users-tbody");
        tbody.innerHTML = data.users.map(u => {
            const statusClass = u.is_active ? "status-active" : "status-inactive";
            const statusText = u.is_active ? "Active" : "Disabled";
            
            return `
                <tr>
                    <td>${escapeHtml(u.username)}</td>
                    <td>${escapeHtml(u.display_name)}</td>
                    <td>${escapeHtml(u.role)}</td>
                    <td class="${statusClass}">${statusText}</td>
                    <td>${new Date(u.created_at).toLocaleDateString()}</td>
                    <td>
                        <button class="table-btn" onclick="toggleUserStatus('${u.id}', ${u.is_active})">
                            ${u.is_active ? 'Disable' : 'Enable'}
                        </button>
                        <button class="table-btn danger" onclick="deleteUser('${u.id}', '${escapeAttr(u.username)}')">Delete</button>
                    </td>
                </tr>
            `;
        }).join("");

        this.renderPagination("users", data);
    },

    renderLogsTable(data) {
        const tbody = document.getElementById("logs-tbody");
        tbody.innerHTML = data.logs.map(log => {
            const details = log.details ? JSON.stringify(log.details) : "-";
            return `
                <tr>
                    <td>${new Date(log.created_at).toLocaleString()}</td>
                    <td>${escapeHtml(log.action)}</td>
                    <td>${escapeHtml(log.target_type || "-")}</td>
                    <td class="log-details" title="${escapeAttr(details)}">${escapeHtml(details)}</td>
                </tr>
            `;
        }).join("");

        this.renderPagination("logs", data);
    },

    renderPagination(type, data) {
        const container = document.getElementById(`${type}-pagination`);
        const totalPages = Math.ceil(data.total / data.per_page);
        const page = data.page;
        const loader = type === 'users' ? 'loadUsers' : 'loadLogs';

        container.innerHTML = `
            <button ${page <= 1 ? 'disabled' : ''} onclick="${loader}(${page - 1})">Prev</button>
            <span class="page-info">Page ${page} of ${totalPages}</span>
            <button ${page >= totalPages ? 'disabled' : ''} onclick="${loader}(${page + 1})">Next</button>
        `;
    },

    populateSettingsForm(data) {
        document.getElementById("max-upload-size").value = data.max_upload_size_mb;
        document.getElementById("allowed-extensions").value = data.allowed_extensions.join(", ");
    },

    updateLockdownButton(isActive) {
        const btn = document.getElementById("lockdown-btn");
        if (isActive) {
            btn.textContent = "Deactivate Lockdown";
            btn.classList.add("active");
        } else {
            btn.textContent = "Activate Lockdown";
            btn.classList.remove("active");
        }
    },

    showMessage(elementId, text, type) {
        const el = document.getElementById(elementId);
        el.textContent = text;
        el.className = `status-msg ${type}`;
        el.style.display = "block";
        setTimeout(() => el.style.display = "none", 5000);
    }
};

// --- Form and Button Handlers ---

async function createUser(e) {
    e.preventDefault();
    const form = e.target;
    const body = {
        username: form["new-username"].value.trim(),
        password: form["new-password"].value,
        display_name: form["new-display-name"].value.trim(),
        role: form["new-role"].value,
    };

    const resp = await API.post("/api/v1/admin/users", body);
    if (resp.ok) {
        UI.showMessage("create-user-msg", "User created!", "success");
        form.reset();
        loadUsers();
    } else {
        const data = await resp.json();
        UI.showMessage("create-user-msg", data.detail || "Failed to create user.", "error");
    }
}

async function toggleUserStatus(userId, currentStatus) {
    if ((await API.put(`/api/v1/admin/users/${userId}`, { is_active: !currentStatus })).ok) {
        loadUsers(State.currentPage.users);
    }
}

async function deleteUser(userId, username) {
    if (!confirm(`Delete user '${username}'?`)) return;
    if ((await API.delete(`/api/v1/admin/users/${userId}`)).ok) {
        loadUsers(State.currentPage.users);
    }
}

async function updateSettings(e) {
    e.preventDefault();
    const exts = document.getElementById("allowed-extensions").value
        .split(",").map(s => s.trim().toLowerCase()).filter(Boolean);
        
    const body = {
        max_upload_size_mb: parseInt(document.getElementById("max-upload-size").value),
        allowed_extensions: exts,
    };

    const resp = await API.post("/api/v1/admin/settings", body);
    if (resp.ok) {
        UI.showMessage("settings-msg", "Saved!", "success");
        loadSettings();
    } else {
        UI.showMessage("settings-msg", "Failed to save.", "error");
    }
}

async function toggleLockdown() {
    const btn = document.getElementById("lockdown-btn");
    const isActive = btn.classList.contains("active");
    const action = isActive ? "deactivate" : "activate";

    if (!confirm(`Switch to ${action} mode?`)) return;

    if ((await API.post("/api/v1/admin/lockdown", { active: !isActive })).ok) {
        await checkLockdownStatus();
    }
}

// --- Attach the listeners ---
function setupEventListeners() {
    // Tab switching
    document.querySelectorAll(".admin-tabs button").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".admin-tabs button").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            
            document.querySelectorAll(".admin-panel").forEach(p => p.classList.remove("active"));
            document.getElementById(`panel-${btn.dataset.panel}`).classList.add("active");
        });
    });

    // Form submits
    document.getElementById("create-user-form").addEventListener("submit", createUser);
    document.getElementById("settings-form").addEventListener("submit", updateSettings);
    document.getElementById("lockdown-btn").addEventListener("click", toggleLockdown);
    document.getElementById("logout-btn").addEventListener("click", () => API.logout());
}

// --- Utils ---
function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function escapeAttr(text) {
    if (!text) return "";
    return text.toString().replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/'/g, "&#39;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
}

// Global exports
window.loadUsers = loadUsers;
window.loadLogs = loadLogs;
window.toggleUserStatus = toggleUserStatus;
window.deleteUser = deleteUser;
