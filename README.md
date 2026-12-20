# HC Autopsy

HC Autopsy tracks Hardcore Minecraft deaths, player stats, leaderboards, and run
history on a dedicated Fabric or NeoForge server. Players do not need a client install.

It treats the first death in a world as a wipe event, captures full player stat
snapshots, stores run metadata to disk, and builds lifetime aggregates so you
can answer questions like:

- Who ended the run?
- How long did the world last?
- What did the server accomplish across all hardcore attempts?

## Downloads

- **HC Autopsy:** [Modrinth](https://modrinth.com/mod/hc-autopsy/versions) · [CurseForge](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy/files)

Choose by loader and exact Minecraft version. The most recent published files
are Fabric 1.4.2. This branch prepares 1.5.0, including NeoForge and Minecraft
26.4.1. Check the store file list for availability.

## Features

- Detects the first player death as the run wipe
- Records who died, the death message, damage source, and attacker details
- Snapshots raw vanilla stat JSON from the world's `stats` directory
- Stores per-run metadata, per-player snapshots, aggregated run totals, and a
  persisted player-name cache
- Maintains lifetime player and server totals across wiped runs
- Broadcasts an in-game wipe summary and post-wipe stat leaderboard after stat
  capture finishes
- Provides `/hcautopsy` commands for run status, run history, player lists,
  lifetime totals, and leaderboards
- Allows operator/console admin tools for continuing wiped runs, recalculating
  totals, reloading config, and testing Discord notifications
- Supports optional Discord webhook notifications with wipe summaries and
  category-colored post-wipe leaderboards

## Supported environment for 1.5.0

Both loaders support stable Minecraft releases only. Snapshots, pre-releases
and release candidates are excluded.

| Dedicated server | Minecraft Java Edition | Extra mod |
| --- | --- | --- |
| Fabric | 1.20 through 1.21.11 | Fabric API |
| Fabric | 26.1 through 26.4.1 | Fabric API |
| NeoForge | 1.20.2 through 26.4.1 | None |

Use Java 17 through Minecraft 1.20.4, Java 21 from 1.20.5 through
1.21.11 and Java 25 for 26.x. Some releases only have beta NeoForge
builds. Check the [exact loader pins](modules/neoforge/profiles.json).

On **NeoForge 26.4.1.3-beta**, a vanilla player may disconnect during login
with `Network Protocol Error`. We reproduced this with an empty server too.
See the [multiplayer results](gradle/smoke-tests.md#release-multiplayer-checks-on-2026-12-20).

## Installation

1. Install the dedicated server with your chosen loader. On Fabric, also
   install the matching Fabric API in the server's `mods` directory.
2. Put just the matching HC Autopsy server jar in `mods`. Players can
   join with vanilla clients.
3. Start the server to create the config. Optionally set a Discord webhook
   in the app-data `config.json`.

## How Tracking Works

On server start, HC Autopsy creates or resumes an active run for the current
world. The run id is based on the world name and a timestamp.

When a player dies:

1. The run manager confirms an active tracking run exists.
2. A lock prevents duplicate wipe processing from rapid near-simultaneous
   deaths.
3. The run is immediately marked `WIPED` with captured death metadata.
4. After a short delay, player stat files are captured and persisted.
5. Run-level and lifetime aggregates are updated.
6. An in-game wipe summary and stat leaderboard are broadcast to online
   players.
7. Optional Discord wipe summary and readable leaderboard notifications are
   sent.

Only runs in the `WIPED` state contribute to lifetime totals. If a wiped run is
continued with `/hcautopsy run continue <reason>`, lifetime totals are
recalculated from all remaining wiped runs.

## Commands

Command root:

```text
/hcautopsy
```

Subcommands:

Admin subcommands are available from the server console, command blocks, and
operator-player command sources with command permission level 2 / gamemaster or
higher across the supported compatibility profiles.

```text
/hcautopsy status
```

Shows the active run, world name, state, duration, player count, and wipe cause
when applicable.

```text
/hcautopsy run last
```

Shows the most recent wiped run.

```text
/hcautopsy run list
```

Lists recent runs and makes entries clickable in chat.

```text
/hcautopsy run <id>
```

Shows details for a run. Partial run id matches are supported by the current
implementation.

```text
/hcautopsy run continue <reason>
```

Continues a wiped run and recalculates lifetime totals. Requires admin command
access.

```text
/hcautopsy players
```

Lists cached HC Autopsy player names captured from joins and deaths.

```text
/hcautopsy player <name> totals
```

Shows lifetime totals for an online player or a player in HC Autopsy's persisted
name cache.

```text
/hcautopsy leaderboard playtime
/hcautopsy leaderboard deaths
/hcautopsy leaderboard walked
/hcautopsy leaderboard jumps
```

Shows lifetime leaderboards from wiped-run aggregates.

```text
/hcautopsy leaderboard postwipe
```

Broadcasts the latest wiped run's full post-wipe leaderboards in game chat and
queues Discord leaderboard embeds when Discord is configured. Requires admin
command access.

```text
/hcautopsy server totals
```

Shows server lifetime totals across wiped runs.

```text
/hcautopsy recalc
```

Recalculates lifetime totals from all wiped runs. Requires admin command
access.

```text
/hcautopsy config reload
```

Reloads the app-data `config.json` without restarting the server. Requires
admin command access.

```text
/hcautopsy discord test
```

Queues a Discord test notification when Discord notifications and a webhook URL
are configured. Requires admin command access.

## Data Files

Data is stored under a fixed Tempest Studios app-data folder:

```text
Windows: %APPDATA%\TempestStudios\HC-Autopsy\
macOS:   ~/Library/Application Support/TempestStudios/HC-Autopsy/
Linux:   $XDG_DATA_HOME/tempest-studios/hc-autopsy/ or ~/.local/share/tempest-studios/hc-autopsy/
```

On first launch, existing launcher-local data from `config/hc-autopsy/` is
copied into the app-data folder when the app-data folder does not already
contain HC Autopsy data. Old files are left untouched as a backup.

Files and directories:

- `config.json` - Discord and snapshot timing configuration
- `runs/<world>__<timestamp>/metadata.json` - run metadata and wipe state
- `runs/<world>__<timestamp>/players/<uuid>.json` - raw vanilla stat snapshots
- `runs/<world>__<timestamp>/aggregated.json` - aggregated run stats
- `lifetime/player-names.json` - cached player UUID/name mappings
- `lifetime/players/<uuid>.json` - per-player lifetime totals
- `lifetime/server.json` - server-wide lifetime totals

Run IDs are generated as:

```text
<sanitized-world-name>__yyyyMMdd-HHmmss
```

## Configuration

Generated config:

```json
{
  "discordWebhookUrl": "",
  "discordNotificationsEnabled": true,
  "statSaveDelayMs": 500
}
```

Fields:

- `discordWebhookUrl`: Discord incoming webhook URL. Leave blank to disable
  actual sends.
- `discordNotificationsEnabled`: keep `true` when using Discord notifications.
- `statSaveDelayMs`: extra delay before stat snapshot capture after server-side
  stat saves complete. Negative values are clamped to `0`.

Do not commit real Discord or Modrinth tokens. Local secret files such as `.env`
are intentionally ignored.

## Development

The default Fabric profile is 1.21.11. Use the root wrapper with Java 25 and
JDKs 17, 21 and 25 available. The root Gradle tasks below cover Fabric.
The [NeoForge guide](gradle/neoforge-porting.md) covers the separate
ModDevGradle build and installed servers. Both compile `src/main/java`. Test
observers are separate jars. Only the file for the selected loader and
game under `build/release/<profile_id>/` belongs on the server.

Run the fast build and offline checks used on pushes and PRs with Python 3.11+.

```powershell
python -B -m unittest discover -s scripts
.\gradlew.bat buildAllVersions verifySmokeTestMatrix --no-daemon --console=plain
.\gradlew.bat -p modules/neoforge build installedTestJar -Pneo_release=true "-Pneo_profile=1.20.2-26.4.1" --project-cache-dir .gradle/neo-build --no-daemon --console=plain
```

For a single Fabric version, inspect the active profile, build it and run a
focused dedicated-server test. The final command below runs every supported
Fabric server and creates the local Modrinth plan.

```powershell
.\gradlew.bat printVersionProfile --no-daemon --console=plain
.\gradlew.bat buildRelease --no-daemon --console=plain
.\gradlew.bat smokeTestSelectedServers "-Phcautopsy_smoke_profiles=1.20-1.21.11" "-Phcautopsy_smoke_game_versions=1.21.11" --no-daemon --console=plain
.\gradlew.bat publishModrinthDryRun --no-daemon --console=plain
```

The [manual release workflow](gradle/modrinth-publishing.md) runs both
loaders on every exact server, checks the tested files and prepares Modrinth
and CurseForge plans. Its default mode is a dry run. Candidate profiles and
test fixtures stay out of uploads. The [listing commands](gradle/modrinth-project-pages.md)
compare public copy separately and default to read-only.

```powershell
python -B scripts/sync_modrinth_page.py
python -B scripts/sync_curseforge_page.py
```

## Project Structure

- `scripts/` - stock client tests, publishing and listing commands
- `src/smoke/java/` - shared server assertions for the two test observers
- `modules/neoforge/` - NeoForge entrypoint, packaging and test launcher
- `src/fabric/java/` - Fabric entrypoint and event wiring
- `src/main/java/tempeststudios/hcautopsy/HCAutopsy.java` - shared initialization and server callbacks
- `src/main/java/tempeststudios/hcautopsy/lifecycle/RunManager.java` - run
  lifecycle and wipe orchestration
- `src/main/java/tempeststudios/hcautopsy/mixin/ServerPlayerMixin.java` -
  server-player death hook
- `src/main/java/tempeststudios/hcautopsy/persistence/PersistenceManager.java`
  - disk I/O and aggregates
- `src/main/java/tempeststudios/hcautopsy/command/CommandRegistry.java` -
  `/hcautopsy` command tree
- `src/main/java/tempeststudios/hcautopsy/notification/DiscordNotifier.java` -
  webhook sender
- `src/main/java/tempeststudios/hcautopsy/stats/WipeLeaderboardBuilder.java` -
  post-wipe leaderboard builder

## Project Docs

- `AGENTS.md` - fresh-agent workflow, verification ladder, and checkpoint rules
- `TODO.md` - current state, migration roadmap, and compatibility backlog
- `CHANGELOG.md` - repo-facing engineering history
- `COMPATIBILITY.md` - source-read compatibility risk map and profile strategy
- `gradle/compatibility-release-playbook.md` - reusable compatibility-group
  pipeline plan
- `gradle/version-profiles/README.md` - profile metadata model
- `gradle/smoke-tests.md` - launcher smoke-test gate
- `gradle/modrinth-publishing.md` - guarded publishing rules
- `gradle/modrinth-project-pages.md` - public copy and sync guide for both stores
- `gradle/neoforge-porting.md` - installed server tests and the shared NeoForge jar

## License

HC Autopsy is licensed under `LGPL-3.0-or-later`. The repository includes the
LGPL text in `LICENSE` and the GPL v3 text referenced by LGPL in
`LICENSE-GPL-3.0`.
