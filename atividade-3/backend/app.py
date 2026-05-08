import os
import pathlib
from flask import Flask, jsonify, request, send_from_directory
from rpc import node_rpc, wallet_rpc
import wallet_state
import tx_store
import interpreter

app = Flask(__name__)

FRONTEND_DIR = pathlib.Path(__file__).parent.parent / "frontend"

FEE_LOW_MAX = int(os.getenv("FEE_LOW_MAX", "10"))
FEE_HIGH_MIN = int(os.getenv("FEE_HIGH_MIN", "50"))


# ---------------------------------------------------------------------------
# Frontend
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(FRONTEND_DIR, "index.html")


# ---------------------------------------------------------------------------
# API: Node (herdados das atividades anteriores)
# ---------------------------------------------------------------------------

@app.route("/api/mempool/summary")
def mempool_summary():
    try:
        mempool_info = node_rpc("getmempoolinfo")
        raw_mempool = node_rpc("getrawmempool", [True])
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
        info = node_rpc("getblockchaininfo")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    blocks_count = info["blocks"]
    headers = info["headers"]
    return jsonify({"blocks": blocks_count, "headers": headers, "lag": headers - blocks_count})


# ---------------------------------------------------------------------------
# API: Wallets
# ---------------------------------------------------------------------------

@app.route("/wallets")
def list_wallets():
    try:
        dir_result = node_rpc("listwalletdir")
        loaded = node_rpc("listwallets")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    available = [w["name"] for w in dir_result.get("wallets", [])]

    # Auto-seleciona se ainda não há wallet selecionada e existe apenas uma
    if wallet_state.get() is None and len(loaded) == 1:
        wallet_state.set_wallet(loaded[0])

    return jsonify({
        "available_wallets": available,
        "loaded_wallets": loaded,
        "selected_wallet": wallet_state.get(),
    })


@app.route("/wallet/select", methods=["POST"])
def select_wallet():
    body = request.get_json(silent=True) or {}
    name = body.get("wallet", "").strip()

    if not name:
        return jsonify({"error": "Campo 'wallet' é obrigatório."}), 400

    # Verifica se a wallet existe no diretório do node
    try:
        dir_result = node_rpc("listwalletdir")
        available = [w["name"] for w in dir_result.get("wallets", [])]
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    if name not in available:
        return jsonify({"error": f"Wallet '{name}' não encontrada no node."}), 404

    # Carrega a wallet se ainda não estiver carregada
    try:
        loaded = node_rpc("listwallets")
        if name not in loaded:
            node_rpc("loadwallet", [name])
    except Exception as e:
        return jsonify({"error": f"Erro ao carregar wallet: {e}"}), 502

    wallet_state.set_wallet(name)

    # Retorna informações básicas da wallet
    try:
        info = wallet_rpc(name, "getwalletinfo")
        balance = wallet_rpc(name, "getbalance")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    return jsonify({
        "selected_wallet": name,
        "wallet_info": {
            "walletname": info.get("walletname"),
            "balance": balance,
            "txcount": info.get("txcount", 0),
        },
    })


@app.route("/wallet/status")
def wallet_status():
    w = wallet_state.get()
    if not w:
        return jsonify({"error": "Nenhuma wallet selecionada."}), 400

    try:
        balance = wallet_rpc(w, "getbalance")
        utxos = wallet_rpc(w, "listunspent")
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    return jsonify({
        "wallet": w,
        "balance": balance,
        "utxos": len(utxos),
    })


# ---------------------------------------------------------------------------
# API: Transações
# ---------------------------------------------------------------------------

@app.route("/tx/send", methods=["POST"])
def send_tx():
    w = wallet_state.get()
    if not w:
        return jsonify({"error": "Nenhuma wallet selecionada."}), 400

    body = request.get_json(silent=True) or {}
    to_address = body.get("to_address", "").strip()
    amount = body.get("amount")

    if not to_address:
        return jsonify({"error": "Campo 'to_address' é obrigatório."}), 400
    if amount is None:
        return jsonify({"error": "Campo 'amount' é obrigatório."}), 400

    try:
        amount = float(amount)
    except (TypeError, ValueError):
        return jsonify({"error": "Campo 'amount' deve ser um número."}), 400

    try:
        txid = wallet_rpc(w, "sendtoaddress", [to_address, amount])
    except Exception as e:
        return jsonify({"error": str(e)}), 502

    tx_store.record(txid, w)

    return jsonify({"txid": txid, "wallet": w})


@app.route("/tx/<txid>")
def get_tx(txid: str):
    # Descobre a wallet: prioriza a que originou a tx, depois usa a selecionada
    w = tx_store.get_wallet(txid) or wallet_state.get()

    if not w:
        return jsonify({"error": "Nenhuma wallet selecionada."}), 400

    try:
        tx_data = wallet_rpc(w, "gettransaction", [txid])
        result = interpreter.interpret(tx_data)
    except Exception:
        result = interpreter.unknown(w)

    return jsonify({"txid": txid, "wallet": w, **result})


@app.route("/tx")
def list_txs():
    """Lista todas as transações enviadas nesta sessão com status enriquecido."""
    result = []
    for entry in tx_store.get_all():
        txid = entry["txid"]
        w = entry["wallet"]
        try:
            tx_data = wallet_rpc(w, "gettransaction", [txid])
            status = interpreter.interpret(tx_data)
        except Exception:
            status = interpreter.unknown(w)
        result.append({"txid": txid, "wallet": w, **status})
    return jsonify(result)


# ---------------------------------------------------------------------------

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", debug=False, port=port)
