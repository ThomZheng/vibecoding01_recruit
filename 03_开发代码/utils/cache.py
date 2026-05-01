import hashlib
import json
from functools import wraps
from pathlib import Path

CACHE_DIR = Path(".cache")
CACHE_DIR.mkdir(exist_ok=True)


def _make_key(*args, **kwargs) -> str:
    data = json.dumps({"args": args, "kwargs": kwargs}, sort_keys=True, ensure_ascii=False)
    return hashlib.md5(data.encode()).hexdigest()


def cache_llm_call(ttl_seconds: int = 3600):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            key = _make_key(func.__name__, *args, **kwargs)
            cache_file = CACHE_DIR / f"{key}.json"

            if cache_file.exists():
                try:
                    with open(cache_file, "r", encoding="utf-8") as f:
                        return json.load(f)
                except (json.JSONDecodeError, IOError):
                    pass

            result = func(*args, **kwargs)

            try:
                with open(cache_file, "w", encoding="utf-8") as f:
                    json.dump(result, f, ensure_ascii=False, indent=2)
            except (TypeError, IOError):
                pass

            return result
        return wrapper
    return decorator
