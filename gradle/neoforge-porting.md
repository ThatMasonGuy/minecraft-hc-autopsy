# NeoForge server port

The root wrapper selects an independent ModDevGradle 2.0.150 build with
`-p modules/neoforge`. The module reads the root group and version.
It compiles src/main/java directly, including the original ServerPlayer.die
mixin. Commands, joins, server start and stop delegate to HCAutopsy. The
only path supplied by each loader is its config directory for first-run
migration. The existing app-data root and JSON schema remain shared.

[NeoForge IDs](https://docs.neoforged.net/docs/1.21.1/gettingstarted/modfiles/)
cannot contain a hyphen, so the JavaFML ID is hcautopsy. Fabric keeps
hc-autopsy. The command, logger, icon path, stores and disk names stay as
before. The entrypoint targets dedicated servers and checks the old physical
side field for older loaders without the annotation filter. No custom
network protocol, client entrypoint, registries or required client assets.

## Original overlap test

Compile on JDK 21 with release 17. Run the server on 21. The original
1.21.1-only candidate used NeoForge 21.1.268. Its release flag was false.
It ran the shared 26 JUnit tests and the jar checks. Reproduce the
[stock-client test](smoke-tests.md#stock-1211-clients) by passing an
installed 1.21.1 server and the candidate path, omitting Fabric API.

~~~powershell
.\gradlew.bat -p modules/neoforge build --project-cache-dir .gradle/neo-build --no-daemon
python -B scripts/vanilla_wipe.py --install $neoServer --jar $jar
~~~

Only the server libraries are copied. No settings, mods or launcher profiles
come from the installation. To isolate a suspected upstream failure, reproduce
the same login on the same pin and Java in a fresh loopback installation with
no HC Autopsy or probe. Keep the failing log and stop promotion until diagnosed.

The 1.21.1 prototype passed on 2026-12-20 using Microsoft JDK 21.
Candidate SHA-256 was 95d7fa37c528518693ad2db806285d3ae62d0b2642b8ac448e38e5a5c9888d4e.
Both vanilla clients saw the automatic summary, winners and manual leaderboard,
only one death counted, both snapshots matched lifetime data, continuation
removed the lifetime total and the same run resumed. The equivalent Fabric
jar after loader separation passed with SHA-256
70c0de4dccf2ca120fa37dab50074e26a0d27878ada90c4d6d04a1ea0dba0d5f.

## Installed dedicated servers

Use the [profile table](../modules/neoforge/profiles.json) as the source
of exact pins. For each game, choose a stable build when available and
record any beta-only lines. The Java 21 anchor builds Java 17 classes.
Use a 17 runtime through 1.20.4, 21 from 1.20.5 through 1.21.11 and
25 for 26.x. Set JAVA_HOME_17_X64, JAVA_HOME_21_X64 and JAVA_HOME_25_X64.
Both metadata formats are generated from one template. The old mods.toml
covers 1.20.2 through 1.20.4. neoforge.mods.toml covers later games.
Each lists exact Minecraft versions and the corresponding loader intervals.

~~~powershell
.\gradlew.bat -p modules/neoforge build installedTestJar "-Pneo_profile=1.20.2-26.4.1" --project-cache-dir .gradle/neo-build --no-daemon
python -B modules/neoforge/prepare.py --profile 1.20.2-26.4.1 --jobs 2
python -B modules/neoforge/smoke.py 1.20.2-26.4.1 --jobs 2
~~~

Preparation verifies each official installer against its published SHA-256
and installs the server under build/neo-matrix. Optionally set the same
HCAUTOPSY_NEO_WORK directory for both scripts to use a local SSD. The launcher copies the EULA
from the disposable 1.21.1 Fabric server by default. Pass --eula with a path
to another accepted test EULA if needed. Each world has a unique data root,
loopback binding, ephemeral port and two mods. The observer records the real
dispatcher and runs the shared checks after 20 ticks. A tick mixin avoids
the NeoForge event package change. Review the console logs and report in
the printed smoke directory. Use --games with space-separated exact versions
only for candidate diagnostics. No graphics session is needed.

## 2026-12-20 candidate evidence

A single 1.21.1-anchored file passed all 24 exact installed servers in
profiles.json, including both metadata formats and all three runtime JDKs.
The candidate SHA-256 was
3e2f7207a1d7ec04424026ee8edf77d759abdc7f20b1de814fccef46b7be672b.
Every server reported the transformed player death method, functional checks
and clean stop. Declaring Mixin 0.8 removed an early loader diagnostic.
Clean controls on 1.21.1 and 26.4.1 started without the mod and rejected
hcautopsy status. The release workflow must repeat the full installed matrix
against each actual release file. Candidate digests are historical only.

## Verify a release file

Only a profile with release set to true can produce an installable release.
Build and test from the repository root. Use a clean release output folder.
The jar uses the root mod_version. The test jar remains under the module build.

~~~powershell
.\gradlew.bat -p modules/neoforge build installedTestJar "-Pneo_profile=1.20.2-26.4.1" -Pneo_release=true --project-cache-dir .gradle/neo-build --no-daemon
python -B modules/neoforge/prepare.py --profile 1.20.2-26.4.1 --jobs 2
python -B modules/neoforge/smoke.py 1.20.2-26.4.1 --release --jobs 2
~~~

The launcher verifies the original and staged hashes on each launch,
requires all games in release mode and exports report.json with the exact
pins and corresponding logs under build/smoke-logs/neoforge-1.20.2-26.4.1.

## Troubleshoot stock-client logins

Use the [empty server comparison](smoke-tests.md#empty-neoforge-login-control)
when a stock client cannot complete configuration. Preserve the failed join
count and the network exception. NeoForge 26.4.1.3-beta exhibited this on
both a release installation and an empty one. A clean launcher smoke pass
alone does not establish reliable vanilla login. Recheck the stock clients
against the next available pin before removing the warning.
