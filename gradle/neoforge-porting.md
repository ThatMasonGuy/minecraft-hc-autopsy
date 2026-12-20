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
