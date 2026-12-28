"""Check source inputs or extract and audit one SDK platform's output.

Run from the repository root. Optionally exercise the extracted Linux utility.
Never launch the game, download content or publish.
"""

import argparse
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import subprocess
import tempfile
import zipfile


ENGINE = "release-20250330"
PACKAGES = {
    "windows": ("-x64.exe", "-x64-winportable.zip"),
    "linux": ("-x86_64.AppImage",),
    "macos": (".dmg",),
}
# Original sound effects and sprites in OpenRA's own mod folders come from the
# pinned engine distribution. They are never accepted as extra mod assets.
FORBIDDEN = {".mix", ".vqa", ".mp3", ".flac", ".m4a", ".ogg", ".mid", ".wav",
             ".p12", ".pfx", ".pem", ".key"}
OPENRA_ONLY = {".aud", ".shp", ".pal"}


def require(condition, message):
    if not condition:
        raise SystemExit(message)


def check_file(path):
    require(path.is_file() and path.stat().st_size, f"Missing or empty file: {path}")
    return path


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def test_map(path):
    return any(p.startswith("zz-test-") for p in path.parts)


def own_sound(path):
    """The mod's own effects, synthesised by tools/audio/generate.py. Any other sound file stays forbidden."""
    return path.name.startswith("ez") and path.suffix == ".wav" and path.parts[-4:-1] == ("mods", "ezd", "audio")


def audit_assets(root, data, source=False):
    for path in root.rglob("*"):
        # install_mod_data explicitly skips these local fixtures. Require their
        # absence in every extracted package, including the portable archive.
        if not path.is_file() or source and test_map(path):
            continue
        suffix = path.suffix.lower()
        require(suffix not in FORBIDDEN or own_sound(path), f"Unexpected content or private key: {path}")
        require(not test_map(path), f"Test map: {path}")
        if suffix in OPENRA_ONLY:
            relative = path.relative_to(data) if path.is_relative_to(data) else None
            require(relative and relative.parts[:2] in {("mods", "ra"), ("mods", "common")},
                    f"Unexpected classic asset: {path}")
            upstream = check_file(Path("engine") / relative)
            require(file_hash(path) == file_hash(upstream), f"Modified upstream asset: {path}")


def check_mod(data, version=None):
    mod = data / "mods/ezd"
    manifest = check_file(mod / "mod.yaml").read_text()
    installer = check_file(data / "mods/ezd-content/mod.yaml").read_text()
    require("ContentInstallerMod: ezd-content" in manifest, "Wrong content installer")
    require(re.search(r"^\s*Mod: ezd\s*$", installer, re.M), "Installer must return to ezd")
    require("QuickDownload: quickinstall" in installer, "Missing first-run Quick Install")
    required = set(re.findall(r"^\t\tcontent\|([\w./-]+\.(?:aud|mix))", manifest, re.M))
    tests = set(re.findall(r"\^SupportDir\|Content/ra/v2/([\w./-]+)", installer))
    require(required == tests and len(required) == 39 and "scores.mix" not in tests,
            f"Content checks do not match the game: {required ^ tests}")
    if version:
        require(f"maps/ezd/{version}: User" in manifest, "Unversioned user map directory")
        downloads = check_file(data / "mods/ra-content/installer/downloads.yaml").read_text()
        quick = downloads.split("\n\n", 1)[0]
        files = set(re.findall(r"^\t\t\^SupportDir\|Content/ra/v2/([\w./-]+):", quick, re.M))
        require(quick.startswith("quickinstall:") and files == required, "Quick Install mismatch")
        for alias, folder in (("content", "common-content"), ("common", "common"),
                              ("racontent", "ra-content"), ("ezdcontent", "ezd-content")):
            for path in re.findall(rf"\b{alias}\|([\w./-]+)", installer):
                check_file(data / "mods" / folder / path)
        for definition in (manifest, installer):
            require(re.search(r"^\s*Version: " + re.escape(version) + r"\s*$", definition, re.M),
                    "Incorrect packaged mod or installer version")
        for folder in ("mods/ezd", "mods/ezd-content"):
            for path in Path(folder).rglob("*"):
                if path.is_file() and path.name != "mod.yaml" and not test_map(path):
                    require(file_hash(path) == file_hash(check_file(data / path)), f"Changed file: {path}")
    for region in ("europe", "central-europe", "world"):
        for suffix in ("bin", "yaml", "png"):
            check_file(mod / "maps" / region / f"map.{suffix}")
    for path in ("rules/modern.yaml", "sequences/modern.yaml", "weapons/modern.yaml",
                 "fluent/modern.ftl", "bits/ezmbticon.png", "bits/ezfpv.png"):
        check_file(mod / path)


@contextmanager
def extract(archive):
    work = Path(".build").resolve()
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="package-") as temp:
        dest = Path(temp) / "files"
        dest.mkdir()
        if archive.suffix == ".exe":
            subprocess.run(["7z", "x", "-y", "-bso0", f"-o{dest}", archive], check=True)
        elif archive.suffix == ".zip":
            with zipfile.ZipFile(archive) as package:
                package.extractall(dest)
        elif archive.suffix == ".AppImage":
            offset = subprocess.check_output([archive, "--appimage-offset"], text=True).strip()
            require(offset.isdigit(), "No AppImage filesystem offset")
            subprocess.run(["unsquashfs", "-no-progress", "-offset", offset,
                            "-dest", dest, archive], check=True)
        elif archive.suffix == ".dmg":
            subprocess.run(["hdiutil", "attach", "-readonly", "-nobrowse",
                            "-mountpoint", dest, archive], check=True)
        try:
            yield dest
        finally:
            if archive.suffix == ".dmg":
                subprocess.run(["hdiutil", "detach", dest], check=True)


def check_runtime(directory, launcher):
    for name in ("Game", "Mods.Cnc", "Mods.Common", "Mods.Ezd", "Platforms.Default", "Server", "Utility"):
        check_file(directory / f"OpenRA.{name}.dll")
    for path in (f"{launcher}.dll", f"{launcher}.deps.json", "System.Private.CoreLib.dll"):
        check_file(directory / path)
    runtime = json.loads(check_file(directory / f"{launcher}.runtimeconfig.json").read_text())
    options = runtime["runtimeOptions"]
    require(options.get("tfm") == "net6.0" and "framework" not in options and "frameworks" not in options,
            f"Expected self-contained .NET 6 launcher: {directory}")


def check_executable(path):
    require(os.access(check_file(path), os.X_OK), f"Missing executable bit: {path}")
    return path


def verify_package(root, platform, version):
    manifests = list(root.rglob("mods/ezd/mod.yaml"))
    require(len(manifests) == 1, f"Expected one mod installation, found {len(manifests)}")
    data = manifests[0].parents[2]
    check_mod(data, version)
    require(check_file(data / "VERSION").read_text().strip() == ENGINE, "Engine version mismatch")
    for path in ("COPYING", "glsl/combined.frag", "glsl/combined.vert", "global mix database.dat",
                 "mods/common/metrics.yaml", "mods/common-content/content.yaml",
                 "mods/common-content/chrome.png", "mods/ra/mod.yaml",
                 "mods/ra-content/installer/downloads.yaml"):
        check_file(data / path)
    audit_assets(root, data)

    if platform == "macos":
        macos = data.parent / "MacOS"
        plist = plistlib.loads(check_file(data.parent / "Info.plist").read_bytes())
        require(plist["ModId"] == "ezd" and plist["CFBundleExecutable"] == "Launcher"
                and plist["CFBundleVersion"] == version, "Incorrect macOS launch metadata")
        check_file(data / plist["CFBundleIconFile"])
        launcher = check_executable(macos / "Launcher")
        subprocess.run(["lipo", launcher, "-verify_arch", "arm64", "x86_64"], check=True)
        for arch in ("arm64", "x86_64"):
            check_executable(macos / f"apphost-{arch}")
            check_file(macos / arch / "libhostfxr.dylib")
            check_runtime(macos / arch, "OpenRA")
    elif platform == "windows":
        for path in ("hostfxr.dll", "OpenRA.Utility.exe", "ezd.ico"):
            check_file(data / path)
        exe = check_file(data / "EuropeZeroDay.exe").read_bytes()
        pe = int.from_bytes(exe[60:64], "little")
        require(exe[:2] == b"MZ" and exe[pe:pe+6] == b"PE\0\0\x64\x86", "Expected x64 Windows launcher")
        check_runtime(data, "EuropeZeroDay")
    else:
        check_file(data / "libhostfxr.so")
        check_runtime(data, "OpenRA")
        for executable in ("OpenRA", "OpenRA.Server", "OpenRA.Utility"):
            check_executable(data / executable)
        for wrapper in ("AppRun", "usr/bin/openra-ezd", "usr/bin/openra-ezd-server",
                        "usr/bin/openra-ezd-utility"):
            path = check_executable(root / wrapper)
            require("{MODID}" not in path.read_text(), f"Unexpanded launcher: {path}")
        require("Game.Mod=ezd" in (root / "usr/bin/openra-ezd").read_text(), "Wrong AppImage mod")
    return data


def smoke_test_utility(root):
    # A missing mod can make OpenRA.Utility print usage and exit successfully.
    # Require the expected output from the custom command in a fresh profile.
    work = Path(".build").resolve()
    work.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work, prefix="package-profile-") as profile:
        (Path(profile) / "openra").mkdir()
        env = dict(os.environ, XDG_CONFIG_HOME=profile, XDG_CACHE_HOME=profile)
        for key in ("MOD_SEARCH_PATHS", "ENGINE_DIR", "DOTNET_ROOT"):
            env.pop(key, None)
        for command, marker in (("--test-homelands", "PASS "),):
            result = subprocess.run([root / "AppRun", "--utility", command], cwd=profile, env=env,
                                    timeout=120, text=True, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT)
            print(result.stdout)
            require(result.returncode == 0 and marker in result.stdout, f"Packaged utility failed {command}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("platform", choices=["source", *PACKAGES])
    parser.add_argument("version", nargs="?")
    parser.add_argument("--check-utility", action="store_true", help="Run the packaged Linux utility")
    args = parser.parse_args()
    require(not args.check_utility or args.platform == "linux", "--check-utility requires linux")
    if args.platform == "source":
        require(f'ENGINE_VERSION="{ENGINE}"' in Path("mod.config").read_text(), "Unexpected engine")
        check_mod(Path("."))
        audit_assets(Path("mods"), Path("."), source=True)
        print("Checked source maps, content installer and asset exclusions.")
        return
    require(args.version, "Provide a version to check built packages")
    dist = Path("dist").resolve()
    artifacts = [dist / f"EuropeZeroDay-{args.version}{suffix}" for suffix in PACKAGES[args.platform]]
    output = dist / f"SHA256SUMS-{args.platform}.txt"
    require(set(dist.iterdir()) - {output} == set(artifacts), "Unexpected or missing package in dist/")
    checksums = []
    windows = None
    for path in artifacts:
        print(f"Inspecting {path.name}", flush=True)
        with extract(check_file(path)) as root:
            data = verify_package(root, args.platform, args.version)
            if args.check_utility:
                smoke_test_utility(root)
            if args.platform == "windows":
                hashes = {p.name: file_hash(p) for p in data.iterdir()
                          if p.is_file() and p.suffix.lower() in {".exe", ".dll", ".json"}
                          and p.name.lower() != "uninstaller.exe"}
                require(windows is None or windows == hashes, "Windows setup and portable binaries differ")
                windows = hashes
        checksums.append(f"{file_hash(path)}  {path.name}\n")
    output.write_text("".join(checksums))


if __name__ == "__main__":
    main()
