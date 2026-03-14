"""WebSocket log streaming service."""

import logging

import redis.asyncio as redis
from fastapi import WebSocket, WebSocketDisconnect

from app.core.config import settings

logger = logging.getLogger(__name__)


class LogStreamer:
    """WebSocket log streaming service."""

    def __init__(self):
        self.redis_url = settings.REDIS_URL

    async def stream_to_client(self, websocket: WebSocket, match_id: str) -> None:
        """Stream logs from Redis to WebSocket client."""
        await websocket.accept()

        client = await redis.from_url(self.redis_url)
        pubsub = client.pubsub()
        channel = f"logs:{match_id}"

        await pubsub.subscribe(channel)
        logger.info(f"Client subscribed to {channel}")

        try:
            async for message in pubsub.listen():
                if message["type"] == "message":
                    log_data = message["data"]
                    if isinstance(log_data, bytes):
                        log_data = log_data.decode("utf-8", errors="replace")

                    await websocket.send_json(
                        {
                            "type": "log",
                            "data": log_data,
                            "match_id": match_id,
                        }
                    )

        except WebSocketDisconnect:
            logger.info(f"Client disconnected from {channel}")
        except Exception as e:
            logger.error(f"Error streaming logs: {e}")
        finally:
            await pubsub.unsubscribe(channel)
            await client.aclose()


log_streamer = LogStreamer()


def get_log_streamer() -> LogStreamer:
    """Get the global log streamer instance."""
    return log_streamer
