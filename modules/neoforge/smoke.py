"""Check an unchanged HC Autopsy jar in isolated, installed dedicated servers."""
import argparse
import concurrent.futures
import hashlib
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

MODULE = Path(__file__).resolve().parent
ROOT = MODULE.parents[1]
WORK = Path(os.environ.get("HCAUTOPSY_NEO_WORK", ROOT / "build/neo-matrix")).resolve()
PROFILES = json.loads((MODULE / "profiles.json").read_bytes())
WINDOWS = sys.platform == "win32"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def java_for(game):
    version = 25 if game.startswith("26.") else 17 if game in {"1.20.2", "1.20.3", "1.20.4"} else 21
    return Path(os.environ[f"JAVA_HOME_{version}_X64"]) / ("bin/java.exe" if WINDOWS else "bin/java")


def link_or_copy(source, dest):
    try:
        os.link(source, dest)
    except OSError:
        shutil.copy2(source, dest)


def server_args(folder, install, nf, eula):
    if "eula=true" not in eula.read_text().splitlines():
        raise RuntimeError("Provide an accepted EULA from the disposable test server")
    shutil.copyfile(eula, folder / "eula.txt")
    shutil.copytree(install / "libraries", folder / "libraries", copy_function=link_or_copy)
    (folder / "server.properties").write_text("""server-ip=127.0.0.1
server-port=0
online-mode=false
enforce-secure-profile=false
difficulty=peaceful
spawn-protection=0
view-distance=3
simulation-distance=3
sync-chunk-writes=false
level-type=minecraft:flat
generate-structures=false
generator-settings={"layers":[{"block":"minecraft:bedrock","height":1},{"block":"minecraft:grass_block","height":1}],"biome":"minecraft:plains"}
""")
    args = "win_args.txt" if WINDOWS else "unix_args.txt"
    return [f"@libraries/net/neoforged/neoforge/{nf}/{args}", "nogui"]


def launch(game, label, profile, jar, probe, eula, run, digest, probe_digest):
    nf = profile["runtimes"][game]
    install = WORK / "installed" / game
    folder = run / game
    mods = folder / "mods"
    mods.mkdir(parents=True)
    staged = Path(shutil.copy(jar, mods))
    staged_probe = Path(shutil.copy(probe, mods))
    if sha(staged) != digest or sha(staged_probe) != probe_digest:
        raise RuntimeError("Artifact changed while staging")
    args = server_args(folder, install, nf, eula)
    log = folder / "console.log"
    env = {k: v for k, v in os.environ.items()
           if k not in ("JAVA_TOOL_OPTIONS", "_JAVA_OPTIONS", "JDK_JAVA_OPTIONS", "CLASSPATH")}
    with log.open("wb") as output:
        result = subprocess.run([java_for(game), "-Xmx2G", "-XX:ActiveProcessorCount=4",
                                 "-Dhcautopsy.smokeTest=true", f"-Dhcautopsy.dataDir={folder / 'test-data'}",
                                 f"-Dhcautopsy.smokeMinecraftProfile={game}", f"-Dhcautopsy.smokeGameVersion={game}",
                                 f"-Dhcautopsy.smokeReleaseProfile={label}",
                                 "-Dhcautopsy.smokeInstallSet=neoforge-server-only", *args],
                                cwd=folder, stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,
                                timeout=240, env=env)
    text = log.read_text(errors="replace")
    passed = (result.returncode == 0 and sha(staged) == digest and sha(staged_probe) == probe_digest
              and valid_log(text, game, nf, label))
    if not passed:
        print(game, f"exit={result.returncode} log={log}", flush=True)
    return passed


def valid_log(text, game, pin, label):
    return bool(re.search(rf"(?<![\d.]){re.escape(pin)}(?![.\d])", text)
            and re.search(rf"Starting minecraft server version {re.escape(game)}(?:\s|$)", text)
            and "HCAUTOPSY_SERVER_SMOKE_TEST_PASS" in text
            and f"gameVersion={game} releaseProfile={label} installSet=neoforge-server-only" in text
            and "deathMixin=true commandRegistered=true commandsExecuted=true functionalAssertions=true" in text
            and "Server stopping - cleaning up run manager" in text
            and not any(issue in text for issue in ("Mixin apply failed", "InvalidMixinException",
                                                     "InjectionError", "Failed to select mixin config")))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", choices=PROFILES)
    parser.add_argument("--release", action="store_true",
                        help="Test the complete release profile and export its report and console logs")
    parser.add_argument("--games", nargs="+", help="Subset of exact game labels")
    parser.add_argument("--eula", type=Path, default=ROOT / "build/smoke-run/1.21.1/smokelaunch/hc-autopsy-server-only/eula.txt")
    parser.add_argument("--jobs", type=int, default=1)
    args = parser.parse_args()
    profile = PROFILES[args.profile]
    games = args.games or list(profile["runtimes"])
    if set(games) - profile["runtimes"].keys() or len(set(games)) != len(games):
        parser.error("Expected distinct game labels from the selected profile")
    output = MODULE / "build" / args.profile
    if args.release:
        if profile.get("release") is not True or args.games:
            parser.error("Release smoke requires an enabled profile and all dedicated servers")
        key = f"neoforge-{args.profile}"
        directory = ROOT / "build/release" / key
        [jar] = directory.glob("*.jar")
        if not jar.name.startswith(f"hc-autopsy-neoforge-mc{args.profile}-") or jar.name.endswith("-candidate.jar"):
            parser.error(f"Expected the NeoForge release jar in {directory}")
        evidence = ROOT / "build/smoke-logs" / key
        evidence.mkdir(parents=True, exist_ok=True)
        (evidence / "report.json").unlink(missing_ok=True)
    else:
        [jar] = (output / "libs").glob(f"hc-autopsy-neoforge-mc{args.profile}-*-candidate.jar")
    digest = sha(jar)
    probe = output / "probes/hc-autopsy-installed-test.jar"
    probe_digest = sha(probe)
    WORK.mkdir(parents=True, exist_ok=True)
    run = Path(tempfile.mkdtemp(prefix="smoke-", dir=WORK))
    print(run, jar.name, digest, flush=True)

    def check(game):
        side = "server"
        try:
            ok = launch(game, args.profile, profile, jar, probe, args.eula, run, digest, probe_digest)
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as exc:
            print(game, side, str(exc)[:300], flush=True)
            ok = False
        log = run / game / "console.log"
        if args.release and log.exists():
            shutil.copyfile(log, evidence / f"{game}-{side}.log")
        print(time.strftime("%H:%M:%S"), game, side, "PASS" if ok else "FAIL", flush=True)
        return {"minecraft": game, "neoforge": profile["runtimes"][game], "side": side, "passed": ok}

    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(check, games))
    report = {"profile": args.profile, "sha256": digest, "probe_sha256": probe_digest, "checks": results}
    (run / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    if sha(jar) != digest or sha(probe) != probe_digest or not all(item["passed"] for item in results):
        raise SystemExit(1)
    if args.release:
        shutil.copyfile(run / "report.json", evidence / "report.json")


if __name__ == "__main__":
    main()
