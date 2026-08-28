import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

REGISTRY_PATH = Path("data/archive/source_registry.jsonl")


def sha256_of(filepath: Path) -> str:
    h = hashlib.sha256()

    with filepath.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)

    return h.hexdigest()


def record_source(
    name: str,
    url: str,
    local_path: Path,
    license_note: str = "",
) -> dict:
    if not local_path.exists():
        raise FileNotFoundError(f"Source file does not exist: {local_path}")

    entry = {
        "name": name,
        "source_url": url,
        "local_path": str(local_path),
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "sha256": sha256_of(local_path),
        "size_bytes": local_path.stat().st_size,
        "license_note": license_note,
    }

    REGISTRY_PATH.parent.mkdir(parents=True, exist_ok=True)

    with REGISTRY_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")

    print(
        f"[provenance] recorded {name}: "
        f"{entry['sha256'][:12]}..."
    )

    return entry
