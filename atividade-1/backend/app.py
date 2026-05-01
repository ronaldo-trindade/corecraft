import os
import pathlib
from flask import Flask, jsonify, send_from_directory
from rpc import rpc_call

app = Flask(__name__)

FRONTEND_DIR = pathlib.Path(__file__).parent.parent / "frontend"

# Limites de classificacao de fee (sat/vB)
FEE_LOW_MAX = int(os.getenv("FEE_LOW_MAX", "10"))
FEE_HIGH_MIN = int(os.getenv("FEE_HIGH_MIN", "50"))


# --- Frontend ---

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# --- API ---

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
        fee_rate = (base_fee_btc * 1e8) / vsize  # sat/vB
        fee_rates.append(fee_rate)

    if not fee_rates:
        return jsonify({
            "tx_count": 0,
            "total_vsize": 0,
            "avg_fee_rate": 0.0,
            "min_fee_rate": 0.0,
            "max_fee_rate": 0.0,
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

    blocks = info["blocks"]
    headers = info["headers"]

    return jsonify({
        "blocks": blocks,
        "headers": headers,
        "lag": headers - blocks,
    })


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(debug=True, port=port)
