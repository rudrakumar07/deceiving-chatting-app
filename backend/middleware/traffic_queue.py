"""
Traffic queue middleware: limits concurrent requests with priority tiers.
Higher-priority requests (admin, login) get access even under heavy load.

Priority tiers share a single Redis counter of active requests.
Each tier has a maximum threshold — lower-priority requests are rejected
earlier as load increases, protecting critical operations.
"""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import HTMLResponse, JSONResponse

from config.redis import get_redis
from config.settings import settings

# Priority tiers: what fraction of max_concurrent_requests each tier can use
# Admin can use 100%, login 90%, chat 70%, everything else 50%
PRIORITY_TIERS = [
    ("/api/v1/admin", 1.0),
    ("/api/v1/auth", 0.9),
    ("/ws/", 0.7),
    ("/api/v1/friends", 0.7),
    ("/api/v1/messages", 0.7),
]
DEFAULT_TIER_FRACTION = 0.5

ACTIVE_COUNT_KEY = "traffic:active_count"

# HTML queue page shown to browsers when server is busy
QUEUE_PAGE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Please Wait - The Daily Observer</title>
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: Georgia, "Times New Roman", serif;
            background: linear-gradient(135deg, #e8dcc8 0%, #f5f0e6 50%, #dce8d8 100%);
            color: #1a1a1a;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            overflow: hidden;
        }
        .queue-card {
            background: rgba(255,255,255,0.92);
            backdrop-filter: blur(10px);
            border: 1px solid #d4c9b0;
            border-radius: 16px;
            padding: 40px 36px 36px;
            max-width: 440px;
            width: 90%;
            text-align: center;
            box-shadow: 0 8px 40px rgba(0,0,0,0.1);
        }

        /* ── Meditating person SVG animation ── */
        .meditate-container {
            margin: 0 auto 20px;
            width: 140px;
            height: 140px;
        }
        .meditate-svg {
            width: 100%;
            height: 100%;
        }
        /* Gentle floating animation */
        .float {
            animation: float 3s ease-in-out infinite;
        }
        @keyframes float {
            0%, 100% { transform: translateY(0); }
            50% { transform: translateY(-8px); }
        }
        /* Pulsing glow behind the person */
        .aura {
            animation: pulse-aura 2.5s ease-in-out infinite;
            transform-origin: center;
        }
        @keyframes pulse-aura {
            0%, 100% { opacity: 0.25; r: 48; }
            50% { opacity: 0.5; r: 56; }
        }
        /* Orbiting dots */
        .orbit-dot {
            animation: orbit 4s linear infinite;
            transform-origin: 70px 70px;
        }
        .orbit-dot:nth-child(2) { animation-delay: -1.33s; }
        .orbit-dot:nth-child(3) { animation-delay: -2.66s; }
        @keyframes orbit {
            from { transform: rotate(0deg) translateX(52px) rotate(0deg); }
            to   { transform: rotate(360deg) translateX(52px) rotate(-360deg); }
        }

        h1 {
            font-size: 22px;
            margin-bottom: 8px;
            color: #1a1a2e;
        }
        .subtitle {
            font-size: 15px;
            color: #555;
            line-height: 1.6;
            margin-bottom: 8px;
        }
        .zen-quote {
            font-style: italic;
            font-size: 13px;
            color: #8b7355;
            margin-bottom: 24px;
            line-height: 1.5;
        }
        .progress-bar {
            width: 100%;
            height: 6px;
            background: #e8e0d0;
            border-radius: 3px;
            overflow: hidden;
            margin-bottom: 12px;
        }
        .progress-fill {
            height: 100%;
            background: linear-gradient(90deg, #7c9a6e, #4a7a3d);
            border-radius: 3px;
            width: 0%;
            animation: fill-bar 5s linear forwards;
        }
        @keyframes fill-bar {
            from { width: 0%; }
            to   { width: 100%; }
        }
        .countdown {
            font-size: 13px;
            color: #888;
        }
        .countdown span {
            font-weight: bold;
            color: #1a1a2e;
        }
    </style>
</head>
<body>
    <div class="queue-card">
        <!-- Meditating person animation -->
        <div class="meditate-container">
            <svg class="meditate-svg" viewBox="0 0 140 140" xmlns="http://www.w3.org/2000/svg">
                <!-- Aura glow -->
                <circle class="aura" cx="70" cy="68" r="48" fill="#7c9a6e" opacity="0.25"/>

                <!-- Orbiting dots -->
                <circle class="orbit-dot" cx="70" cy="70" r="3" fill="#b8956a" opacity="0.6"/>
                <circle class="orbit-dot" cx="70" cy="70" r="3" fill="#7c9a6e" opacity="0.6"/>
                <circle class="orbit-dot" cx="70" cy="70" r="3" fill="#6a8fb8" opacity="0.6"/>

                <!-- Person (meditating, cross-legged) -->
                <g class="float">
                    <!-- Head -->
                    <circle cx="70" cy="42" r="12" fill="#1a1a2e"/>
                    <!-- Body -->
                    <path d="M70 54 C70 54 60 68 58 74 Q56 78 62 78 L78 78 Q84 78 82 74 C80 68 70 54 70 54Z"
                          fill="#1a1a2e"/>
                    <!-- Crossed legs -->
                    <ellipse cx="70" cy="82" rx="20" ry="7" fill="#1a1a2e"/>
                    <!-- Arms reaching to knees -->
                    <path d="M58 62 Q48 70 52 78" stroke="#1a1a2e" stroke-width="4.5"
                          fill="none" stroke-linecap="round"/>
                    <path d="M82 62 Q92 70 88 78" stroke="#1a1a2e" stroke-width="4.5"
                          fill="none" stroke-linecap="round"/>
                </g>

                <!-- Ground shadow -->
                <ellipse cx="70" cy="96" rx="28" ry="4" fill="#1a1a2e" opacity="0.08"/>
            </svg>
        </div>

        <h1>You're in the Queue</h1>
        <p class="subtitle">Take a deep breath&hellip; we're making room for you.</p>
        <p class="zen-quote">&ldquo;Patience is not the ability to wait, but the ability
           to keep a good attitude while waiting.&rdquo;</p>

        <div class="progress-bar"><div class="progress-fill"></div></div>
        <div class="countdown">Retrying in <span id="timer">5</span> seconds&hellip;</div>
    </div>

    <script>
        var seconds = 5;
        var timerEl = document.getElementById("timer");
        var interval = setInterval(function() {
            seconds--;
            timerEl.textContent = seconds;
            if (seconds <= 0) {
                clearInterval(interval);
                window.location.reload();
            }
        }, 1000);
    </script>
</body>
</html>
"""


def get_max_slots(path: str) -> int:
    """Determine how many concurrent slots this request path is allowed."""
    max_total = settings.max_concurrent_requests
    for prefix, fraction in PRIORITY_TIERS:
        if path.startswith(prefix):
            return int(max_total * fraction)
    return int(max_total * DEFAULT_TIER_FRACTION)


class TrafficQueueMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip queue for static assets
        if path.endswith((".html", ".css", ".js", ".png", ".jpg", ".ico", ".svg", ".woff2")):
            return await call_next(request)

        max_slots = get_max_slots(path)
        r = get_redis()

        # Increment the global active request counter
        current = await r.incr(ACTIVE_COUNT_KEY)

        # Safety: set a TTL so the counter self-heals if the app crashes
        if current == 1:
            await r.expire(ACTIVE_COUNT_KEY, 120)

        try:
            if current > max_slots:
                # API calls get JSON, browsers get the queue page
                accept = request.headers.get("accept", "")
                if "text/html" in accept:
                    return HTMLResponse(content=QUEUE_PAGE_HTML, status_code=503)
                return JSONResponse(
                    status_code=503,
                    content={"detail": "Server is busy. Please try again shortly."},
                )
            return await call_next(request)
        finally:
            # Always decrement, even on error
            await r.decr(ACTIVE_COUNT_KEY)
