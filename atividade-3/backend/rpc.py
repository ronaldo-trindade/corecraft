import os
import requests

RPC_USER = os.getenv("RPC_USER", "bitcoin")
RPC_PASSWORD = os.getenv("RPC_PASSWORD", "password")
RPC_HOST = os.getenv("RPC_HOST", "127.0.0.1")
RPC_PORT = os.getenv("RPC_PORT", "8332")

_node_url = f"http://{RPC_HOST}:{RPC_PORT}"


def _call(url: str, method: str, params: list | None = None):
    payload = {
        "jsonrpc": "1.0",
        "id": "bitcoincoders",
        "method": method,
        "params": params or [],
    }
    response = requests.post(
        url,
        json=payload,
        auth=(RPC_USER, RPC_PASSWORD),
        timeout=60,
    )
    response.raise_for_status()
    body = response.json()
    if body.get("error"):
        raise RuntimeError(f"RPC error: {body['error']}")
    return body["result"]


def node_rpc(method: str, params: list | None = None):
    """Chamadas globais do node (sem contexto de wallet)."""
    return _call(_node_url, method, params)


def wallet_rpc(wallet: str, method: str, params: list | None = None):
    """Chamadas específicas de uma wallet."""
    url = f"{_node_url}/wallet/{wallet}"
    return _call(url, method, params)
