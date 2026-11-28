import json
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
ROOT = HERE.parent
EVENTS = HERE / "fixtures" / "hook_events"
PROFILES = ROOT / "examples" / "profiles"


def event(name: str) -> dict:
    return json.loads((EVENTS / name).read_text("utf-8"))


class TempState:
    """A throwaway directory for session ledgers."""

    def __enter__(self) -> Path:
        self._tmp = tempfile.TemporaryDirectory()
        return Path(self._tmp.name)

    def __exit__(self, *exc):
        self._tmp.cleanup()
