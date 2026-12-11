import hashlib
import json


def paragraph_hash(text: str, voice: str, speed: float, language_code: str) -> str:
    cache_data = json.dumps(
        {
            "text": text,
            "voice": voice,
            "speed": speed,
            "language_code": language_code,
        },
        ensure_ascii=False,
        sort_keys=True,
    )
    return hashlib.sha256(cache_data.encode("utf-8")).hexdigest()