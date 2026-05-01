import os
import pathlib
from flask import Flask, jsonify, send_from_directory
from rpc import rpc_call
import store
import zmq_listener

app = Flask(__name__)

FRONTEND_DIR = pathlib.Path(__file__).parent.parent / "frontend"

FEE_LOW_MAX = int(os.getenv("FEE_LOW_MAX", "10"))
FEE_HIGH_MIN = int(os.getenv("FEE_HIGH_MIN", "50"))


# --- Frontend ---

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# --- API: Atividade 1 ---

@app.route("/api/mempool/summary")
def mempool_summary():
    try:
        mempool_info = rpc_call("getmempoolinfo")
        raw_mempool = rpc_call("getrawmempool", [True])
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    fee_rates = []
    for tx in raw_mempool.values():
        vsize = tx.get("vsize") or 1
        base_fee_btc = tx.get("fees", {}).get("base", 0)
        fee_rates.append((base_fee_btc * 1e8) / vsize)

    if not fee_rates:
        return jsonify({
            "tx_count": 0, "total_vsize": 0,
            "avg_fee_rate": 0.0, "min_fee_rate": 0.0, "max_fee_rate": 0.0,
            "fee_distribution": {"low": 0, "medium": 0, "high": 0},
        })

    low = sum(1 for r in fee_rates if r < FEE_LOW_MAX)
    high = sum(1 for r in fee_rates if r >= FEE_HIGH_MIN)
    medium = len(fee_rates) - low - high

    return jsonify({
        "tx_count": mempool_info["size"],
        "total_vsize": mempool_info["bytes"],
        "avg_fee_rate": round(sum(fee_rates) / len(fee_rates), 2),
        "min_fee_rate": round(min(fee_rates), 2),
        "max_fee_rate": round(max(fee_rates), 2),
        "fee_distribution": {"low": low, "medium": medium, "high": high},
    })


@app.route("/api/blockchain/lag")
def blockchain_lag():
    try:
        info = rpc_call("getblockchaininfo")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    blocks_count = info["blocks"]
    headers = info["headers"]
    return jsonify({"blocks": blocks_count, "headers": headers, "lag": headers - blocks_count})


# --- API: Atividade 2 — Eventos ZMQ ---

@app.route("/api/events/summary")
def events_summary():
    return jsonify(store.get_summary())


@app.route("/api/events/latest")
def events_latest():
    return jsonify(store.get_latest())


@app.route("/api/events/state-comparison")
def events_state_comparison():
    try:
        best_block = rpc_call("getbestblockhash")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    last_seen = store.get_last_block_hash()
    divergence = last_seen is not None and last_seen != best_block

    return jsonify({
        "best_block": best_block,
        "last_seen_block": last_seen,
        "divergence": divergence,
    })


if __name__ == "__main__":
    zmq_listener.start()
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", debug=False, port=port)
