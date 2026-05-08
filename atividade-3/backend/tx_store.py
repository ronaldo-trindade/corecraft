import json
import pathlib
import time

_STORE_FILE = pathlib.Path(__file__).parent / "data" / "tx_store.json"

# txid -> {"wallet": str, "sent_at": float}
_txs: dict[str, dict] = {}


def _load():
    global _txs
    try:
        _txs = json.loads(_STORE_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        _txs = {}


def _save():
    _STORE_FILE.parent.mkdir(exist_ok=True)
    _STORE_FILE.write_text(json.dumps(_txs))


def record(txid: str, wallet: str) -> None:
    _txs[txid] = {"wallet": wallet, "sent_at": time.time()}
    _save()


def get_wallet(txid: str) -> str | None:
    entry = _txs.get(txid)
    return entry["wallet"] if entry else None


def get_all() -> list[dict]:
    return [{"txid": txid, **data} for txid, data in reversed(list(_txs.items()))]


_load()
