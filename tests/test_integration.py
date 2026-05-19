import os
import subprocess
import time

import pytest
from httpx import AsyncClient


@pytest.mark.integration
@pytest.mark.skipif(
    os.getenv("RUN_AGENT_INTEGRATION") != "1",
    reason="Set RUN_AGENT_INTEGRATION=1 and ensure Docker is available to run integration tests.",
)
@pytest.mark.asyncio
async def test_full_agent_flow_against_docker_services():
    """Run the full backend flow against a Docker-backed Postgres + Redis test stack."""
    compose_file = os.path.join(os.path.dirname(__file__), "..", "docker-compose.yml")
    env = os.environ.copy()
    env["DB_URL"] = "postgresql+asyncpg://postgres:postgres@localhost:5432/ecommerce"
    env["REDIS_URL"] = "redis://localhost:6379"

    subprocess.run(
        ["docker", "compose", "-f", compose_file, "up", "-d", "db", "redis"],
        env=env,
        check=True,
    )
    time.sleep(8)

    try:
        async with AsyncClient(base_url="http://localhost:8000") as client:
            response = await client.post(
                "/solve", json={"problem": "Check shipment delay for order 1"}
            )
            assert response.status_code == 200
            payload = response.json()
            assert "agents_used" in payload
            assert isinstance(payload["agents_used"], list)
    finally:
        subprocess.run(
            ["docker", "compose", "-f", compose_file, "down"], env=env, check=True
        )
