"""
WebSocket Connection Manager
Manages all active WebSocket connections and broadcasts messages to them via Redis Pub/Sub.
"""

import asyncio
import json
from datetime import datetime, timezone

from fastapi import WebSocket
import redis.asyncio as aioredis
from config import settings


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []
        self._lock = asyncio.Lock()
        self.redis = aioredis.from_url(settings.REDIS_URL, decode_responses=True)
        self.pubsub = self.redis.pubsub()
        self.channel_name = "a2a_ws_broadcast"
        self._listener_task = None

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.append(websocket)

        if self._listener_task is None:
            await self.pubsub.subscribe(self.channel_name)
            self._listener_task = asyncio.create_task(self._listen())

        print(f"🔌 WebSocket connected. Total: {len(self.active_connections)}")

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)
        print(f"🔌 WebSocket disconnected. Total: {len(self.active_connections)}")

    async def _listen(self):
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    payload = message["data"]
                    dead = []
                    async with self._lock:
                        connections = list(self.active_connections)

                    for ws in connections:
                        try:
                            await ws.send_text(payload)
                        except Exception:
                            dead.append(ws)

                    # Clean up dead connections
                    if dead:
                        async with self._lock:
                            for ws in dead:
                                if ws in self.active_connections:
                                    self.active_connections.remove(ws)
        except Exception as e:
            print(f"⚠️ Redis PubSub listener error: {e}")

    async def broadcast(self, message: dict):
        """Publish a JSON message to Redis channel."""
        if not message.get("timestamp"):
            message["timestamp"] = datetime.now(timezone.utc).isoformat()

        payload = json.dumps(message)
        await self.redis.publish(self.channel_name, payload)

    async def broadcast_agent(
        self, agent: str, message: str, msg_type: str = "log", extra: dict | None = None
    ):
        """Convenience method to broadcast an agent message."""
        payload = {
            "agent": agent,
            "type": msg_type,
            "message": message,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        if extra:
            payload.update(extra)
        await self.broadcast(payload)


# Singleton instance
manager = ConnectionManager()
