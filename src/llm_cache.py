import hashlib
import json
from pathlib import Path

CACHE_DIR = Path("cache")


def cached_call(key_text, call):
    CACHE_DIR.mkdir(exist_ok=True)
    key = hashlib.sha256(key_text.encode()).hexdigest()[:16]
    path = CACHE_DIR / ("llm_" + key + ".json")
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    result = call()
    path.write_text(json.dumps(result), encoding="utf-8")
    return result