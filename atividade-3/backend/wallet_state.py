import json
import pathlib

_STATE_FILE = pathlib.Path(__file__).parent / "data" / "wallet_state.json"
_selected: str | None = None


def _load():
    global _selected
    try:
        _selected = json.loads(_STATE_FILE.read_text()).get("selected")
    except (FileNotFoundError, json.JSONDecodeError):
        _selected = None


def _save():
    _STATE_FILE.parent.mkdir(exist_ok=True)
    _STATE_FILE.write_text(json.dumps({"selected": _selected}))


def get() -> str | None:
    return _selected


def set_wallet(name: str) -> None:
    global _selected
    _selected = name
    _save()


_load()
