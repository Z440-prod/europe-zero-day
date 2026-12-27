"""Generate NSIS uninstall commands for the files actually shipped by the SDK."""

from pathlib import Path
import sys


def shipped(path):
    if path.parts[0] == "mods":
        return True
    if path.parent == Path("glsl"):
        return path.suffix in {".vert", ".frag"}
    return len(path.parts) == 1 and (
        path.name.endswith((".exe", ".dll.config", ".dll", ".ico", ".deps.json", ".runtimeconfig.json"))
        or path.name in {"VERSION", "AUTHORS", "COPYING", "global mix database.dat",
                         "IP2LOCATION-LITE-DB1.IPV6.BIN.ZIP"})


def emit(op, path):
    name = str(path).replace("/", "\\")
    if any(c in name for c in '"$*?\r\n'):
        raise ValueError(f"Unsupported filename in installer: {name}")
    print(f'{op} "$INSTDIR\\{name}"')


def main(root):
    directories = set()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.is_file() and shipped(relative):
            emit("Delete", relative)
            directories.update(relative.parents)
    for path in sorted(directories, key=lambda p: (-len(p.parts), p)):
        if path.parts:
            emit("RMDir", path)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
