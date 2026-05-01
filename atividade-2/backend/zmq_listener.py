import os
import threading
import zmq
import store

ZMQ_URL = os.getenv("ZMQ_URL", "tcp://127.0.0.1:28332")


def _listen() -> None:
    ctx = zmq.Context()
    sock = ctx.socket(zmq.SUB)
    sock.connect(ZMQ_URL)
    sock.setsockopt(zmq.SUBSCRIBE, b"hashblock")
    sock.setsockopt(zmq.SUBSCRIBE, b"hashtx")

    while True:
        parts = sock.recv_multipart()
        topic = parts[0]
        body = parts[1]
        hex_data = body.hex()

        if topic == b"hashblock":
            store.record_block(hex_data)
        elif topic == b"hashtx":
            store.record_tx(hex_data)


def start() -> None:
    t = threading.Thread(target=_listen, daemon=True, name="zmq-listener")
    t.start()
