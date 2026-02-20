/**
 * Senior Dev Note:
 * Simple client-side theme manager. 
 * Persists choice via localStorage to avoid FOUC (Flash of Unstyled Content).
 */

const ThemeManager = {
    themes: {
        light: {
            "--bg-primary": "#ffffff", "--bg-secondary": "#f5f5f5", "--bg-card": "#ffffff",
            "--text-primary": "#1a1a1a", "--text-secondary": "#555555",
            "--accent": "#1a1a2e", "--accent-hover": "#16213e",
            "--border": "#dddddd", "--shadow": "rgba(0,0,0,0.1)",
            "--input-bg": "#ffffff", "--danger": "#dc3545", "--success": "#28a745",
        },
        dark: {
            "--bg-primary": "#1a1a2e", "--bg-secondary": "#16213e", "--bg-card": "#0f3460",
            "--text-primary": "#e0e0e0", "--text-secondary": "#a0a0a0",
            "--accent": "#e94560", "--accent-hover": "#c73e54",
            "--border": "#2a2a4a", "--shadow": "rgba(0,0,0,0.3)",
            "--input-bg": "#16213e", "--danger": "#e94560", "--success": "#4ecca3",
        },
        sepia: {
            "--bg-primary": "#f4ecd8", "--bg-secondary": "#e8dcc8", "--bg-card": "#f4ecd8",
            "--text-primary": "#5c4033", "--text-secondary": "#7a6652",
            "--accent": "#8b4513", "--accent-hover": "#6b3410",
            "--border": "#c4b49a", "--shadow": "rgba(92,64,51,0.1)",
            "--input-bg": "#f4ecd8", "--danger": "#a0522d", "--success": "#6b8e23",
        },
        midnight: {
            "--bg-primary": "#0d1117", "--bg-secondary": "#161b22", "--bg-card": "#21262d",
            "--text-primary": "#c9d1d9", "--text-secondary": "#8b949e",
            "--accent": "#58a6ff", "--accent-hover": "#4090e0",
            "--border": "#30363d", "--shadow": "rgba(0,0,0,0.4)",
            "--input-bg": "#0d1117", "--danger": "#f85149", "--success": "#3fb950",
        },
    },

    icons: { light: "☀️", dark: "🌙", sepia: "📜", midnight: "⭐" },

    init() {
        const saved = localStorage.getItem("user_theme") || "light";
        this.apply(saved);
        this.renderSwitcher();
    },

    apply(name) {
        const theme = this.themes[name];
        if (!theme) return;

        localStorage.setItem("user_theme", name);
        Object.entries(theme).forEach(([k, v]) => 
            document.documentElement.style.setProperty(k, v)
        );

        // Update active states
        document.querySelectorAll(".theme-btn").forEach(btn => 
            btn.classList.toggle("active", btn.dataset.theme === name)
        );
    },

    renderSwitcher() {
        const box = document.createElement("div");
        box.className = "theme-box";
        box.innerHTML = `
            <div class="theme-box-title">Theme</div>
            <div class="theme-options">
                ${Object.keys(this.themes).map(name => `
                    <button class="theme-btn" data-theme="${name}" title="${name}">
                        ${this.icons[name] || "🎨"}
                    </button>
                `).join("")}
            </div>
        `;

        box.querySelectorAll(".theme-btn").forEach(btn => 
            btn.onclick = () => this.apply(btn.dataset.theme)
        );

        document.body.appendChild(box);
    }
};

document.addEventListener("DOMContentLoaded", () => ThemeManager.init());
