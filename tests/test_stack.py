import json
import subprocess

import httpx

from conftest import API_URL


async def test_two_api_instances_receive_traffic():
    seen = set()
    async with httpx.AsyncClient(base_url=API_URL) as c:
        for _ in range(20):
            r = await c.get("/health")
            seen.add(r.json()["instance"])
    assert seen == {"api1", "api2"}


def test_postgres_only_on_data_network():
    out = subprocess.run(
        ["docker", "inspect", "dkhp-postgres-1", "--format", "{{json .NetworkSettings.Networks}}"],
        capture_output=True, text=True, check=True,
    ).stdout
    assert set(json.loads(out)) == {"dkhp_data"}
