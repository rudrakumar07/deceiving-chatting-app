"""
WebSocket connection manager.
Tracks active connections in memory (dict of user_id → WebSocket).
"""

from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        # user_id -> WebSocket instance
        self.active_connections: dict[str, WebSocket] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        """
        Accept a WebSocket connection and register it.
        If the user already has a connection, close the old one
        (enforces single-connection-per-user).
        """
        await websocket.accept()

        old_ws = self.active_connections.get(user_id)
        if old_ws:
            try:
                await old_ws.close(code=4002, reason="Connected from another location")
            except Exception:
                pass  # Old connection may already be dead

        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: str):
        """Remove a user's connection from the registry."""
        self.active_connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict) -> bool:
        """
        Send a JSON message to a specific user.
        Returns True if delivered, False if user is offline.
        """
        ws = self.active_connections.get(user_id)
        if ws:
            try:
                await ws.send_json(message)
                return True
            except Exception:
                # Connection might have died without a clean close
                self.disconnect(user_id)
                return False
        return False

    def is_online(self, user_id: str) -> bool:
        """Check if a user currently has an active WebSocket connection."""
        return user_id in self.active_connections


# Global instance shared across the application
manager = ConnectionManager()
