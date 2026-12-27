"""Install the pinned Quick Install package on Linux from a local archive or OpenRA's mirrors."""
import argparse
import hashlib
from io import BytesIO
import os
from pathlib import Path
import re
import tempfile
from urllib.request import urlopen
import zipfile


def download(manifest, digest):
    with urlopen(manifest, timeout=30) as response:
        urls = response.read().decode().splitlines()
    for url in urls:
        if not url.startswith("https://"):
            continue
        try:
            with urlopen(url, timeout=90) as response:
                data = response.read(128 * 1024 * 1024)
        except OSError:
            continue
        if hashlib.sha1(data).hexdigest() == digest:
            return data
    raise RuntimeError("No HTTPS mirror provided the pinned OpenRA Quick Install archive")


def install(local_archive=None):
    quick = Path("engine/mods/ra-content/installer/downloads.yaml").read_text().split("\n\n")[0]
    digest = re.search(r"SHA1: ([0-9a-f]{40})", quick)[1]
    manifest = re.search(r"MirrorList: (https://www.openra.net/\S+)", quick)[1]
    files = re.findall(r"^\t\t\^SupportDir\|Content/ra/v2/([\w./-]+): (\S+)$", quick, re.M)
    if len(files) != 39 or any(dst != src or ".." in Path(dst).parts or dst.startswith("/") or
                                dst.endswith("scores.mix") for dst, src in files):
        raise ValueError("Unexpected extraction list in pinned engine")
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    dest = config / "openra/Content/ra/v2"
    if all((dest / dst).is_file() and (dest / dst).stat().st_size for dst, _ in files):
        print(f"Found installed game files in {dest}")
        return
    if dest.exists():
        raise FileExistsError(f"Incomplete content in {dest}. Use a separate XDG_CONFIG_HOME for this import.")

    data = local_archive.read_bytes() if local_archive else download(manifest, digest)
    if hashlib.sha1(data).hexdigest() != digest:
        raise ValueError("The archive does not match the pinned OpenRA Quick Install checksum")

    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as temp, zipfile.ZipFile(BytesIO(data)) as archive:
        stage = Path(temp) / "v2"
        for dst, src in files:
            path = stage / dst
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(archive.read(src))
        stage.rename(dest)
    print(f"Installed {len(files)} verified game files in {dest}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path, help="Local ra-quickinstall.zip")
    install(parser.parse_args().archive)
