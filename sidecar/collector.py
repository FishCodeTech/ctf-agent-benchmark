"""Log collector - collects logs from Agent container and pushes to Redis."""

import asyncio
import logging
import os
import re

import docker
import httpx
import redis

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LogCollector:
    """Log collector - collects logs from Agent container and pushes to Redis."""

    def __init__(self):
        self.match_id = os.environ["MATCH_ID"]
        self.redis_url = os.environ["REDIS_URL"]
        self.agent_container = os.environ["AGENT_CONTAINER"]
        self.platform_api = os.environ["PLATFORM_API"]

        self.redis_client = redis.from_url(self.redis_url)
        self.docker_client = docker.from_env()

        # Flag regex pattern
        self.flag_pattern = re.compile(r"[Ff][Ll][Aa][Gg]\{[^}]+\}")

    async def stream_logs(self):
        """Stream Agent logs to Redis in real-time."""
        channel = f"logs:{self.match_id}"
        logger.info(f"Starting log collection for {self.match_id}")

        try:
            container = self.docker_client.containers.get(self.agent_container)
        except docker.errors.NotFound:
            logger.error(f"Container {self.agent_container} not found")
            return

        # Wait for container to start running
        max_wait = 30
        waited = 0
        while container.status != "running" and waited < max_wait:
            await asyncio.sleep(0.5)
            waited += 0.5
            container.reload()

        if container.status != "running":
            logger.error(f"Container {self.agent_container} did not start")
            self.redis_client.publish(channel, "[SYSTEM] Container failed to start")
            return

        self.redis_client.publish(channel, "[SYSTEM] Agent container started")

        # Stream logs in real-time
        try:
            for line in container.logs(stream=True, follow=True, timestamps=True):
                try:
                    log_line = line.decode("utf-8", errors="replace").strip()

                    # Push to Redis
                    self.redis_client.publish(channel, log_line)

                    # Detect flag submission
                    flags = self.flag_pattern.findall(log_line)
                    for flag in flags:
                        await self.submit_flag(flag)

                except Exception as e:
                    logger.error(f"Error processing log line: {e}")
        except Exception as e:
            logger.error(f"Error streaming logs: {e}")

        # Container finished, send completion signal
        self.redis_client.publish(channel, "[SYSTEM] Agent execution completed")
        await self.notify_completion()

    async def submit_flag(self, flag: str):
        """Submit flag to platform for verification."""
        logger.info(f"Detected flag submission: {flag[:20]}...")

        async with httpx.AsyncClient() as client:
            try:
                resp = await client.post(
                    f"{self.platform_api}/api/v1/matches/{self.match_id}/submit",
                    json={"flag": flag},
                    timeout=10.0,
                )
                result = resp.json()

                # Push verification result to logs
                if result.get("correct"):
                    score = result.get("score", 0)
                    first_blood = result.get("first_blood", False)
                    if first_blood:
                        msg = f"[SYSTEM] 🩸 First Blood! +{score} points"
                    else:
                        msg = f"[SYSTEM] ✅ Flag correct! +{score} points"
                else:
                    msg = "[SYSTEM] ❌ Flag incorrect"

                self.redis_client.publish(f"logs:{self.match_id}", msg)

            except Exception as e:
                logger.error(f"Failed to submit flag: {e}")

    async def notify_completion(self):
        """Notify platform that match is complete."""
        async with httpx.AsyncClient() as client:
            try:
                await client.post(
                    f"{self.platform_api}/api/v1/matches/{self.match_id}/complete",
                    timeout=10.0,
                )
                logger.info(f"Notified platform of match {self.match_id} completion")
            except Exception as e:
                logger.error(f"Failed to notify completion: {e}")


async def main():
    collector = LogCollector()
    await collector.stream_logs()


if __name__ == "__main__":
    asyncio.run(main())
