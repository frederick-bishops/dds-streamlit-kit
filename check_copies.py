"""Compare one or more app checkouts with this exact version of the master kit."""
import argparse
import sys
from pathlib import Path

# Load only the standalone verifier. This maintenance check needs no Streamlit install.
MASTER = Path(__file__).resolve().parent / "dds_kit"
sys.path.insert(0, str(MASTER))
from verify import digest


def check(apps):
    expected = digest(MASTER)
    if (MASTER / "SHA256").read_text().strip() != expected:
        raise ValueError("The master kit differs from its recorded digest.")
    mismatches = []
    for app in apps:
        kit = app / "dds_kit"
        pin = kit / "SHA256"
        if not pin.is_file() or pin.read_text().strip() != expected or digest(kit) != expected:
            mismatches.append(app)
    return mismatches


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("app", nargs="+", type=Path, help="Root of a Streamlit app checkout")
    args = parser.parse_args()
    mismatches = check(args.app)
    for app in mismatches:
        print(f"Kit differs or is missing in {app}", file=sys.stderr)
    if mismatches:
        sys.exit(1)
    print(f"All {len(args.app)} app copies match the master.")
