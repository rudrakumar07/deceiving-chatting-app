# The Daily Observer: Full System Documentation 🗞️

## 1. Project Essence
**The Daily Observer** is a high-security, dual-purpose web application. To the public, it appears as a modern newspaper platform. However, it contains a robust, real-time communication suite (Chat, File Sharing, Admin Dashboard) accessible only via a hidden "backdoor" keyword in the search interface.

---

## 2. Technology Stack

### Backend (The Powerhouse)
*   **FastAPI:** An asynchronous Python framework designed for high performance and speed.
*   **SQLAlchemy (Async):** A powerful Object-Relational Mapper (ORM) used to interact with PostgreSQL without writing raw SQL strings, preventing SQL injection.
*   **Redis:** A lightning-fast in-memory data store used for:
    *   Session management (token validation).
    *   Rate limiting (throttling requests).
    *   Security strike tracking (Auto-Lockdown logic).
*   **WebSockets:** For full-duplex, real-time message delivery between users.
*   **Bcrypt:** Industry-standard password hashing.

### Frontend (The Modern UI)
*   **Vanilla JavaScript (ES6+):** Refactored into a modular pattern (`State`, `UI`, `Logic`) to avoid the bloat of heavy frameworks while maintaining clean code.
*   **Vanilla CSS:** Uses CSS Variables (Custom Properties) for a live, persistable theme engine.
*   **Fetch API:** All network calls are centralized in a smart API client.

---

## 3. System Architecture

The application follows a **Strict Layered Architecture**:

1.  **Middleware Layer:** The outermost "Filter". Every request is inspected for attacks, rate-limited, and checked against the global Lockdown state before it ever reaches the application logic.
2.  **Route Layer:** The "Interface". Defines the URLs and handles request validation (via Pydantic). It delegates all actual work to the Service layer.
3.  **Service Layer:** The "Brain". This is where business logic lives (e.g., "Can these two users be friends?"). It is decoupled from HTTP concerns.
4.  **Model Layer:** The "Data". Defines the structure of the database tables.

---

## 4. File-by-File Breakdown

### Backend Core
*   **`main.py`**: The conductor. It initializes the app, registers all security middleware, and connects the routers.
*   **`deploy.py`**: The automation expert. It handles system package installation, database setup, and environment configuration.

### Backend Security (`/security`, `/middleware`)
*   **`security_monitor.py`**: The intruder detection system. It scans requests for SQLi/XSS patterns and response codes.
*   **`lockdown.py`**: The panic switch. If triggered, it blocks all access except the public news feed.
*   **`auth.py`**: Provides FastAPI dependencies to protect routes (e.g., `get_current_user`).
*   **`session.py`**: Manages session creation and destruction in Redis.
*   **`password.py`**: Simple wrapper for secure password hashing and verification.

### Backend Logic (`/routes`, `/services`, `/models`)
*   **`routes/auth.py`**: Endpoints for the challenge-response login flow.
*   **`services/auth_service.py`**: Logic for generating one-time nonces and validating credentials.
*   **`routes/messages.py`**: Handles chat history and secure file uploads.
*   **`services/message_service.py`**: Handles database storage/retrieval for chat logs.
*   **`models/user.py`**: The structure of a user (ID, username, hash, role).
*   **`websocket/handler.py`**: The real-time engine that routes messages to connected users.

### Frontend Logic (`/js`)
*   **`api.js`**: The single source of truth for network calls. Automatically handles tokens and session expiration.
*   **`chat.js`**: Managed state for the chat UI. Handles WebSocket events and background polling.
*   **`admin.js`**: The control center logic. Manages user lists, audit logs, and live settings.
*   **`theme.js`**: The appearance manager. Handles theme switching and persistence.
*   **`newspaper.js`**: The public-facing logic. Loads news and watches for the "backdoor" keyword.

---

## 5. File Connectivity Map

### How the Frontend connects to the Backend:
*   **`api.js`** is the primary bridge. It sends requests to the **Routes** defined in the backend.
*   **`chat.js`** establishes a persistent connection to **`websocket/handler.py`**.

### How the Backend files connect to each other:
1.  **`main.py`** imports all **Routes** and **Middleware**.
2.  **Routes** (e.g., `friends.py`) import **Services** (e.g., `friend_service.py`).
3.  **Services** import **Models** (e.g., `User`, `Friendship`) to perform database operations.
4.  **Services** also import **`config/settings.py`** for limits and thresholds.
5.  **Middleware** and **Services** use **`config/redis.py`** to share real-time state.

### Dependency Flow Example (A user sends a message):
1.  `chat.js` (Frontend) sends JSON via WebSocket.
2.  `handler.py` (WebSocket Handler) validates the session via `security/session.py`.
3.  `handler.py` calls `message_service.py` to store the text.
4.  `message_service.py` uses `models/message.py` to write to PostgreSQL.
5.  `handler.py` uses `websocket/manager.py` to find the recipient's active connection and "push" the message.

---

## 6. Recent Security Hardening (Audit Fixes) 🛡️

We just finished a deep-dive security audit and tightened up several parts of the system to make it much more robust. Here’s the lowdown on what we improved:

*   **Fixed the "Admin" Default:** We realized having "admin/admin" as a default was a big no-no. We've updated the setup to use a unique placeholder that forces you to pick a real password.
*   **Locked Down File Uploads:** Admins can change what files are allowed, but we added a "sanity check" list. Now, even an admin can't accidentally allow dangerous files like `.html` or `.exe` that could be used for XSS or malware.
*   **Smarter Security Monitor:** Our "firewall" middleware used to only look at URL parameters. We've taught it to peek inside the request body too, so it can catch SQLi or XSS attempts hidden in JSON data.
*   **Closed the "Path Traversal" Gap:** We fixed a small bug in how we serve HTML pages. It now uses strict path resolution to make sure nobody can use `../` tricks to snoop around the server's files.
*   **Removed the "Secret" Backdoor:** The "truth" keyword in the search bar was a bit too obvious and a security risk. We've removed it to keep the entry points clean and standard.
*   **Double-Checked Admin Access:** While the backend was already blocking non-admins, we added a quick check on the frontend too. Now, if a regular user tries to sneak into the admin dashboard, the UI will politely (but firmly) kick them back to the chat page.

*Documentation complete. Prepared for maintenance and scaling.*
