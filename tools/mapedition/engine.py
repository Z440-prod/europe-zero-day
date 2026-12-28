"""Which OpenRA the game tests run: EZD_ENGINE, or the checkout's engine/ (release-20250330).

EZD_ENGINE takes either a built source tree (bin/, utility.sh) or the lib/openra directory of an
official package, such as the playtest AppImage's squashfs-root/usr/lib/openra.
"""
import os
import subprocess
from pathlib import Path

ENGINE = Path(os.environ.get("EZD_ENGINE") or Path(__file__).parent.parent.parent / "engine").resolve()
VERSION = (ENGINE / "VERSION").read_text().strip()
PACKAGED = not (ENGINE / "utility.sh").exists()


def environment():
    env = dict(os.environ, DOTNET_CLI_TELEMETRY_OPTOUT="1", SDL_VIDEODRIVER="offscreen")
    env.setdefault("DOTNET_ROOT", f"{Path.home()}/.dotnet")
    env["PATH"] = f"{env['DOTNET_ROOT']}:{env['PATH']}"
    if PACKAGED:
        # A package carries its own runtime.
        del env["DOTNET_ROOT"]
        env["ENGINE_DIR"] = str(ENGINE)
    return env


def program(name, root=ENGINE):
    """Command and working directory of OpenRA ("") or one of its tools ("Server", "Utility")."""
    dll = f"OpenRA.{name}" if name else "OpenRA"
    if PACKAGED:
        return [str(root / dll), f"Engine.EngineDir={root}"] if name != "Utility" else [str(root / dll)], root
    return ["dotnet", f"bin/{dll}.dll", "Engine.EngineDir=.."], ENGINE


def map_hash(mod, path, env):
    command = [str(ENGINE / "OpenRA.Utility")] if PACKAGED else [str(ENGINE / "utility.sh")]
    out = subprocess.run([*command, mod, "--map-hash", path], env=env, capture_output=True, text=True, check=True)
    return out.stdout.split()[-1]
