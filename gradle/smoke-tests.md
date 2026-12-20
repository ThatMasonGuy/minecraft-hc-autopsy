# Smoke Test Matrix

Automated checks run on dedicated Fabric and [installed NeoForge servers](neoforge-porting.md#installed-dedicated-servers).
In both cases a separate observer verifies the injected method on ServerPlayer,
checks the actual registered command tree, exercises persistence, rankings and
continuation, then requests shutdown. Real clients run separately.

The smoke matrix records launcher smoke-test status for each release
compatibility profile. A profile is publishable only after the packaged jar has
launched on every exact Minecraft version listed by that profile.

## Status Meanings

- `pass`: this exact profile jar has launched on this exact Minecraft version.
- `pending`: the profile builds, but this Minecraft version still needs smoke
  testing.
- `fail`: this Minecraft version has been tested and currently fails.

For Fabric, only profiles listed in `supported_minecraft_version_profiles` are publishable.
Profiles listed in `candidate_minecraft_version_profiles` must stay unpublished
until every exact runtime they claim has passing smoke evidence.

## Primary Server Smoke

HC Autopsy is server-only, so the dedicated-server smoke test is the launcher
gate.

Each automated dedicated-server smoke launch should:

- install the packaged release jar and the separate observer built by `fabricProbeJar` or `installedTestJar`
- require `deathMixin=true` for the transformed ServerPlayer class
- launch the exact dedicated Minecraft server runtime
- use an isolated smoke run directory with accepted EULA and low-cost
  `server.properties`
- reach the server tick loop
- verify `/hcautopsy` is registered
- verify the expected `/hcautopsy` subcommands are registered
- on modern permission APIs, verify public access stays public, while a source with no permissions cannot use administrator commands
- execute representative `/hcautopsy` command paths from a server command
  source, including admin-gated commands and the post-wipe leaderboard
  broadcast command
- exercise wipe-summary and post-wipe leaderboard broadcast construction and
  server-thread dispatch
- verify server-generated completions from registered player and run-ID argument providers
- assert saved fixture wipe cause, player snapshots, exact lifetime totals and leaderboard rankings
- execute the continuation command against a synthetic wiped active run and assert the persisted active state and lifetime rollback
- verify config and persistence initialization
- verify an active run was created or resumed
- log a clear pass marker such as `HCAUTOPSY_SERVER_SMOKE_TEST_PASS`
- exit cleanly

## Install Sets

- `hc-autopsy-server-only`: jar installed on a dedicated Fabric server
- `neoforge-server-only` uses an installed NeoForge server with no Fabric API

## Fabric commands

```powershell
.\gradlew.bat verifySmokeTestMatrix
.\gradlew.bat smokeTestSupportedServers
.\gradlew.bat smokeTestValidationServers
.\gradlew.bat smokeTestSelectedServers "-Phcautopsy_smoke_profiles=1.20-1.21.11" "-Phcautopsy_smoke_game_versions=1.21.11"
.\gradlew.bat smokeTestSupported
.\gradlew.bat smokeTestValidation
.\gradlew.bat publishValidation
.\gradlew.bat ciValidation
```

Dedicated-server smoke should not require `xvfb`.

The evidence index for both loaders is tracked in

```text
gradle/smoke-tests.json
```

For NeoForge, run the separate [installed release commands](neoforge-porting.md#verify-a-release-file).
Every release pin must pass. The launcher saves `<game>-server.log` and one
`report.json` with the mod hash, probe hash and per-game results. The joint
[publishing workflow](modrinth-publishing.md) reads both formats, verifies
the packaged metadata and checks the file hashes before producing store plans.

## 1.5.0 release verification

On 2026-12-21 in Brisbane, the [main rehearsal](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50644408358)
and [release](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198) both tested [`2a123a4`](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/commit/2a123a4b3bd5e279e1341d41ab0edf19f36eec00).
Each passed all 50 launches. The [evidence index](smoke-tests.json)
links each released game to the final validation job by ID.

- [Fabric 1.20 through 1.21.11](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198/job/156284858968) passed 19 launches.
- [Fabric 26.1 through 26.4.1](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198/job/156284858956) passed seven.
- [NeoForge 1.20.2 through 26.4.1](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198/job/156284858924) passed 24.

The [uploaded files](modrinth-publishing.md#150-release) matched the
three hashes below. Recheck the exact bytes and logs for each new release.

## 1.5.0 release rehearsal

The [stable Minecraft dry run](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698)
passed on 2026-12-20 at [`f1f49cc`](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/commit/f1f49ccdfb2583bac47550a46d9c07c5a5a1d891).
The [19-game Fabric job](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698/job/156188486594),
[7-game Fabric job](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698/job/156188486633)
and [24-game NeoForge job](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698/job/156188486574)
produced 50 dedicated-server pass markers. The same 50 launches passed
locally. All three jars matched between Windows and GitHub Actions,
including the push and draft PR builds. Each server verified the injected
death method, commands, saved state, functional assertions and clean stop.

The [evidence index](smoke-tests.json) records each game, loader and JDK.
Gradle reads the Fabric records. The independent installed NeoForge gate
reads [profiles.json](../modules/neoforge/profiles.json) and generates a new
report on each run. See [multiplayer results](#release-multiplayer-checks-on-2026-12-20)
for the stock-client tests and empty server control. The following SHA-512
values apply to the rehearsal and the published 1.5.0 files.

```text
1.20-1.21.11
708605d3a98042d34c154076dad1f28a8d526e60a0c2eb4c115dda43bb2263f5aab319b2aab64e3ac7ffd2d9c8012df64d5ad06d9b65e24aeb869af7ad0d06a4

26.1-26.4.1
d435b04690cf46a45db2dab65e65b818106ac5523bbe85556a7815ae32f67fd3eac47050f5299c14c7860b92a8bb24cf42a82387787567407689d6b84fbc21b9

neoforge-1.20.2-26.4.1
e4f243bab2a4475f09084750fc76c016b297b2f8919124822e083b66df442f842a4691475f01917ebceba4bba229bacd27ab58f4c5582d93e88afd975285027d
```

## Checking stable-only game metadata

The [Mojang manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json)
listed 26 releases and 231 non-release IDs after 1.19.4
through 26.4.1 on 2026-12-20. Only `type=release` qualified. These are metadata checks,
separate from the 50 server launches.

- Read `depends.minecraft` from each built Fabric jar. Use Fabric Loader's
  `McVersionLookup.getRelease` and `normalizeVersion` for each manifest ID,
  then check whether any packaged `VersionPredicate` accepts it. Loader
  0.18.4 accepted all 19 stable 1.x releases and rejected 161 other IDs.
  Loaders 0.19.3 and 0.20.1 each accepted the seven stable 26.x games and
  rejected the other 70, including `26.3-snapshot-1` and `26.2-pre-3`.
- Read the two Minecraft dependency ranges from the NeoForge jar.
  Check the same manifest IDs using Maven `VersionRange.containsVersion`
  with `DefaultArtifactVersion` from the installed servers. The rules in
  `mods.toml` accepted 1.20.2 through 1.20.4. The rules in
  `neoforge.mods.toml` accepted the remaining 21 stable games.
  Neither accepted any non-release game.
- Compared with [the earlier rehearsal](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50613037769),
  the only changed jar entries were the Fabric Minecraft predicates.
  NeoForge's file was byte-identical. The prior 51-launch matrix included
  a snapshot and is superseded.

## Profile evidence

Each exact launch records its runtime pins and tested SHA-512 in
HC_AUTOPSY_ARTIFACT. Use the actual release workflow logs for upload evidence.
Historical records for superseded Fabric profiles do not select release files.

Smoke logs should be written under:

```text
build/smoke-logs/<profile>/<game_version>/<install_set>.log
```

Run directories should be isolated under:

```text
build/smoke-run/
```

Smoke launches set `hcautopsy.dataDir` to a directory inside the smoke run so
app-data storage checks do not touch the user's real Tempest Studios data
folder.

## Promotion Rule

After a future candidate profile passes required smoke testing on every version
in `modrinth_game_versions`, update its matrix records to `pass`. To make that
profile publishable, move it from `candidate_minecraft_version_profiles` to
`supported_minecraft_version_profiles`, then run the full release validation.

## Stock 1.21.1 clients

Run the selected 1.21.1 Fabric server smoke first. The test needs its disposable
EULA, JAVA_HOME_21_X64 and the Loom 1.21.1 client, libraries and asset index
(downloadAssets in the smokelaunch project if missing). Prepare a clean
Fabric server with the official installer, Loader 0.18.4 and server.jar.
Pass the matching Fabric API 0.116.12+1.21.1 file separately.

~~~powershell
python -B scripts/vanilla_wipe.py --install $server --fabric-api $api --jar $jar
~~~

Two small muted stock clients use only verified Mojang binaries and synthetic
offline identities on a whitelisted loopback server. No launcher profile or
account is used. The jar, logs, generated Hardcore world and isolated data
directory stay in build/vanilla-wipe. The console kills one player, checks
two snapshots and lifetime totals, kills the other and requires no second
wipe. Both clients must receive the automatic summary, winners and requested
full leaderboard. Continue must reverse the totals and the same run must
resume after restart. Discord is unconfigured.

On 2026-12-20 the 7c6dd7b Fabric 1.4.2 jar passed on Java 21. Its SHA-256 was
41c44cfb931278a1346d5a2558b6670f139ca92e2ec0171746c485137859e601.

The shared assertions live under src/smoke/java. FabricProbe observes the
real command dispatcher and checks the server after 20 ticks. The isolated
Loom launch uses official development names for the observer. Only the
mod in build/release belongs in a server install or store upload. The
stock-client test runs without any probe and covers the production mapping.
If the client asset index changed, refresh it before rerunning the stock test.

~~~powershell
.\gradlew.bat :smokelaunch:downloadAssets "-Pminecraft_version_profile=1.21.1" --no-daemon
~~~

## Stock 26.4.1 clients

The same script accepts --game 26.4.1 with Java 25. Populate the matching
Loom assets and supply a fresh dedicated installation for the same game.
Launch only one loader per test. The client classpath is pinned to Mojang's
executable manifest and each library digest is checked at launch.

~~~powershell
.\gradlew.bat :smokelaunch:downloadAssets "-Pminecraft_version_profile=26.4.1" --no-daemon
python -B scripts/vanilla_wipe.py --game 26.4.1 --install $fabric --fabric-api $api --jar $fabricJar
python -B scripts/vanilla_wipe.py --game 26.4.1 --install $neo --jar $neoJar
~~~

On 2026-12-20 both stock 26.4.1 tests passed the same checks as 1.21.1,
including two client chat logs and restart. The Fabric candidate used
Loader 0.20.1, API 0.170.0+26.4.1 and SHA-256
14a1894d378fccf8c2dc0bdbec1cf838c3da11bd14278935c5fbe6fc786c3305.
NeoForge 26.4.1.3-beta used the [single candidate](neoforge-porting.md#2026-12-20-candidate-evidence).

## Empty NeoForge login control

When vanilla clients disconnect during configuration, keep the failed
server and client logs and repeat on an empty server. Use the same
installed NeoForge libraries, game, JDK and EULA. For example, set
`$neo` to the 26.4.1 installed server directory and run

```powershell
python -B scripts/vanilla_wipe.py --game 26.4.1 --install $neo --clean-neoforge
```

This diagnostic creates a fresh local server with an empty `mods` folder,
starts the same two hash-checked clients in order, then stops the server.
It requires two joins for `HCAUTOPSY_CLEAN_LOGIN_PASS`. A disconnect
fails immediately. Never count an empty control as a wipe test. For
the actual mod, use `--jar` and require `HCAUTOPSY_VANILLA_WIPE_PASS`
without reconnects. No client failures are retried by either command.

## Legacy storage on 1.21.1

On 2026-12-20 the original Fabric 1.4.2 stock-client fixture supplied an
active run with two players and one continuation. In a disposable NeoForge
1.5.0 server, copy that fixture under `config/hc-autopsy` and point
`-Dhcautopsy.dataDir` at a fresh folder. Verify migration and resumption,
issue `hcautopsy status` and stop. Start a fresh Fabric 1.5.0 installation
against the same data folder with a separate legacy copy and an extra
sentinel file. Require resumption without importing the sentinel.

Both installations resumed `world__20261220-195202`. The original, legacy
and destination JSON files stayed byte-identical after both stops. The
six files covered the config, player-name cache, run metadata including
continuation history, aggregate and both player snapshots. No production
save or webhook was used.

## Release multiplayer checks on 2026-12-20

Each test used two stock clients on a fresh loopback Hardcore world, a
server with the local 1.5.0 release file and no test observer, and a
second start against the same data. The passing runs checked two snapshots,
one counted death, no change on a second death, the summary and both
leaderboards in each client log, lifetime rollback and the original run ID.

The Fabric rows use the new stable-only files. The NeoForge rows cover
the unchanged jar from the original rehearsal.

| Game | Server pin | Complete runs / attempts | Passing run ID |
| --- | --- | --- | --- |
| 1.21.1 | Fabric 0.18.4, API 0.116.12+1.21.1 | 1/1 | `world__20261220-211545` |
| 1.21.1 | NeoForge 21.1.268 | 1/1 | `world__20261220-202849` |
| 26.4.1 | Fabric 0.20.1, API 0.170.0+26.4.1 | 1/1 | `world__20261220-211705` |
| 26.4.1 | NeoForge 26.4.1.3-beta | 1/4 | `world__20261220-203706` |

**NeoForge 26.4.1.3-beta control.** The first three release attempts logged a duplicate
`neoforge:vanilla_filter` while handling `ServerboundFinishConfigurationPacket`.
AutopsyOne joined and AutopsyTwo disconnected before join. A separate
empty-mods control on the identical installed pin also lost the second
player during configuration, with `NoSuchElementException` for
`VanillaConnectionNetworkFilter` in `NetworkFilters.cleanIfNecessary`.
This isolates a login failure independent of HC Autopsy. The fourth fresh
attempt passed on the unchanged file with no reconnects after the local
Gradle matrix finished. The timing does not establish a cause.

The earlier candidate also passed. All 42 class files matched the release.
Only the two TOML files differed. Test future pins on an empty server
and with the release jar. The dedicated-server matrix runs without
connected players, so it cannot check client login.
