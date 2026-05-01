import os
import requests

RPC_USER = os.getenv("RPC_USER", "bitcoin")
RPC_PASSWORD = os.getenv("RPC_PASSWORD", "password")
RPC_HOST = os.getenv("RPC_HOST", "127.0.0.1")
RPC_PORT = os.getenv("RPC_PORT", "8332")

_url = f"http://{RPC_HOST}:{RPC_PORT}"


def rpc_call(method: str, params: list | None = None):
    payload = {
        "jsonrpc": "1.0",
        "id": "bitcoincoders",
        "method": method,
        "params": params or [],
    }
    response = requests.post(
        _url,
        json=payload,
        auth=(RPC_USER, RPC_PASSWORD),
        timeout=60,
    )
    response.raise_for_status()
    body = response.json()
    if body.get("error"):
        raise RuntimeError(f"RPC error: {body['error']}")
    return body["result"]
