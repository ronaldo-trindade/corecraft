import time

MEMPOOL_SLOW_SECS = 120  # 2 minutos


def interpret(tx_data: dict) -> dict:
    """
    Recebe o resultado de gettransaction e devolve um dict com
    status, confirmed, message e warning (se houver).
    """
    confirmations = tx_data.get("confirmations", 0)
    time_received = tx_data.get("timereceived", 0)
    age_seconds = int(time.time() - time_received) if time_received else 0
    block_hash = tx_data.get("blockhash")

    if confirmations >= 1:
        return {
            "status": "confirmed",
            "confirmed": True,
            "confirmations": confirmations,
            "block_hash": block_hash,
            "age_seconds": age_seconds,
            "message": "Transação confirmada em bloco.",
            "warning": None,
        }

    if confirmations < 0:
        return {
            "status": "conflicted",
            "confirmed": False,
            "confirmations": confirmations,
            "block_hash": None,
            "age_seconds": age_seconds,
            "message": "Transação em conflito.",
            "warning": "Esta transação foi substituída por outra (RBF ou reorganização).",
        }

    # confirmations == 0 → mempool
    warning = None
    if age_seconds > MEMPOOL_SLOW_SECS:
        minutes = age_seconds // 60
        warning = f"Transação está na mempool há mais de {minutes} minuto(s)."

    return {
        "status": "mempool",
        "confirmed": False,
        "confirmations": 0,
        "block_hash": None,
        "age_seconds": age_seconds,
        "message": "Transação aceita na mempool, aguardando inclusão em bloco.",
        "warning": warning,
    }


def unknown(wallet: str) -> dict:
    return {
        "status": "unknown",
        "confirmed": False,
        "confirmations": None,
        "block_hash": None,
        "age_seconds": None,
        "message": None,
        "warning": f"Transação não localizada na wallet '{wallet}'.",
    }
