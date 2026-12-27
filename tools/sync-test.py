#!/usr/bin/env python3
"""Start one dedicated ezd server and two graphical clients on the same machine.

Run make first, then tools/sync-test.py (or xvfb-run -a tools/sync-test.py).
Requires installed RA content. Use --support-dir for nonstandard installations.
Only the temporary mod manifest uses SyncTestLoadScreen. No live map or settings
are edited. The stock server listens on all interfaces with a random password,
without advertising, NAT forwarding or online authentication.
"""
import argparse
from arena import terrain
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINE = ROOT / "engine"
MOD = ROOT / "mods/ezd"
ERROR = re.compile(r"out[ -]of[ -]sync|\bdesync(?:hroni[sz]ed)?\b|unhandled exception|fatal error|SYNC FAIL", re.I)


def scenario(work):
    overlay = work / "ezd"
    overlay.mkdir()
    for path in MOD.iterdir():
        if path.name not in ("mod.yaml", "maps"):
            (overlay / path.name).symlink_to(path, target_is_directory=path.is_dir())
    manifest = (MOD / "mod.yaml").read_text()
    manifest, changed = re.subn(r"^LoadScreen: .*?(?:\n\t[^\n]*)*$", "LoadScreen: SyncTestLoadScreen",
                                manifest, flags=re.M)
    if changed != 1:
        raise ValueError("Expected one mod load screen")
    (overlay / "mod.yaml").write_text(manifest)

    arena = overlay / "maps/zz-test-sync"
    shutil.copytree(MOD / "maps/central-europe", arena)
    terrain(arena, 152, 128)
    source = (arena / "map.yaml").read_text()
    starts = re.findall(r": mpspawn\n\t\tOwner: Neutral\n\t\tLocation: (\d+),(\d+)", source)
    if len(starts) < 2:
        raise ValueError("Missing Central Europe starting locations")
    players = source.split("\tPlayerReference@Multi0:", 1)[0].replace("Title: ", "Title: SYNC TEST ")
    players = players.replace("Multi0, Multi1, Multi2, Multi3", "Multi0, Multi1")
    actors = []
    for i, country in enumerate(("france", "germany")):
        own, enemy = f"Multi{i}", f"Multi{1-i}"
        players += (f"\tPlayerReference@{own}:\n\t\tName: {own}\n\t\tPlayable: True\n"
                    f"\t\tRequired: True\n\t\tFaction: {country}\n\t\tLockFaction: True\n"
                    f"\t\tEnemies: {enemy}, Creeps\n")
        x, y = map(int, starts[i])
        # Leave the MCV room at the centre. Both sides receive an enemy target
        # and a spotter, and build their own bandwidth under normal game rules.
        for suffix, kind, owner, dx, dy in (
                ("spawn", "mpspawn", "Neutral", 0, 0),
                ("cmd", "ezcycmd", own, -3, -6),
                ("silo", "ezhvcms", own, 3, -6), ("p1", "eznuclear", own, -7, -1),
                ("p2", "eznuclear", own, 5, -1), ("spotter", "ezscout", enemy, 0, -9),
                ("fpv", "ezfpv", own, -3, 5), ("target", "powr", enemy, 2, 5)):
            actors.append(f"\t{own}{suffix}: {kind}\n\t\tOwner: {owner}\n\t\tLocation: {x+dx},{y+dy}\n")
    (arena / "map.yaml").write_text(players + "\nActors:\n" + "".join(actors) + "\nRules: rules.yaml\n")
    (arena / "rules.yaml").write_text(
        "World:\n\tHomelandStartingLocations:\n\t\tHomelands: france, germany\n\tSyncTest:\n"
        "EZFPV:\n\tDroneOrderProbe:\n"
        "ezcycmd:\n\tCyberPower@GRID:\n\t\tChargeInterval: 50\n"
        "EZHVCMS:\n\tAirstrikePower:\n\t\tChargeInterval: 50\n\t\tPrerequisites: techlevel.low\n")
    return overlay, arena


def verify(logs):
    slots, frames = set(), []
    for log in logs:
        players = re.findall(r"^SYNC player (Multi[01])$", log, re.M)
        if len(players) != 1 or ERROR.search(log):
            raise ValueError("Missing player, engine error or desync")
        slots.add(players[0])
        for side in ("Multi0", "Multi1"):
            if (f"HARNESS click {side}fpv Attack {side}target" not in log or
                    f"HARNESS fired {side}fpv" not in log):
                raise ValueError(f"{side} drone attack did not resolve on {players[0]}")
        if (not re.search(r"^SYNC PASS drones=True,True cruise=True ddos=[1-9]\d*$", log, re.M)
                or "SYNC finished" not in log):
            raise ValueError(f"Scenario did not finish on {players[0]}")
        samples = re.findall(r"^SYNC hash (\d+) (-?\d+)$", log, re.M)
        if [int(t) for t, _ in samples] != list(range(50, 901, 50)):
            raise ValueError(f"Incomplete sync samples on {players[0]}")
        frames.append(samples)
    if len(frames) != 2 or slots != {"Multi0", "Multi1"}:
        raise ValueError("Need two distinct multiplayer clients")
    for (tick, a), (_, b) in zip(*frames):
        if a != b:
            raise ValueError(f"Different world hashes at tick {tick}: {a} versus {b}")


def run(work, overlay, arena, support, timeout):
    env = os.environ.copy()
    sdk = Path(env.get("EZD_DOTNET_ROOT", ROOT / ".build/dotnet"))
    if not (sdk / "dotnet").is_file() and not shutil.which("dotnet", path=env["PATH"]):
        sdk = Path.home() / ".dotnet"
    if (sdk / "dotnet").is_file():
        env["DOTNET_ROOT"] = str(sdk.resolve())
        env["PATH"] = env["DOTNET_ROOT"] + os.pathsep + env["PATH"]
    if not shutil.which("dotnet", path=env["PATH"]):
        raise RuntimeError("Missing .NET runtime. Install the SDK and run make first.")
    if not (support / "Content/ra/v2").is_dir():
        raise RuntimeError(f"No installed RA content under {support}. Pass --support-dir.")
    command = [ROOT / "utility.sh", "--map-hash", arena]
    hashed = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
    uid = hashed.stdout.strip().split("\n")[-1]
    if hashed.returncode or not re.fullmatch("[0-9a-f]{40}", uid):
        raise RuntimeError(f"Map hashing failed. Run make first.\n{hashed.stdout}{hashed.stderr}")
    env.update(EZD_SYNC_MAP=uid, EZD_SYNC_PASSWORD=secrets.token_hex(16))
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    procs = {}
    deadline = time.monotonic() + timeout

    def launch(name, dll, *args):
        profile = work / name
        profile.mkdir()
        (profile / "Content").symlink_to((support / "Content").resolve(), target_is_directory=True)
        with (profile / "console.txt").open("w") as log:
            procs[name] = subprocess.Popen(
                ["dotnet", f"bin/{dll}.dll", "Engine.EngineDir=..", f"Game.Mod={overlay}",
                 f"Engine.SupportDir={profile}", "Debug.CheckVersion=False", "Debug.SendSystemInformation=False",
                 "Server.DiscoverNatDevices=False", *args], cwd=ENGINE, env=env, stdout=log, stderr=subprocess.STDOUT)

    def check():
        for name, proc in procs.items():
            status = proc.poll()
            if status is not None and (name == "server" or status):
                raise RuntimeError(f"{name} exited with status {status}")
            logs = work / name / "Logs"
            for path in list(logs.glob("syncreport*")) + list(logs.glob("exception*")):
                raise RuntimeError(f"{name} produced {path.name}\n{path.read_text(errors='replace')[:1500]}")
        if time.monotonic() > deadline:
            raise RuntimeError(f"Timed out after {timeout} seconds")

    try:
        launch("server", "OpenRA.Server", f"Server.Map={uid}", f"Server.ListenPort={port}",
               "Server.AdvertiseOnline=False", "Server.EnableGeoIP=False", "Server.EnableSingleplayer=False",
               "Server.EnableSyncReports=True", "Server.RecordReplays=False", "Server.FloodLimitJoinCooldown=0",
               f"Server.Password={env['EZD_SYNC_PASSWORD']}")
        # Check the initialized map, not just a socket that may still be starting.
        server_log = work / "server/Logs/dedicated-server.log"
        while not server_log.exists() or f"Initial map: {uid}" not in server_log.read_text(errors="replace"):
            check()
            time.sleep(.25)
        clients = ("alpha", "bravo")
        for name in clients:
            launch(name, "OpenRA", f"Launch.Connect=127.0.0.1:{port}", f"Player.Name={name}",
                   "Graphics.Mode=Windowed", "Graphics.WindowedSize=1024,768", "Sound.Mute=True",
                   "Game.ViewportEdgeScroll=False", "Game.FetchNews=False")
        while any(procs[name].poll() is None for name in clients):
            check()
            time.sleep(.25)
        check()
        for name in procs:
            for path in (work / name / "Logs").glob("*.log"):
                found = ERROR.search(path.read_text(errors="replace"))
                if found:
                    raise ValueError(f"{name}/{path.name} reported {found.group()}")
        verify([(work / name / "console.txt").read_text(errors="replace") for name in clients])
    except Exception:
        for name in procs:
            log = (work / name / "console.txt").read_text(errors="replace")
            print(name, log[-1700:].replace(env["EZD_SYNC_PASSWORD"], "******"), file=sys.stderr)
        raise
    finally:
        for proc in procs.values():
            if proc.poll() is None:
                proc.terminate()
        for proc in procs.values():
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    parser.add_argument("--support-dir", type=Path, default=config / "openra")
    parser.add_argument("--timeout", type=int, default=240, help="Server and client timeout in seconds")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix=".ezd-sync-", dir=ROOT) as folder:
        work = Path(folder)
        overlay, arena = scenario(work)
        run(work, overlay, arena, args.support_dir.expanduser(), args.timeout)
    print("PASS two clients, both FPV attacks, cruise strike, grid attack, 18 matching world hashes through tick 900")


if __name__ == "__main__":
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as exc:
        sys.exit(f"FAIL {exc}")
