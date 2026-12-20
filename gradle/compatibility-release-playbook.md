# Extending HC Autopsy compatibility

The goal is to cover every tested dedicated server with the fewest files.
The [current matrix](../COMPATIBILITY.md) has two Fabric files and one
NeoForge file. A release profile selects one compile anchor. Every advertised
game must pass on the same packaged jar. Keep historical probes out of uploads.

## Establish the baseline

1. Verify the remote, branch, status, toolchains, supported selectors and
   latest published versions. Preserve unrelated edits. Record the starting
   commit, runtime pins, artifacts and a reproduction before changing code.
2. Check [Mojang releases](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json),
   [Fabric Loader](https://meta.fabricmc.net/v2/versions/loader),
   [Fabric API](https://api.modrinth.com/v2/project/P7dR8mSH/version)
   and the [NeoForge catalog](https://maven.neoforged.net/releases/net/neoforged/neoforge/).
   Use only Minecraft IDs with `type=release` in the Mojang manifest.
   Exclude snapshots, pre-releases and release candidates. Beta NeoForge
   builds can serve stable games. Document unavailable games and beta pins.
   Require all supported labels on both stores.
3. Reproduce first death, rejection of the second death and restart with
   [two vanilla clients](smoke-tests.md#stock-1211-clients). Inspect chat,
   snapshots, lifetime totals and continuation. Keep test data isolated. If
   a failure occurs, compare a clean installation of the same runtime.

## Extend before splitting

- Fabric uses [profile files](version-profiles/README.md) and exact runtime
  files. Retain the existing anchor if possible. Create a candidate before
  replacing a supported profile. Extend the exact claims and metadata together.
  Verify the remap boundary, Fabric API, Loader and Java on every game.
- NeoForge uses [one independent project](neoforge-porting.md) and one root
  wrapper. Add the pin to an experimental range with `release: false`.
  Check both TOML variants, Java bytecode versus game JVM, loader intervals,
  physical side and installed servers. Test the full range before promotion.
- Keep gameplay in `src/main/java`. Preserve the death mixin, JSON schema,
  data migration, command permissions, server lifecycle, join tracking and
  Discord behavior. Isolate event bus and config discovery by loader.
  No custom network or client mod is required. Add small adapters only
  where compile errors or runtime behavior show the need.
- Separate files only for a proven incompatibility. Record the failed
  combined attempt, first failing game and reason. Remove superseded
  selectors when a wider profile passes. Preserve old evidence in Git.

## Verify the actual release

1. Keep `TODO.md` and `CHANGELOG.md` current at each focused commit. Reserve
   `gradle/release-notes/<mod_version>.md` for player changes. One root
   `mod_version` feeds both loaders. Keep it unchanged for tooling alone.
2. Run [the fast checks](../README.md#development) with Java 17, 21 and 25.
   Validate resources, entrypoints, dependencies, command tests and the
   absence of test classes. The push/PR build has no author secrets.
3. Run the [server gates](smoke-tests.md). Fabric records runtime versions
   and SHA-512 per log. NeoForge verifies staged hashes and exports every
   pin and result. Require the observer to check the death injection,
   functional assertions, persistence and clean stop. Repeat stock tests
   without the observer for gameplay or loader changes.
4. Use [the publishing guide](modrinth-publishing.md) to rehearse both stores.
   Check every selected filename, game, loader, side, dependency, note and
   pair of hashes. Keep the workflow URL and exact revision with the results.
   A real upload requires separate authorization. Verify both public results
   and use destination-only recovery if an upload is missing.
5. Use [the listing guide](modrinth-project-pages.md) separately. Compare
   both pages with read-only commands. Review drift before any authorized
   correction. A jar release leaves listing fields untouched.

## Reuse on another server mod

The [Bigger Boats implementation](https://github.com/ThatMasonGuy/minecraft-bigger-boats/tree/a386b2ac1252035540c19233896a891e4d5ff36b)
and [Lifetime Stat Tracker listing work](https://github.com/ThatMasonGuy/minecraft-limetime-stat-tracker/tree/5a4ab560069eb4e46945080cd0ceba67633d3fbe)
informed this sequence. Start with the next mod's own behavior and installation
rules. Recheck its IDs, public copy, configuration, mappings and release
credentials. Prove the nearest loader overlap with a real action before
expanding. Derive the file count and side labels from that mod's evidence.
