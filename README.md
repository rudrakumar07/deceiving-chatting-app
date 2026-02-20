# The Daily Observer 🗞️

A modern, secure newspaper platform with a "hidden" integrated chat system. Built for speed, security, and ease of maintenance.

## 🚀 Overview

The Daily Observer looks like a standard news site at first glance. However, it contains a robust, real-time communication portal hidden behind a "backdoor" search keyword. 

### Key Features
- **Dynamic Newspaper:** Public-facing news grid with categories and featured stories.
- **Secret Chat System:** Real-time messaging powered by WebSockets.
- **File & Photo Sharing:** Securely send images and documents through chat.
- **Friend System:** Search for users, send/accept/reject friend requests.
- **Admin Dashboard:** Full user management, audit logs, and live system settings.
- **Theme Engine:** Multiple UI themes (Light, Dark, Sepia, Midnight) that persist across sessions.
- **Auto-Lockdown:** Intelligent security monitor that freezes the app during detected attacks.

---

## 🛠️ Tech Stack

### Backend
- **FastAPI (Python):** High-performance asynchronous API framework.
- **SQLAlchemy:** Async ORM for PostgreSQL.
- **Redis:** Used for session storage, rate limiting, and real-time state.
- **WebSockets:** For low-latency chat delivery.

### Frontend
- **Vanilla JS (ES6+):** Modular, refactored state management (no heavy frameworks needed).
- **Vanilla CSS:** Custom properties used for the dynamic theme engine.
- **Modern UI:** Clean, responsive design suitable for desktop and mobile.

---

## 🔒 Security Hardening

This app was built with a "Security First" mindset:
1. **Challenge-Response Login:** Nonce-based authentication to prevent replay attacks.
2. **Auto-Lockdown Middleware:** Automatically detects SQLi, XSS, and brute-force patterns. When triggered, the system blocks all access except for the public news feed.
3. **Secure Uploads:** Files are stored with non-executable permissions (`0o644`) and strict extension allowlists.
4. **Rate Limiting:** Global and per-IP throttles on sensitive actions (login, friend requests).
5. **No-Leak Sessions:** Tokens are kept in `sessionStorage` and RAM, never exposed in URLs.

---

## 🛠️ Deployment & Management

The project includes a robust `deploy.py` script to automate environment setup, database configuration, and server management.

### Commands

| Option | Description |
| :--- | :--- |
| `--run` | **Standard Setup.** Performs full environment setup (venv, dependencies, .env, DB migrations) and launches the server immediately. |
| `--just-run`, `-j` | **Fast Start.** Skips all setup checks and launches the server. Requires an existing environment and configuration. |
| `--defaults` | **CI/Non-interactive.** Sets up the environment using default values without prompting for user input. |
| `--status` | **Health Check.** Verifies the status of required services (PostgreSQL, Redis) and the Python environment. |
| `--clean` | **Reset.** Wipes the local virtual environment and configuration files. Optionally offers to drop the database. |
| `-h`, `--help` | Shows the help message with all available options. |

### First Time Setup
```bash
sudo python3 deploy.py --run
```
Follow the prompts to configure your database and create the initial admin account.

### Quick Launch
```bash
sudo python3 deploy.py --just-run
```

---

## 📖 How to Use

1. **The Front Page:** Browse news articles as a public guest.
2. **The Backdoor:** Type the secret keyword **"truth"** into the search bar and press Enter. You will be redirected to the secure login portal.
3. **Admin Access:** Use the admin credentials created during setup to access the `/admin.html` dashboard.
4. **Chatting:** Once logged in, search for users in the sidebar to build your friend list and start chatting.

---

## 👨‍💻 Maintenance

The code is heavily documented for easy onboarding:
- **`backend/`**: Routes handle HTTP, Services handle business logic, and Middleware handles security.
- **`frontend/js/`**: Organized into `State`, `UI`, and `Logic` modules.
- **`api.js`**: Centralized client that handles all tokens and error logging automatically.

---
*Happy coding!*
