"""Check the vendored kit offline. Pass an optional canonical digest to check its version."""
import hashlib
from pathlib import Path
import sys


def digest(root):
    h = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        if (not path.is_file() or "__pycache__" in path.parts or
                path.name == "SHA256" or path.suffix == ".pyc"):
            continue
        h.update(path.relative_to(root).as_posix().encode() + b"\0")
        h.update(hashlib.sha256(path.read_bytes()).digest())
    return h.hexdigest()


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    actual = digest(root)
    expected = sys.argv[1] if len(sys.argv) == 2 else (root / "SHA256").read_text().strip()
    if actual != expected:
        sys.exit(f"Kit mismatch: expected {expected}, found {actual}")
    print(actual)
