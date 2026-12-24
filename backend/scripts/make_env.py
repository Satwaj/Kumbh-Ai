"""Make the private settings file from env.example. It never changes a file that is already there.

Run it yourself:  python backend/scripts/make_env.py
The two random secrets are filled in and not shown. The rest is for you to fill in.
"""

import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RANDOM = {"JWT_SECRET", "SIGNING_SECRET"}
# Left empty on purpose: the app then says that the address is missing, instead of quietly
# using another database.
EMPTY = {"MONGODB_URL": "# The address from Atlas, or mongodb://localhost:27017"}
OWN_NAME = {"MONGODB_DB": "kumbh_local"}


def fill(template: str) -> str:
    lines = []
    for line in template.splitlines():
        name = line.partition("=")[0]
        if name in RANDOM:
            line = f"{name}={secrets.token_hex(32)}"
        elif name in EMPTY:
            line = f"{EMPTY[name]}\n{name}="
        elif name in OWN_NAME:
            line = f"{name}={OWN_NAME[name]}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def main(target: Path) -> None:
    text = fill((ROOT / "env.example").read_text(encoding="utf-8"))
    try:
        # "x" fails when the file exists, so real values can never be overwritten.
        with target.open("x", encoding="utf-8", newline="\n") as file:
            file.write(text)
    except FileExistsError:
        print("The settings file is already there. Nothing was changed.")
        return
    print("Made. Now fill in MONGODB_URL, DEMO_ADMIN_PASSWORD and DEMO_FIELD_PASSWORD.")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / ".env")
