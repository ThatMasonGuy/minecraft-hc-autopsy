"""Exercise first death, duplicate rejection and restart with two stock Minecraft clients."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "build/vanilla-wipe"
HOST = "127.0.0.1"
WINDOWS = sys.platform == "win32"
# Only executable inputs reviewed against Mojang's launch metadata are accepted.
LAUNCH = {
    "1.21.1": ("17", "8942e7efa0785fd42a821d673eec46ce824fa608de9aad70c2ecac88621c1dab"),
    "26.4.1": ("36", "75bffa290de1149670dc1a029b407a05f9927a62a1816c0b1f123278b9b18bc4"),
}
PLAYERS = ("AutopsyOne", "AutopsyTwo")


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def wanted(lib):
    system = "windows" if WINDOWS else "linux"
    if lib.get("rules") and {"action": "allow", "os": {"name": system}} not in lib["rules"]:
        return False
    return not lib["name"].endswith(("windows-arm64", "windows-x86"))


def checked(path, sha1):
    if not path.is_file() or hashlib.sha1(path.read_bytes()).hexdigest() != sha1:
        raise RuntimeError(f"Missing or mismatched Mojang file: {path}")
    return path


def read_manifest(path, mc):
    # Mojang can refresh an asset index without changing any executable input.
    manifest = json.loads(path.read_bytes())
    inputs = [manifest["id"], manifest["mainClass"], manifest["downloads"]["client"], manifest["libraries"]]
    encoded = json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()
    index, digest = LAUNCH[mc]
    if hashlib.sha256(encoded).hexdigest() != digest or manifest["assetIndex"]["id"] != index:
        raise RuntimeError(f"Unexpected Minecraft {mc} launch metadata: {path}")
    return manifest


def vanilla_classpath(mc):
    # Only Mojang's client and libraries are on this classpath.
    cache = Path(os.environ.get("GRADLE_USER_HOME", Path.home() / ".gradle")).resolve() / "caches"
    version = cache / "fabric-loom" / mc
    assets = cache / "fabric-loom/assets"
    manifest = read_manifest(version / "mojang_minecraft_info.json", mc)
    jar = version / "minecraft-client.jar"
    client = checked(jar, manifest["downloads"]["client"]["sha1"])
    index = mc + "-" + manifest["assetIndex"]["id"]
    checked(assets / f"indexes/{index}.json", manifest["assetIndex"]["sha1"])
    libraries = []
    for entry in manifest["libraries"]:
        if not wanted(entry):
            continue
        info = entry["downloads"]["artifact"]
        group, artifact, number = entry["name"].split(":")[:3]
        directory = cache / "modules-2/files-2.1" / group / artifact / number / info["sha1"].lstrip("0")
        path = directory / Path(info["path"]).name
        libraries.append(checked(path, info["sha1"]))
    print(f"Verified Minecraft {mc} client and {len(libraries)} official libraries", flush=True)
    jvm = ["--enable-native-access=ALL-UNNAMED"] if mc.startswith("26.") else []
    return [*jvm, "-cp", os.pathsep.join(map(str, libraries + [client])), manifest["mainClass"],
            "--version", mc, "--assetsDir", assets, "--assetIndex", index]


def test_id(name):
    return uuid.UUID(bytes=hashlib.md5(f"OfflinePlayer:{name}".encode()).digest(), version=3)


def stage(args, folder, port):
    shutil.copytree(args.install / "libraries", folder / "libraries")
    mods = folder / "mods"
    mods.mkdir()
    for jar in filter(None, [args.jar, args.fabric_api]):
        staged = Path(shutil.copy(jar, mods))
        require(staged.read_bytes() == jar.read_bytes(), "Jar changed during staging")
        print(jar.name, hashlib.sha256(staged.read_bytes()).hexdigest(), flush=True)
    require("eula=true" in args.eula.read_text().splitlines(), "Expected a disposable accepted EULA")
    shutil.copyfile(args.eula, folder / "eula.txt")
    (folder / "whitelist.json").write_text(json.dumps([{"name": n, "uuid": str(test_id(n))} for n in PLAYERS]))
    (folder / "server.properties").write_text(f"""server-ip={HOST}
server-port={port}
online-mode=false
white-list=true
enforce-secure-profile=false
max-players=2
hardcore=true
spawn-protection=0
view-distance=3
simulation-distance=3
spawn-monsters=false
level-type=minecraft:flat
generator-settings={{"layers":[{{"block":"minecraft:bedrock","height":1}},{{"block":"minecraft:grass_block","height":1}}],"biome":"minecraft:plains"}}
generate-structures=false
level-seed=1701
""")
    if args.fabric_api:
        for name in ("server.jar", "fabric-server-launch.jar"):
            shutil.copyfile(args.install / name, folder / name)
        return ["-jar", "fabric-server-launch.jar"]
    argfile = "win_args.txt" if WINDOWS else "unix_args.txt"
    prefix = "21.1" if args.game == "1.21.1" else args.game
    [path] = (folder / "libraries/net/neoforged/neoforge").glob(prefix + ".*/" + argfile)
    return ["@" + path.relative_to(folder).as_posix()]


def start(java, folder, *args, log="console.log", stdin=subprocess.DEVNULL):
    env = os.environ.copy()
    for key in ["_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "JAVA_TOOL_OPTIONS", "CLASSPATH"]:
        env.pop(key, None)
    with (folder / log).open("wb") as log:
        return subprocess.Popen([java, *args], cwd=folder, env=env, stdin=stdin,
                                stdout=log, stderr=subprocess.STDOUT)


def client(java, folder, port, classpath):
    folder.mkdir()
    (folder / "options.txt").write_text("""version:3955
onboardAccessibility:false
skipMultiplayerWarning:true
joinedFirstServer:true
pauseOnLostFocus:false
enableVsync:false
soundCategory_master:0.0
renderDistance:2
simulationDistance:5
maxFps:15
graphicsMode:0
mipmapLevels:0
tutorialStep:none
""")
    # Distinct local test identities. No launcher accounts or credentials.
    player_id = test_id(folder.name)
    return start(java, folder, "-Xms128m", "-Xmx960m", "-XX:+UseSerialGC",
                 "-XX:ActiveProcessorCount=2", *classpath, "--gameDir", folder,
                 "--username", folder.name, "--uuid", player_id.hex, "--accessToken", "0",
                 "--userType", "legacy", "--width", "360", "--height", "240",
                 "--quickPlayMultiplayer", f"{HOST}:{port}")


def wait_for(process, log, marker, *, player=None):
    end = time.monotonic() + 180
    while time.monotonic() < end:
        text = log.read_text(errors="replace")
        if marker in text:
            return
        if player and any(player in line and "lost connection:" in line for line in text.splitlines()):
            raise RuntimeError(f"{player} disconnected before joining. Check {log}")
        if process.poll() is not None:
            break
        time.sleep(.25)
    raise RuntimeError(f"Missing {marker} in {log}")


def command(server, text):
    server.stdin.write((text + "\n").encode())
    server.stdin.flush()


def read(path):
    return json.loads(path.read_bytes())


def verify(server, log, data):
    [meta] = data.glob("runs/*/metadata.json")
    run = meta.parent
    before = read(meta)
    ids = [str(test_id(name)) for name in PLAYERS]
    require(before["state"] == "ACTIVE" and set(before["participatingPlayers"]) == set(ids), "Join tracking")
    command(server, "kill " + PLAYERS[0])
    wait_for(server, log, "Wipe stats captured and lifetime stats updated")
    wiped = read(meta)
    cause = wiped["wipeCause"]
    require(wiped["state"] == "WIPED" and cause["playerUuid"] == ids[0] and
            cause["playerName"] == PLAYERS[0] and cause["damageSource"] and cause["deathMessage"], "Death details")
    lifetime = data / "lifetime/server.json"
    total = read(lifetime)
    require(read(run / "aggregated.json") == total, "Server aggregate")
    for player in ids:
        snapshot = read(run / f"players/{player}.json")
        require(snapshot["stats"] and snapshot == read(data / f"lifetime/players/{player}.json"), "Player stats")
    require(total["stats"]["minecraft:custom"]["minecraft:deaths"] == 1, "Wrong death count")
    command(server, "kill " + PLAYERS[1])
    wait_for(server, log, "Killed " + PLAYERS[1])
    time.sleep(3)
    require(read(meta) == wiped and read(lifetime) == total and
            log.read_text(errors="replace").count("WORLD WIPE DETECTED") == 1, "Duplicate wipe")
    command(server, "hcautopsy leaderboard postwipe")
    command(server, "hcautopsy run continue verification")
    wait_for(server, log, "Run continued and lifetime stats recalculated")
    require(read(meta)["state"] == "ACTIVE" and read(meta)["continueHistory"][-1]["reason"] == "verification"
            and not lifetime.exists(), "Continuation did not roll back lifetime totals")
    return before["runId"]


def verify_chat(path):
    output = path.read_text(errors="replace")
    for text in ("Hardcore run wiped", "Run leaderboard", "Full post-wipe leaderboard"):
        require(output.count("[HC Autopsy] " + text) == 1, f"Unexpected {text} count in {path}")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--game", choices=LAUNCH, default="1.21.1")
    cli.add_argument("--install", required=True, type=Path, help="Clean Fabric or NeoForge server installation")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--jar", type=Path)
    mode.add_argument("--clean-neoforge", action="store_true",
                      help="Compare vanilla logins on the same installed NeoForge pin with an empty mods folder")
    cli.add_argument("--fabric-api", type=Path, help="Required for Fabric only")
    cli.add_argument("--eula", type=Path, default=ROOT / "build/smoke-run/1.21.1/smokelaunch/hc-autopsy-server-only/eula.txt")
    args = cli.parse_args()
    if args.clean_neoforge and args.fabric_api:
        cli.error("The clean NeoForge control requires an empty mods directory")
    jdk = 25 if args.game.startswith("26.") else 21
    java = Path(os.environ[f"JAVA_HOME_{jdk}_X64"]) / ("bin/java.exe" if WINDOWS else "bin/java")
    classpath = vanilla_classpath(args.game)
    WORK.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(dir=WORK))
    print(run, flush=True)
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    folder = run / "server"
    data = folder / "test-data"
    launch = stage(args, folder, port)
    if args.clean_neoforge:
        require(not any((folder / "mods").iterdir()), "Expected an empty control")
        print("Clean NeoForge login control", flush=True)
    children = []
    try:
        for attempt in range(1 if args.clean_neoforge else 2):
            log = folder / f"server-{attempt}.log"
            server = start(java, folder, "-Xmx2G", "-XX:ActiveProcessorCount=4", f"-Dhcautopsy.dataDir={data}",
                           *launch, "nogui", log=log.name, stdin=subprocess.PIPE)
            children.append(server)
            wait_for(server, log, "Done (")
            require(f"Starting minecraft server version {args.game}" in log.read_text(errors="replace"),
                    "Incorrect server game")
            if attempt == 0:
                for name in PLAYERS:
                    children.append(client(java, run / name, port, classpath))
                    wait_for(server, log, name + " joined the game", player=name)
                    print(name, "joined", flush=True)
                    output = (run / name / "console.log").read_text(errors="replace")
                    require("Reloading ResourceManager: vanilla" in output and
                            f"Connecting to {HOST}, {port}" in output, "Unexpected client configuration")
                time.sleep(4)
                if args.clean_neoforge:
                    require("HC Autopsy initializing" not in log.read_text(errors="replace") and not data.exists(),
                            "Unexpected mod activity in control")
                else:
                    run_id = verify(server, log, data)
            else:
                wait_for(server, log, "Resuming existing run: " + run_id)
            command(server, "stop")
            require(server.wait(timeout=100) == 0, "Server did not shut down cleanly")
        if args.clean_neoforge:
            print("HCAUTOPSY_CLEAN_LOGIN_PASS")
            return
        for name in PLAYERS:
            verify_chat(run / name / "console.log")
        print("HCAUTOPSY_VANILLA_WIPE_PASS", run_id)
    finally:
        for process in children:
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()


if __name__ == "__main__":
    main()
