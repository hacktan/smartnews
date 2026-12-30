"""Fetch the pinned public edition at build time for Render and CI."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request, urlopen

ASSET = "smartnews-20261230-r1.duckdb"
SHA256 = "3622f5051d81c722a54741d6f1f103e08ced474258c8e76408cd7270d7a47709"
URL = f"https://github.com/hacktan/smartnews/releases/download/db-latest/{ASSET}"
DESTINATION = Path(__file__).resolve().parents[1] / "data/release/edition.duckdb"


def install():
    # Keep the archive and local preview untouched. Leave the last valid file in
    # place on errors and fail the build so the previous deployment stays live.
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DESTINATION.parent) as temp:
        path = Path(temp) / ASSET
        digest = hashlib.sha256()
        request = Request(URL, headers={"User-Agent": "SmartNews/edition-build"})
        with urlopen(request, timeout=90) as response, path.open("wb") as target:
            while chunk := response.read(1024 * 1024):
                digest.update(chunk)
                target.write(chunk)
        if digest.hexdigest() != SHA256:
            raise ValueError(f"Checksum mismatch for {ASSET}")
        path.replace(DESTINATION)
        print(f"Installed {ASSET} with verified SHA-256")


if __name__ == "__main__":
    install()
