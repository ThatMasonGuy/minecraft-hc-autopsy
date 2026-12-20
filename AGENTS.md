# AGENTS.md

## Fresh Agent Start Here

Read these files before making changes:

1. `AGENTS.md` for workflow rules and verification expectations.
2. `TODO.md` for the current checkpoint, confirmed behavior, and migration plan.
3. `README.md` for the user-facing mod shape and command reference.
4. `COMPATIBILITY.md` for the current supported target, drift points, and
   source compat groups.
5. `gradle/version-profiles/README.md` for the active multi-version profile
   model, Java toolchains, compat overlays, and candidate-vs-supported rules.
6. `gradle/smoke-tests.md` for the local and CI smoke-test gates.
7. `gradle/modrinth-publishing.md` for release notes, secrets, dry runs, and
   guarded publishing.
8. `gradle/modrinth-project-pages.md` for both stores, CLI checks and
   the independent listing workflow.
9. `gradle/compatibility-release-playbook.md` for the compatibility release strategy.
10. `gradle/neoforge-porting.md` and `modules/neoforge/profiles.json` for installed
    servers, loader pins, ModDevGradle and evidence for the shared jar.

If one of these project-process docs is missing, treat the docs foundation as
the active checkpoint and create or update the missing docs before implementation
work. After reading the docs, run `git status --short` before editing. Preserve
any unrelated user changes.

## Project Workflow

- Check the target remote, local changes, branch and toolchains against GitHub
  before starting. Keep commits focused and preserve unrelated work.
- After each major change or implementation step:
  1. Update `TODO.md` with completed work, current state, and next relevant task.
  2. Update `CHANGELOG.md` with repo-facing engineering history.
  3. Update `gradle/release-notes/<mod_version>.md` only when the change is
     user-facing for the release being prepared. Do not put internal-only CI,
     shim, refactor, or docs housekeeping into Modrinth release notes.
  4. Run the appropriate verification command.
  5. Commit the change before starting the next major step.
- Current verification ladder
  - Run `git diff --check` and `git diff --cached --check` for every change.
  - Use Python 3.11+ and run `python -B -m unittest discover -s scripts`.
    Check edited workflows with actionlint.
  - Default Fabric build is `.\gradlew.bat build --no-daemon --console=plain`.
    Select a Fabric profile with `"-Pminecraft_version_profile=<profile>"`.
  - Run `.\gradlew.bat buildAllVersions verifySmokeTestMatrix --no-daemon --console=plain`
    plus the independent [NeoForge build](gradle/neoforge-porting.md#verify-a-release-file)
    for shared code, resources, profiles, metadata or packaging.
  - Full Fabric validation is `.\gradlew.bat ciValidation --no-daemon --console=plain`.
    `publishModrinthDryRun` runs the supported Fabric publish gate and writes
    the local plan. Also run the installed NeoForge release gate. Rehearse
    both stores with `dry_run=true` before any release.
- Before any Modrinth publish or dry-run publish for a new `mod_version`, add a
  concise per-release note file at `gradle/release-notes/<mod_version>.md`.
  This file is the Modrinth changelog for that version. Do not rely on the full
  `CHANGELOG.md` or the whole `## Unreleased` section for Modrinth uploads.
- Keep the shared project-page copy in `gradle/modrinth-project-pages.md`. Version
  publishing uploads jars and per-version changelogs only; it does not update
  the project summary, description body, gallery, categories, or other
  page-level metadata.
- After a real Modrinth publish succeeds, create an annotated Git tag for the
  released `mod_version`, using `v<mod_version>` such as `v1.0.0`. The tag must
  point at the exact commit used by the successful publish workflow, not a later
  docs-only or metadata-only follow-up commit.
- After pushing the release tag, create a GitHub Release from that tag. Use one
  GitHub Release per `mod_version`, even when Modrinth has multiple
  profile-suffixed versions for that mod version. Link the Modrinth project and
  published Modrinth version ids instead of making GitHub the primary download
  surface.
- Keep the active `gradle/release-notes/<mod_version>.md` file updated as
  user-facing changes accumulate for that Modrinth release. Put internal build,
  shim, CI, docs, and migration details in `CHANGELOG.md` and `TODO.md`
  instead.
- If multiple major changes happen in one session, stop between each major
  boundary to update `TODO.md`, update `CHANGELOG.md`, verify, and commit.
- Keep commits focused. Do not bundle unrelated Gradle migration, compatibility
  shims, docs cleanup, and publishing work into one commit.
- Before editing or committing, check `git status --short` and preserve any user
  changes that are unrelated to the current task.

## Local vs GitHub Validation

- Use targeted profile builds for loader-specific work. Pushes and PRs
  exercise both builds and offline tests. Keep full launch matrices in
  manual workflows. Validation workers must never receive author secrets.
- Launch the same packaged jar on every exact claimed dedicated server.
  Verify runtime pins, injected death handler, command execution, saved
  state, lifetime rollback, clean shutdown and the file hash. Keep probes
  outside shipping jars. Repeat [stock client tests](gradle/smoke-tests.md)
  after gameplay or loader changes. Use isolated test data and no live webhook.
- Use [the guarded manual workflow](gradle/modrinth-publishing.md) for uploads
  unless explicitly asked for a local Modrinth publish. Keep publishing,
  merging and page writes separate and explicitly authorized. Test write
  paths with mocks. Public reads need no author credentials.
- Run `python -B scripts/sync_modrinth_page.py` and
  `python -B scripts/sync_curseforge_page.py` to compare the shared copy.
  Report unexpected differences. CurseForge summary is check-only.

## Major Change Boundaries

Examples of major boundaries for this project:

- Baseline cleanup or metadata correction.
- Documentation and planning foundation.
- Gradle version-profile foundation.
- Java toolchain and CI workflow changes.
- Resource expansion for Minecraft, Java, Fabric Loader, Fabric API, and Mixin
  compatibility metadata.
- Server lifecycle, player join, command, wipe detection, stats snapshot, or
  world-path compatibility shims.
- Minecraft `26.x` remap vs non-remap build lane.
- Smoke-test launcher automation.
- Installed NeoForge servers, loader metadata and beta pins.
- Modrinth and CurseForge publishing automation.
- Project listing sync and manual dispatch guards.
- Release promotion from candidate to supported profiles.

## Current Direction

- Preserve the dedicated-server contract and one shared implementation of
  Hardcore wipe detection, vanilla stat capture, commands, summaries,
  leaderboards, optional Discord notifications and lifetime recalculation.
  Keep the existing config path, app-data migration and JSON schema unless
  an explicit migration is added and documented.
- Keep official Minecraft names and `src/main/java` for shared gameplay.
  Isolate Fabric and NeoForge wiring in `src/fabric` and `modules/neoforge`.
  Fabric retains `hc-autopsy`. JavaFML uses `hcautopsy`. No client entrypoint,
  client mixins, custom networking or required client install.
- Aim for the fewest proven files per loader. The current profiles are
  Fabric `1.20-1.21.11` (remapped), `26.1-26.4.1` (official names) and
  NeoForge `neoforge-1.20.2-26.4.1`. See [compatibility](COMPATIBILITY.md)
  for exact games and gaps. Extend a compatible range and retest before
  splitting. Require evidence of a compile, metadata or runtime break.
- Fabric supported and candidate lists select filenames. Use `profile_id`
  for the output folder and Modrinth suffix. NeoForge selectors prefix the
  JSON range with `neoforge-` and require `release: true`. Keep runtime-only
  profiles and probes out of release selection. Do not infer new patches.
- Support stable Minecraft releases only. Check new game IDs against Mojang's
  release manifest. Exclude snapshots, pre-releases and release candidates
  from profiles, metadata, server tests and both stores. Use exact versions
  on both loaders and require the same labels on both stores. Beta NeoForge
  builds are allowed when a stable game requires them.
- Critical compatibility surfaces are official-name `ServerPlayer#die`,
  `DamageSource` death-message/source/attacker APIs, player UUID/name access,
  server lifecycle events, server play connection events, server command
  registration, `CommandSourceStack` permission checks, text click/hover style
  APIs, `MinecraftServer` world-path and world-data APIs, `LevelResource`,
  stat saves, Mixin compatibility levels, Fabric metadata expansion, and the
  Minecraft `26.x` Java/non-remap lane.
