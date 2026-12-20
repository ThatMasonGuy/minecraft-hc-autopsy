# Minecraft Version Profiles

This directory contains the multi-version profile metadata used by Gradle.
The default Fabric development profile is `1.21.11`. Supported Fabric release profiles
are `1.20-1.21.11` and `26.1-26.4.1`.

## Goal

Build profiles should keep one source tree while letting Gradle swap Minecraft,
Fabric Loader, Fabric API, Loom, Java, metadata, and optional compatibility
source overlays.

Profiles are release compatibility groups. A profile does not have to be one
exact Minecraft patch version; it can represent one compiled jar that is tested
and published for several compatible Minecraft versions.

Exact smoke runtime profiles, such as `1.20.1.properties`, are different from
release profiles. They exist so the smoke launcher can boot the exact Minecraft
runtime claimed by a release profile. These smoke-only profiles are now present
for all currently claimed runtime versions. Do not add them to
`supported_minecraft_version_profiles` or `candidate_minecraft_version_profiles`
unless we intentionally decide to publish more jars.

## Profile Lists

The current `gradle.properties` model uses:

```properties
minecraft_version_profile=1.21.11
supported_minecraft_version_profiles=1.20-1.21.11,26.1-26.4.1
candidate_minecraft_version_profiles=
```

Only keep a profile supported while it builds, verifies metadata, passes binary
runtime checks, and has passing launcher smoke records for every listed game
version.

## Stable Minecraft releases only

Check every new game ID against the [Mojang manifest](https://piston-meta.mojang.com/mc/game/version_manifest_v2.json).
Only entries with `type=release` qualify. Do not add snapshots, pre-releases
or release candidates. The build and publisher reject nonnumeric game
labels. The stable-only rule applies to Minecraft. Beta NeoForge builds
can still serve stable games, and Loom build versions are independent.

The two Fabric profiles compile once each against 1.20 and 26.2. Gradle
generates an exact `=version` predicate per game from `modrinth_game_versions`.
This keeps even prereleases between two stable patches out of the jar.
Both stores must offer every game in that list.

See the [NeoForge guide](../neoforge-porting.md) for its independent build.

## NeoForge profiles

The independent [profile JSON](../../modules/neoforge/profiles.json) maps a
range to a compile `anchor`, Java bytecode level, `release` flag and ordered
game-to-loader `runtimes`. Only `release: true` is selectable in the shared
publisher. The selector is `neoforge-` followed by that range. A game needs
its own tested runtime entry even when the jar and loader line stay the same.
The root Fabric profile lists never select NeoForge files.

## Fabric profile fields

```properties
profile_id=1.20-1.21.11
minecraft_version=1.20
modrinth_game_versions=1.20,1.20.1,1.20.2,1.20.3,1.20.4,1.20.5,1.20.6,1.21,1.21.1,1.21.2,1.21.3,1.21.4,1.21.5,1.21.6,1.21.7,1.21.8,1.21.9,1.21.10,1.21.11
compat_group=1.20-1.21.11
loader_version=0.18.4
loom_version=1.14-SNAPSHOT
fabric_api_version=0.83.0+1.20
java_version=17
unobfuscated_minecraft=false
```

- `profile_id` is the release output folder and Modrinth version suffix.
- `minecraft_version` is the compile anchor used by Loom and mappings.
- `modrinth_game_versions` is the exact set of stable Minecraft releases
  used for Fabric metadata, dedicated-server validation and both stores.
- `compat_group` selects any version-specific source overlay.
- `java_version` selects the Java compile release and generated Mixin
  compatibility level.
- `unobfuscated_minecraft=true` is expected only for Minecraft `26.x` profiles
  that use the non-remapping Loom plugin.

## Fabric commands

Show the active profile:

```powershell
.\gradlew.bat printVersionProfile --no-daemon --console=plain
```

List supported and candidate profiles:

```powershell
.\gradlew.bat listVersionProfiles --no-daemon --console=plain
```

Build the active profile:

```powershell
.\gradlew.bat build --no-daemon --console=plain
```

Build and collect the active profile jar:

```powershell
.\gradlew.bat buildRelease --no-daemon --console=plain
```

Build every supported profile:

```powershell
.\gradlew.bat buildAllVersions --no-daemon --console=plain
```

`buildValidationVersions` also exists and currently builds the supported
profiles plus any configured candidate profiles. Passing that task is still a
compile and package check. Promotion also requires launcher evidence.

Run the dedicated server gates with

```powershell
.\gradlew.bat verifySmokeTestMatrix
.\gradlew.bat smokeTestSupportedServers
.\gradlew.bat smokeTestValidationServers
.\gradlew.bat publishValidation
.\gradlew.bat ciValidation
```

## Compatibility Source Layout

Compatibility-specific code should live under:

```text
src/compat/<compat_group>/main/java/
src/compat/<compat_group>/main/resources/
```

Keep shared behavior in `src/main/java`. Add compatibility sources only for
target-specific server APIs that cannot compile across the intended range.
