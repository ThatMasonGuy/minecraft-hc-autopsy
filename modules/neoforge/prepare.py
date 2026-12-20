"""Prepare disposable NeoForge runtimes without using a player's launcher or game directory."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import subprocess
import time
import urllib.request

from smoke import PROFILES, WORK, WINDOWS, java_for


def fetch(path, url, digest, algorithm="sha1"):
    if path.is_file() and hashlib.new(algorithm, path.read_bytes()).hexdigest() == digest:
        return
    if not url.startswith("https://"):
        raise ValueError(url)
    for attempt in range(3):
        try:
            data = urllib.request.urlopen(url, timeout=90).read()
            if hashlib.new(algorithm, data).hexdigest() != digest:
                raise ValueError(f"Checksum mismatch for {url}")
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            return
        except OSError:
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def install(mc, nf):
    directory = WORK / "installed" / mc
    directory.mkdir(parents=True, exist_ok=True)
    url = f"https://maven.neoforged.net/releases/net/neoforged/neoforge/{nf}/neoforge-{nf}-installer.jar"
    digest = urllib.request.urlopen(url + ".sha256", timeout=30).read().decode().strip()
    fetch(directory / "installer.jar", url, digest, "sha256")
    args = "win_args.txt" if WINDOWS else "unix_args.txt"
    target = directory / f"libraries/net/neoforged/neoforge/{nf}/{args}"
    log = directory / "Server.log"
    if target.exists() and log.exists() and "successfully" in log.read_bytes()[-500:].decode(errors="replace").lower():
        return
    with log.open("wb") as out:
        subprocess.run([java_for(mc), "-XX:ActiveProcessorCount=4", "-Djava.awt.headless=true",
                        "-jar", "installer.jar", "--installServer", "."], cwd=directory,
                       stdout=out, stderr=subprocess.STDOUT, timeout=600, check=True)
    if not target.exists():
        raise RuntimeError(f"Missing {target}. Check {log}")
    print(f"Installed {mc} with NeoForge {nf}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=PROFILES)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda pair: install(*pair), PROFILES[args.profile]["runtimes"].items()))


if __name__ == "__main__":
    main()
