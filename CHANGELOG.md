# Changelog

All notable repo-facing changes should be recorded here. Keep Modrinth-facing
release notes in `gradle/release-notes/<mod_version>.md`.

## Unreleased

## 1.5.0 - 2026-12-21

- Published from `2a123a4b3bd5e279e1341d41ab0edf19f36eec00` in
  [run 50647867198](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198)
  after main rehearsal 50644408358. All 50 launches passed in each run.
  Modrinth listed `xjD7kGGc`, `VKuFA3dt` and `fpSOIBKl`. CurseForge approved
  `10472652`, `10472653` and `10472654`. Verified all six downloads, updated
  the [evidence index](gradle/smoke-tests.json) and created the annotated
  tag and [GitHub Release](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/releases/tag/v1.5.0).

- Synchronized both summaries and descriptions from `fd583bc`. Used the
  CLI for both descriptions and Modrinth's summary, and CurseForge General
  for its short summary. Cached reads delayed verification. Once fresh,
  [both stores](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50656950531)
  matched the shared text. [CurseForge alone](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50656978699)
  also passed with Modrinth skipped. Each change was submitted once.

- Prepared a shared 1.5.0 summary and installation guide for Modrinth and
  CurseForge. Checked the original pages on main, the CurseForge-only
  dispatch, command examples and the rendering of all 27 new blocks.

- Prepared the 1.5.0 release documentation. Kept the empty NeoForge
  server comparison in the test record and the installation instructions
  focused on the mod. Rechecked the three builds and original store text.

- Verified the stable-only matrix at f1f49cc in run 50617809698. All 50 server
  launches passed, the six dry-run plans matched locally, and the loader
  predicates excluded 231 non-release Minecraft IDs. Repeated both Fabric
  stock-client checks. The NeoForge file remained byte-identical.

- Limited 1.5.0 to stable Minecraft releases. Derived both Fabric jars' exact
  predicates from their game lists, retired snapshot and pre-release profiles,
  removed the CurseForge exception and added rejection tests. Kept NeoForge
  beta pins where required for stable games.

- Recorded the successful 1.5.0 two-store rehearsal at 3f4f5bf with exact pins, 51 server results, matching Windows and Linux bytes, six plans and no uploads.

- Added an empty NeoForge login control and recorded stock-client and legacy storage results. Recorded the NeoForge 26.4.1.3-beta control in the test results.

- Updated the repository workflow and operating guides for shared gameplay, separate loader builds, controlled publishing and independent listing checks.

- Added independent CLI checks and a guarded manual workflow for the two project pages, preserving both public fields and testing updates against mocks.

- Recorded the absent CurseForge 26.3-snapshot-1 label. Kept the server test and Modrinth label while requiring every stable game on both stores.

- Added server-only Modrinth and CurseForge release planning, validation and recovery with mock upload tests. Kept the original Fabric-only Gradle path.

- Prepare 1.5.0 with two Fabric jars and one NeoForge jar, per-release notes and hashes in Fabric plans.

- Verify one Java 17 NeoForge jar across 24 installed servers and extend stock-client wipe checks to 26.4.1.

- Add a combined 26.x Fabric candidate, exact 26.4.1 runtime and per-launch jar hash checks.

- Build a server-only NeoForge 1.21.1 prototype from shared code and verify a two-client wipe through restart.

- Isolate Fabric callbacks and move smoke fixtures out of the server mod jar.

- Add a stock-client Hardcore wipe and restart regression test against the packaged Fabric server.

## Earlier changes after 1.4.0

- Replace redundant version and download footers in Modrinth descriptions with a GitHub issue link for missing versions and feature requests.

- Clarify HC Autopsy’s public feature summary and installation details in the canonical Modrinth copy and README.

- Record the shipped plain-type icon assets as the source for Modrinth project icons. Existing mod files and galleries are unchanged.

- Replace project and embedded icons with deterministic plain typography.

### Fixed

- Adapt Minecraft 26.4 command strings and dynamic server suggestions to its native serializable descriptors, retaining legacy Brigadier types and suggestion callbacks.
- Use native gamemaster command requirements to avoid the Minecraft 26.4 command-tree rejection of arbitrary predicates; preserve legacy compatibility.

### Added

- Recorded the registered command tree from Fabric’s registration event for Minecraft 26.4, where `Commands.getDispatcher` was removed.
- Extended dedicated-server smoke assertions to check persisted fixture stats, leaderboard winners, successful continuation and lifetime rollback.
- Prepared a candidate compatibility profile for Minecraft 26.3 and 26.4 and exact server runtime profiles; pending functional smoke validation.

### Changed

- Recorded the completed `1.4.0` Modrinth publish, GitHub validation, live
  project-page sync, and GitHub Release details.

## 1.4.0 - 2026-06-24

### Added

- Added the `26.1-26.3-snapshot-1` supported profile for Minecraft `26.1`,
  `26.1.1`, `26.1.2`, `26.2`, and `26.3-snapshot-1` on the existing `26.x`
  compat group.
- Added exact smoke runtime profiles for Minecraft `26.2` and
  `26.3-snapshot-1`.
- Added Modrinth-facing release notes for `1.4.0`.

### Changed

- Bumped `mod_version` to `1.4.0` for the Minecraft `26.2` final and
  `26.3-snapshot-1` compatibility release.
- Promoted the 26.x publish profile from `26.1-26.2-pre-3` to
  `26.1-26.3-snapshot-1` after the same 26.x jar passed dedicated-server smoke
  testing on `26.1`, `26.1.1`, `26.1.2`, `26.2`, and `26.3-snapshot-1`.
- Refreshed the 26.x lane to Fabric Loader `0.19.3`, Fabric API
  `0.153.0+26.2` for the compile anchor and `0.153.1+26.3` for the snapshot
  smoke runtime, Loom `1.17-SNAPSHOT`, and Gradle `9.5.1`.
- Completed the local `1.4.0` Modrinth dry-run gate with all supported
  dedicated-server smokes passing and a two-entry upload plan for
  `1.4.0+mc1.20-1.21.11` and `1.4.0+mc26.1-26.3-snapshot-1`.
- Published HC Autopsy `1.4.0` to Modrinth through GitHub Actions workflow run
  `28090111826`, which repeated all 24 supported dedicated-server smokes with
  `commandsExecuted=true`.
- Published Modrinth version `v0ZZSbOU` for `1.4.0+mc1.20-1.21.11` and
  `jYjUmqCJ` for `1.4.0+mc26.1-26.3-snapshot-1`.
- Tagged the exact publish commit as `v1.4.0` and created the GitHub Release.
- Updated the live Modrinth project page from `gradle/modrinth-project-pages.md`
  and verified the support-profile copy read back from the API.

## 1.3.0 - 2026-06-14

### Added

- Added automatic post-wipe stat leaderboards after the wipe summary in game
  chat and Discord, covering most time played, blocks broken, damage taken,
  damage dealt, and diamonds mined.
- Added `/hcautopsy leaderboard postwipe` to broadcast full latest-wipe
  category rankings in game chat and Discord.
- Added reusable wipe leaderboard report building on top of the existing stat
  aggregation helpers, including category totals and summed diamond ore paths.

### Changed

- Bumped `mod_version` to `1.3.0` and added Modrinth-facing release notes for
  the post-wipe leaderboard feature.
- Improved Discord post-wipe leaderboard embeds with per-category colors,
  podium fields, compact overflow rank blocks, and cleaned world/run display
  names.
- Trimmed leading `worlds/` / `worlds_` prefixes from player-facing run output
  while preserving persisted run ids and world metadata.
- Tightened the server smoke hook so `/hcautopsy leaderboard postwipe` runs
  against a seeded wiped run with saved player snapshots instead of only
  exercising the no-data path.
- Recorded the completed `1.2.0` Modrinth publish, GitHub validation, GitHub
  Release, and merged-branch cleanup details.
- Recorded the completed `1.2.1` Modrinth publish, GitHub validation, live
  project-page sync, and GitHub Release details.

## 1.2.1 - 2026-06-13

### Added

- Added launcher-agnostic Tempest Studios app-data storage for HC Autopsy
  config, run history, player snapshots, lifetime totals, and player-name
  cache.
- Added guarded first-launch migration from the old launcher-local
  `config/hc-autopsy/` folder when the new app-data folder does not already
  contain HC Autopsy data.
- Added `PlayerMessageCompat` for wipe-summary player message delivery across
  supported runtime method shapes.
- Added intermediary runtime fallbacks to `TextEventCompat` for clickable
  command links and hover text in the remapped `1.20-1.21.11` jar.
- Expanded server smoke verification to exercise wipe-summary broadcast
  construction and server-thread dispatch.
- Added focused tests for app-data path resolution, tracked-data detection, and
  player message compatibility fallbacks.

### Fixed

- Prevented the delayed in-game wipe summary broadcast from crashing wipe
  finalization when player message delivery APIs drift or the server is no
  longer accepting queued tasks.

### Changed

- Bumped `mod_version` to `1.2.1` for the storage migration and wipe-summary
  crash fix patch.
- Updated README, compatibility notes, smoke-test docs, and Modrinth
  project-page source copy for the new app-data storage location.
- Ran a pre-publish symbol audit across every exact supported runtime for
  death handling, player stats, world paths, command output, player messages,
  permissions, and text click/hover events.

## 1.2.0 - 2026-06-07

### Added

- Added `ServerPermissionCompat` so admin command gates work with both the
  legacy integer command-permission API and the `1.21.11+` / `26.x`
  permission-set API.
- Expanded dedicated-server smoke verification to execute representative
  `/hcautopsy` command paths from a server command source.

### Fixed

- Allowed operator-player command sources with command permission level 2 /
  gamemaster or higher to use HC Autopsy admin commands across the supported
  profiles.

### Changed

- Updated README, compatibility notes, smoke-test docs, and Modrinth
  project-page source copy to reflect operator/console admin command support.
- Bumped `mod_version` to `1.2.0` for the command-permission compatibility
  release.

## 1.1.0 - 2026-06-07

### Added

- Added JUnit coverage for stat aggregation and run continuation metadata.
- Added a persisted player-name cache used by offline player total lookups,
  player-name suggestions, and wipe summary display names.
- Added `/hcautopsy players` to list cached player names.
- Added lifetime leaderboards:
  - `/hcautopsy leaderboard playtime`
  - `/hcautopsy leaderboard deaths`
  - `/hcautopsy leaderboard walked`
  - `/hcautopsy leaderboard jumps`
- Added admin commands for lifetime recalculation, config reload, and Discord
  webhook testing:
  - `/hcautopsy recalc`
  - `/hcautopsy config reload`
  - `/hcautopsy discord test`
- Added an in-game wipe summary broadcast after stat capture completes.

### Fixed

- Prevented `/hcautopsy run continue <reason>` from racing against delayed wipe
  stat capture and re-adding continued runs to lifetime totals.
- Changed wipe stat capture to honor configured `statSaveDelayMs` and wait for
  server-thread stat saves before reading vanilla stat JSON.
- Honored `discordNotificationsEnabled` when deciding whether webhook sends are
  configured.
- Made config and run metadata loading more tolerant of malformed JSON.
- Switched config, metadata, stat snapshot, aggregate, and lifetime stat writes
  to atomic file replacement.
- Sorted run lists by metadata start time instead of lexical run id order.
- Expanded dedicated-server smoke verification to check expected `/hcautopsy`
  subcommands.
- Removed local Gradle 10 deprecation warnings from release verification and
  smoke task wiring.

### Changed

- Bumped `mod_version` to `1.1.0` for the additive hardening and in-game tools
  release.
- Updated README, Fabric metadata description, selected smoke-test examples,
  and Modrinth project-page source copy for the expanded feature set.
- Updated the live Modrinth project summary and description body from the
  committed project-page source copy.
- Recorded local `1.1.0` release-prep validation and dry-run upload-plan
  evidence in the project process docs.
- Updated repository and Fabric metadata licensing to `LGPL-3.0-or-later`.
- Rewrote the Modrinth project summary and description source copy to match the
  Lifetime Stat Tracker project-page style.
- Updated Fabric metadata contact links to the Modrinth project and GitHub
  source repository.
- Updated the live Modrinth project title, summary, description, license,
  source URL, issue URL, and server/client support metadata.
- Updated GitHub About description, topics, and homepage URL.
- Rewrote the `v1.0.0` GitHub Release notes in the Lifetime Stat Tracker
  format, with Modrinth version links and validation workflow links.

## 1.0.0 - 2026-06-05

### Added

- Added `.env` to `.gitignore` so local publishing secrets and Modrinth tokens
  stay outside version control.
- Added `AGENTS.md` with checkpoint, verification, and release workflow rules
  adapted from the Lifetime Stat Tracker compatibility pipeline.
- Added the initial project documentation foundation for the planned
  multi-version migration:
  - `README.md`
  - `TODO.md`
  - `COMPATIBILITY.md`
  - `gradle/compatibility-release-playbook.md`
  - `gradle/version-profiles/README.md`
  - `gradle/smoke-tests.md`
  - `gradle/modrinth-publishing.md`
  - `gradle/modrinth-project-pages.md`
  - `gradle/release-notes/README.md`
- Added Gradle version-profile files for the default development `1.21.11`
  profile, the supported broad `1.20-1.21.11` profile, the supported
  `26.1-26.2-pre-3` profile, and fallback candidate/probe compatibility
  groups:
  - `1.20-1.21.11`
  - `1.20-1.20.4`
  - `1.20.5-1.21.10`
  - `1.20.5-1.21.11`
  - `26.1-26.2-pre-3`
- Added profile helper tasks: `printVersionProfile`, `listVersionProfiles`,
  `buildRelease`, `buildAllVersions`, and `buildValidationVersions`.
- Added `TextEventCompat` to bridge chat click/hover event construction across
  the `1.20` text API and the `1.21.11+` / `26.x` record-style event API.
- Added release metadata verification to `buildRelease`.
- Added a `smokelaunch` module and server-only smoke tasks for supported,
  validation, and selected Minecraft profile launches.
- Added exact smoke runtime profiles for the Minecraft versions claimed by the
  release profiles.
- Added `gradle/smoke-tests.json` and recorded passing dedicated-server smoke
  results for every exact Minecraft runtime claimed by the supported release
  profiles.
- Added GitHub Actions workflows for manual candidate smoke validation and
  guarded Modrinth dry-run/publish validation.
- Added guarded Modrinth upload-plan tasks, `publishValidation`,
  `prepareModrinthUploads`, `publishModrinthDryRun`, and `publishModrinth`.
- Added Modrinth-facing `gradle/release-notes/1.0.0.md`.

### Changed

- Changed Gradle to load Minecraft, Fabric Loader, Fabric API, Loom, Java,
  metadata, and server-only compat overlays from the active version profile.
- Aligned the Gradle wrapper distribution with the donor pipeline at Gradle
  `9.4.0` so the `26.x` Loom `1.16-SNAPSHOT` profile can configure.
- Changed `settings.gradle` to select the active Loom version before plugin
  resolution.
- Changed Fabric and Mixin metadata to expand Minecraft, Java, Fabric Loader,
  and Mixin compatibility values from the active profile.
- Promoted the fewest-artifact shape to the supported release list:
  `1.20-1.21.11` plus `26.1-26.2-pre-3`.
- Normalized the current `1.21.11` build to official/Mojang mappings with
  `loom.officialMojangMappings()`.
- Changed the current Fabric metadata to server-only by declaring
  `environment: "server"` and keeping only the main entrypoint and server mixin
  config.
- Migrated current Minecraft imports and calls to official-name APIs including
  `ServerPlayer#die`, `CommandSourceStack`, `Commands`, `Component`,
  `ChatFormatting`, `LevelResource.PLAYER_STATS_DIR`, and
  `ServerPlayer#getStats().save()`.
- Changed `/hcautopsy player <name> totals` online lookup to use
  `PlayerList#getPlayerByName`, which is available across the current
  compatibility anchors.
- Replaced the placeholder Fabric icon with the final HC Autopsy icon.
- Kept the original icon image tracked as `assets/source/HC_Autopsy.jpg`.

### Removed

- Removed the no-op client entrypoint, client mixin config, client source tree,
  split client Loom source set, and unused template server mixin.

### Documented

- Documented that the default development profile is `1.21.11`, while
  supported release profiles now target Minecraft `1.20` through
  `26.2-pre-3`.
- Documented the proposed compatibility-group profile map for Minecraft `1.20`
  through `26.2-pre-3`.
- Documented HC Autopsy's current server-side runtime shape, data paths,
  command surface, Discord webhook config, and compatibility risk surfaces.
- Documented the server-only product decision and the required removal of
  client entrypoints, client mixins, client source sets, and client smoke gates
  during the migration.
- Documented local source and `javap` compatibility findings for the
  official-name server API surface used by the donor pipeline.
- Documented that profile builds, smoke launcher automation, and guarded
  Modrinth publishing are implemented.
- Documented that the two-artifact supported release shape passes local
  compile, release-jar metadata probes, and GitHub Actions dedicated-server
  smoke validation run `26953422031`.

## 1.0.0 Current Baseline

### Current Behavior

- Detects the first player death in a run through a server-player death mixin.
- Records wipe cause metadata and marks the active run as wiped.
- Snapshots vanilla stat JSON from the world's `stats` directory.
- Stores run metadata, per-player run snapshots, run aggregates, lifetime
  player totals, and server lifetime totals under `config/hc-autopsy/`.
- Provides `/hcautopsy` commands for status, run history, run continuation, and
  player/server totals.
- Sends optional Discord webhook notifications for wipes.

### Build

- Current Gradle setup builds profile-driven server-only Fabric jars. The
  supported release profiles are `1.20-1.21.11` and `26.1-26.2-pre-3`.

### Release

- Published to Modrinth project `4eBkeUAl` by GitHub Actions workflow run
  `26956796078`.
- Published `1.0.0+mc1.20-1.21.11` as Modrinth version `N4AixEjM`.
- Published `1.0.0+mc26.1-26.2-pre-3` as Modrinth version `KdsBXXNZ`.
- Tagged the exact publish commit
  `504a625dff156ac5689a806c991d3fbd677def56` as `v1.0.0`.
- Created the GitHub Release for `v1.0.0`.
