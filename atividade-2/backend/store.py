import time
from collections import deque

MAX_BLOCKS = 50
MAX_TXS = 500

blocks: deque = deque(maxlen=MAX_BLOCKS)
txs: deque = deque(maxlen=MAX_TXS)

_total_tx_count: int = 0
_start_time: float | None = None
_last_event_time: float | None = None


def record_block(block_hash: str) -> None:
    global _last_event_time, _start_time
    ts = time.time()
    if _start_time is None:
        _start_time = ts
    _last_event_time = ts
    blocks.append({"hash": block_hash, "ts": int(ts)})


def record_tx(txid: str) -> None:
    global _total_tx_count, _last_event_time, _start_time
    ts = time.time()
    if _start_time is None:
        _start_time = ts
    _last_event_time = ts
    _total_tx_count += 1
    txs.append({"txid": txid, "ts": int(ts)})


def get_summary() -> dict:
    elapsed = (time.time() - _start_time) if _start_time else 0
    tx_per_second = round(_total_tx_count / elapsed, 2) if elapsed > 0 else 0.0
    return {
        "blocks_observed": len(blocks),
        "tx_observed": _total_tx_count,
        "last_event_time": int(_last_event_time) if _last_event_time else None,
        "tx_per_second": tx_per_second,
    }


def get_latest(n_blocks: int = 10, n_txs: int = 20) -> dict:
    return {
        "blocks": list(blocks)[-n_blocks:],
        "txs": list(txs)[-n_txs:],
    }


def get_last_block_hash() -> str | None:
    return blocks[-1]["hash"] if blocks else None
