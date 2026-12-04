"""Exercises an installed `extralt` without the test dependencies; run by check_package.py."""

from __future__ import annotations

import asyncio
import importlib.metadata
import importlib.resources

import httpx

import extralt
from extralt import AsyncExtralt, Extralt, NotFoundError


def respond(request: httpx.Request) -> httpx.Response:
    if request.method == "GET" and request.url.path == "/v1/stores":
        if request.url.params.get("cursor") == "page-2":
            return httpx.Response(200, json={"data": [{"id": "b.com-US"}], "next_cursor": None})
        return httpx.Response(200, json={"data": [{"id": "a.com-US"}], "next_cursor": "page-2"})
    return httpx.Response(
        404, json={"error": {"code": "not_found", "message": "Not found", "request_id": "req_1"}}
    )


def check_sync() -> None:
    client = Extralt(api_key="k", http_client=httpx.Client(transport=httpx.MockTransport(respond)))
    assert [store.id for store in client.stores.list()] == ["a.com-US", "b.com-US"]
    try:
        client.stores.get("missing.com-US")
    except NotFoundError as error:
        request_id = error.request_id
    else:
        raise AssertionError("a 404 must raise NotFoundError")
    assert request_id == "req_1"


async def check_async() -> None:
    transport = httpx.MockTransport(respond)
    async with AsyncExtralt(api_key="k", http_client=httpx.AsyncClient(transport=transport)) as c:
        assert [store.id async for store in c.stores.list()] == ["a.com-US", "b.com-US"]


def main() -> None:
    assert extralt.__version__ == importlib.metadata.version("extralt")
    assert importlib.resources.files("extralt").joinpath("py.typed").is_file()
    check_sync()
    asyncio.run(check_async())
    pydantic = importlib.metadata.version("pydantic")
    print(f"extralt {extralt.__version__} works with pydantic {pydantic}")


if __name__ == "__main__":
    main()
