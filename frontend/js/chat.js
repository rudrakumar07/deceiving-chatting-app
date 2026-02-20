/**
 * This is the heart of the chat. 
 * We use WebSockets for real-time messages and a backup background 
 * polling loop to keep the friend list synced.
 */

// --- Global state for this tab ---
const State = {
    userId: null,
    username: null,
    currentFriend: null, // Who are we talking to right now?
    friendsList: [],
    ws: null,
    heartbeatInterval: null,
    autoRefreshInterval: null,
    refreshCycle: 0
};

// --- Check if we're even allowed to be here ---
(function checkSession() {
    if (!sessionStorage.getItem("sessionToken")) {
        // No token? No chat.
        window.location.href = "index.html";
    }
})();

/**
 * Fire things up when the page is ready.
 */
document.addEventListener("DOMContentLoaded", async () => {
    try {
        // 1. Figure out who we are
        await loadProfile();
        // 2. Wire up buttons
        setupEventListeners();
        // 3. Load the initial data
        await Promise.all([loadFriends(), loadPending()]);
        // 4. Open the socket and start syncing
        ChatWS.connect();
        startAutoRefresh();
    } catch (err) {
        console.error("Chat failed to start:", err);
    }
});

async function loadProfile() {
    const resp = await API.get("/api/v1/users/me");
    if (!resp.ok) return API.logout();
    
    const data = await resp.json();
    State.userId = data.user_id;
    State.username = data.username;
}

// --- Real-time Message Handler ---
const ChatWS = {
    connect() {
        const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
        const token = sessionStorage.getItem("sessionToken");
        // Open the pipe
        State.ws = new WebSocket(`${protocol}//${window.location.host}/ws/chat?token=${token}`);

        State.ws.onopen = () => this.startHeartbeat();
        State.ws.onmessage = (e) => this.handleMessage(JSON.parse(e.data));
        State.ws.onclose = (e) => {
            this.stopHeartbeat();
            // If the server kicked us, log out
            if ([4001, 4003].includes(e.code)) API.logout();
        };
    },

    handleMessage(data) {
        switch (data.type) {
            case "new_message":
                UI.appendIncomingMessage(data);
                break;
            case "friend_request":
                loadPending(); // Someone wants to be friends!
                break;
            case "friend_accepted":
                loadFriends(); // They said yes!
                break;
        }
    },

    send(payload) {
        if (State.ws && State.ws.readyState === WebSocket.OPEN) {
            State.ws.send(JSON.stringify(payload));
        }
    },

    startHeartbeat() {
        // Send a ping every 30s so the connection doesn't time out
        State.heartbeatInterval = setInterval(() => this.send({ type: "ping" }), 30000);
    },

    stopHeartbeat() {
        clearInterval(State.heartbeatInterval);
    }
};

// --- Data Fetchers ---

async function loadFriends() {
    const resp = await API.get("/api/v1/friends");
    if (resp.ok) {
        State.friendsList = await resp.json();
        UI.renderFriends();
    }
}

async function loadPending() {
    const resp = await API.get("/api/v1/friends/pending");
    if (resp.ok) {
        const pending = await resp.json();
        UI.renderPending(pending);
    }
}

async function loadMessages(friendId) {
    const resp = await API.get(`/api/v1/messages/${friendId}?limit=50`);
    if (resp.ok) {
        const messages = await resp.json();
        // Server sends new->old, we want old->new for the bubbles
        UI.renderMessageHistory(messages.reverse());
    }
}

// --- UI Rendering ---
const UI = {
    renderFriends() {
        const container = document.getElementById("friends-list");
        if (State.friendsList.length === 0) {
            container.innerHTML = '<p class="empty-hint">No friends. Try searching!</p>';
            return;
        }

        container.innerHTML = State.friendsList.map(f => {
            const isActive = State.currentFriend?.user_id === f.user_id;
            return `
                <div class="friend-item ${isActive ? 'active' : ''}" 
                     onclick="selectFriend({user_id:'${f.user_id}', username:'${f.username}', display_name:'${escapeAttr(f.display_name)}'})">
                    <div>
                        <div class="friend-name">${escapeHtml(f.display_name)}</div>
                        <div class="friend-username">@${escapeHtml(f.username)}</div>
                    </div>
                </div>
            `;
        }).join("");
    },

    renderPending(pending) {
        const container = document.getElementById("pending-list");
        const badge = document.getElementById("pending-badge");
        
        // Update the little red dot
        badge.textContent = pending.length;
        badge.style.display = pending.length > 0 ? "inline-block" : "none";

        if (pending.length === 0) {
            container.innerHTML = '<p class="empty-hint">No pending requests.</p>';
            return;
        }

        container.innerHTML = pending.map(p => `
            <div class="pending-item">
                <div>
                    <div class="pending-name">${escapeHtml(p.display_name)}</div>
                    <div class="pending-username">@${escapeHtml(p.username)}</div>
                </div>
                <div>
                    <button class="action-btn accept" onclick="acceptRequest('${p.friendship_id}')">Accept</button>
                    <button class="action-btn reject" onclick="rejectRequest('${p.friendship_id}')">Reject</button>
                </div>
            </div>
        `).join("");
    },

    renderMessageHistory(messages) {
        const container = document.getElementById("messages");
        container.innerHTML = "";
        messages.forEach(msg => this.appendMessage(msg.sender_id, msg.content, msg.timestamp, msg.message_type, msg.file_url));
        this.scrollToBottom();
    },

    appendMessage(senderId, content, timestamp, type = "text", fileUrl = null) {
        const container = document.getElementById("messages");
        const isSent = senderId === State.userId;
        const div = document.createElement("div");
        div.className = `message-bubble ${isSent ? 'sent' : 'received'}`;

        let html = "";
        // Decide how to show this message
        if (type === "file" && fileUrl) {
            const isImage = /\.(jpg|jpeg|png|gif|webp)$/i.test(fileUrl);
            if (isImage) {
                html += `<div class="message-media"><img src="${escapeAttr(fileUrl)}" class="message-image" onclick="window.open('${escapeAttr(fileUrl)}')"></div>`;
            } else {
                html += `<div class="message-media"><a href="${escapeAttr(fileUrl)}" target="_blank" class="message-file-link">📁 ${escapeHtml(content)}</a></div>`;
            }
        } else {
            html += escapeHtml(content);
        }

        const time = new Date(timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
        html += `<div class="timestamp">${time}</div>`;
        
        div.innerHTML = html;
        container.appendChild(div);
    },

    appendIncomingMessage(data) {
        // Only show the message if we are actually chatting with that person right now
        if (State.currentFriend && data.from === State.currentFriend.user_id) {
            this.appendMessage(data.from, data.content, data.timestamp, data.message_type, data.file_url);
            this.scrollToBottom();
        }
    },

    scrollToBottom() {
        const container = document.getElementById("messages");
        container.scrollTop = container.scrollHeight;
    }
};

// --- Action Handlers ---

async function selectFriend(friend) {
    State.currentFriend = friend;
    UI.renderFriends();

    // Setup the header
    document.getElementById("chat-friend-name").textContent = friend.display_name;
    document.getElementById("chat-friend-status").textContent = `@${friend.username}`;
    
    // Switch the view
    document.getElementById("no-chat").style.display = "none";
    document.getElementById("chat-active").style.display = "flex";

    // Grab the history
    await loadMessages(friend.user_id);
    document.getElementById("message-input").focus();
}

async function acceptRequest(id) {
    if ((await API.post("/api/v1/friends/accept", { friendship_id: id })).ok) {
        await Promise.all([loadFriends(), loadPending()]);
    }
}

async function rejectRequest(id) {
    if ((await API.post("/api/v1/friends/reject", { friendship_id: id })).ok) {
        await loadPending();
    }
}

// --- Wire up the page ---
function setupEventListeners() {
    // Logout
    document.getElementById("logout-btn").addEventListener("click", () => API.logout());

    // Sending messages
    const input = document.getElementById("message-input");
    const sendMsg = () => {
        const content = input.value.trim();
        if (!content || !State.currentFriend) return;

        // Socket it over
        ChatWS.send({
            type: "send_message",
            to: State.currentFriend.user_id,
            content: content,
            message_type: "text"
        });

        // Show it immediately (optimistic UI)
        UI.appendMessage(State.userId, content, new Date().toISOString());
        UI.scrollToBottom();
        input.value = "";
    };

    input.addEventListener("keydown", (e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); sendMsg(); } });
    document.getElementById("send-btn").addEventListener("click", sendMsg);

    // Uploading files
    const fileInput = document.getElementById("file-input");
    document.getElementById("attach-btn").addEventListener("click", () => fileInput.click());
    
    fileInput.addEventListener("change", async () => {
        if (!fileInput.files.length || !State.currentFriend) return;
        
        const file = fileInput.files[0];
        const formData = new FormData();
        formData.append("file", file);

        try {
            // Upload to disk
            const resp = await API.post("/api/v1/messages/upload", formData);
            if (!resp.ok) {
                const err = await resp.json();
                throw new Error(err.detail || "Upload failed");
            }
            
            const data = await resp.json();
            // Tell the recipient about the new file
            ChatWS.send({
                type: "send_message",
                to: State.currentFriend.user_id,
                content: file.name,
                message_type: "file",
                file_url: data.url
            });

            UI.appendMessage(State.userId, file.name, new Date().toISOString(), "file", data.url);
            UI.scrollToBottom();
        } catch (e) {
            alert(e.message);
        } finally {
            fileInput.value = "";
        }
    });

    // Tab buttons in the sidebar
    document.querySelectorAll(".sidebar-tabs button").forEach(btn => {
        btn.addEventListener("click", () => {
            document.querySelectorAll(".sidebar-tabs button").forEach(b => b.classList.remove("active"));
            btn.classList.add("active");
            
            ["friends", "pending", "search"].forEach(tab => {
                const el = document.getElementById(`tab-${tab}`);
                if (el) el.style.display = btn.dataset.tab === tab ? "block" : "none";
            });
        });
    });

    // Searching for new friends
    let searchTimeout;
    document.getElementById("user-search-input").addEventListener("input", (e) => {
        clearTimeout(searchTimeout);
        const query = e.target.value.trim();
        if (query.length < 2) return document.getElementById("search-results").innerHTML = "";
        
        // Wait for them to finish typing
        searchTimeout = setTimeout(async () => {
            const resp = await API.get(`/api/v1/users/search?q=${encodeURIComponent(query)}`);
            if (resp.ok) renderSearchResults(await resp.json());
        }, 300);
    });
}

function renderSearchResults(users) {
    const container = document.getElementById("search-results");
    if (users.length === 0) {
        container.innerHTML = '<p class="empty-hint">Nobody found.</p>';
        return;
    }
    container.innerHTML = users.map(u => `
        <div class="search-result-item">
            <div>
                <div class="result-name">${escapeHtml(u.display_name)}</div>
                <div class="result-username">@${escapeHtml(u.username)}</div>
            </div>
            <button class="action-btn add" onclick="sendRequest('${u.id}', this)">Add</button>
        </div>
    `).join("");
}

async function sendRequest(userId, btn) {
    const resp = await API.post("/api/v1/friends/request", { user_id: userId });
    if (resp.ok) {
        btn.textContent = "Sent";
        btn.disabled = true;
    }
}

// --- Sync Loop ---

function startAutoRefresh() {
    State.autoRefreshInterval = setInterval(async () => {
        try {
            // Keep messages in sync if we miss a socket packet
            if (State.currentFriend) await silentSyncMessages(State.currentFriend.user_id);
            
            // Refresh friend lists every 6s
            State.refreshCycle++;
            if (State.refreshCycle % 2 === 0) {
                await loadFriends();
                await loadPending();
            }
        } catch (e) { /* background errors are fine */ }
    }, 3000);
}

async function silentSyncMessages(friendId) {
    const resp = await API.get(`/api/v1/messages/${friendId}?limit=50`);
    if (!resp.ok) return;
    const messages = (await resp.json()).reverse();
    
    const container = document.getElementById("messages");
    if (messages.length > container.children.length) {
        // We found new ones on the server!
        const newOnes = messages.slice(container.children.length);
        newOnes.forEach(m => UI.appendMessage(m.sender_id, m.content, m.timestamp, m.message_type, m.file_url));
        UI.scrollToBottom();
    }
}

// --- Utils ---

function escapeHtml(text) {
    const div = document.createElement("div");
    div.textContent = text;
    return div.innerHTML;
}

function escapeAttr(text) {
    if (!text) return "";
    return text.toString()
        .replace(/&/g, "&amp;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;");
}

// Global exports so HTML 'onclick' works
window.selectFriend = selectFriend;
window.acceptRequest = acceptRequest;
window.rejectRequest = rejectRequest;
window.sendRequest = sendRequest;
