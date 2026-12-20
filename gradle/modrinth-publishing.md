# Publishing HC Autopsy jars

Use `.github/workflows/modrinth-publish.yml` for both [Modrinth](https://modrinth.com/mod/hc-autopsy)
(`4eBkeUAl`) and [CurseForge](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy)
(`1866986`). Both accept the same tested server bytes. Only Fabric requires
Fabric API (`P7dR8mSH` and numeric `306612`). The publisher never edits project
pages. See [the separate listing guide](modrinth-project-pages.md).

## Rehearsal

Use Python 3.11+ and the [server validation guide](smoke-tests.md). Prepare
`gradle/release-notes/<mod_version>.md` with player-facing changes. Run from the root.

```powershell
python -B -m unittest discover -s scripts
.\gradlew.bat publishModrinthDryRun --no-daemon --console=plain
gh workflow run modrinth-publish.yml --ref main -f destination=both -f dry_run=true
gh run list --workflow modrinth-publish.yml --limit 3
```

The Gradle command tests supported Fabric profiles locally, writes
`build/modrinth/upload-plan.json` and makes no store requests. The manual
workflow defaults to all releases and a dry run. Use a review branch ref for a
rehearsal. Set `release_profiles` to a comma-separated selection if needed.

| Selector | Modrinth suffix | Games |
| --- | --- | --- |
| `1.20-1.21.11` | `+mc1.20-1.21.11` | 19 stable Fabric |
| `26.1-26.4.1` | `+mc26.1-26.4.1` | 7 stable Fabric |
| `neoforge-1.20.2-26.4.1` | `+neoforge-mc1.20.2-26.4.1` | 24 stable NeoForge |

Use the same exact stable Minecraft releases on both stores. The publisher
rejects prerelease games and missing or ambiguous CurseForge labels before
building. The upload channel applies to the mod itself. A beta NeoForge
pin does not change the release status of the Minecraft game.

The legacy `release_profile` input always selects one supported Fabric profile
for Modrinth only. Leave it blank when using the new inputs. Candidates and
duplicate or unknown names are rejected. `version_type` accepts `release`
(default), `beta` or `alpha`. `requested_status` defaults to `listed`.
`draft` and `unlisted` require `destination=modrinth`.

1. The plan job runs offline tests, checks notes, then reads the CurseForge
   upload catalog with `CURSEFORGE_TOKEN` only if needed. Require unique
   Minecraft line IDs, loader IDs and **Server**. Ignore cross-version types
   1 and 615. Resolve missing or ambiguous labels before proceeding.
2. Each selection builds in a clean job without store credentials. Fabric runs
   its selected Gradle release gate. NeoForge runs the independent module,
   prepares installed servers, tests the release file and writes its plan.
   Check all `validated-<selector>` artifacts. Failure logs are separate.
3. The release job requires every selected validation. It rechecks plans,
   versions, embedded loader metadata, mixins, runtime logs, hashes and notes
   before preparing any uploads. Compare both SHA-512 values per profile in
   `release-report-<attempt>`. CurseForge adds the range to Fabric filenames.
   Confirm the real upload step was skipped and no receipt exists in a rehearsal.

## Verified stable-only rehearsal on 2026-12-20

[Run 50617809698](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698)
used `f1f49cc`, both destinations, all three selectors and `dry_run=true`.
The [release job](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50617809698/job/156193688292)
generated six plans, skipped the upload step and produced no receipts.
The catalog IDs included Fabric 7499, NeoForge 10150 and Server 9639.
Resolve them again at dispatch.

Revalidated [all three jars and 50 launch logs](smoke-tests.md#150-release-rehearsal).
The local rehearsal reproduced all six plans using the resolved IDs.
For each profile both destinations matched on exact stable games (19, 7
and 24), SHA-512, notes and dependency requirements. Replaying all seven
nonempty profile selections for each of three destinations offline produced
21 matching results. A missing version ID blocks the entire selection.
Upload and recovery tests used mocks. No live store changes.

## 1.5.0 release

On 2026-12-21 in Brisbane, [PR #8](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/pull/8) shipped from
[`2a123a4b3bd5e279e1341d41ab0edf19f36eec00`](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/commit/2a123a4b3bd5e279e1341d41ab0edf19f36eec00).
The [main dry run](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50644408358)
produced six plans and no uploads. [The first live attempt](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50646272929)
stopped during validation after a Maven HTTP 429 and a NeoForge 1.21.2
timeout after saving. The release job was skipped. All 24 installed
servers passed locally before a fresh dispatch at the same commit.

The [successful run](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198) passed [all 50 server tests](smoke-tests.md#150-release-verification).
Its six plans matched the dry run. The [release job](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/actions/runs/50647867198/job/156289460203)
published all three server jars to both stores.

| Selector | Modrinth version | CurseForge file |
| --- | --- | --- |
| `1.20-1.21.11` | [xjD7kGGc](https://modrinth.com/mod/hc-autopsy/version/xjD7kGGc) | [10472652](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy/files/10472652) |
| `26.1-26.4.1` | [VKuFA3dt](https://modrinth.com/mod/hc-autopsy/version/VKuFA3dt) | [10472653](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy/files/10472653) |
| `neoforge-1.20.2-26.4.1` | [fpSOIBKl](https://modrinth.com/mod/hc-autopsy/version/fpSOIBKl) | [10472654](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy/files/10472654) |

Modrinth listed all three releases and CurseForge approved all three
files. The game and loader labels matched the plans. All six downloads
matched the tested bytes. The annotated tag and [GitHub Release](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/releases/tag/v1.5.0)
use the publishing commit. Later [listing changes](modrinth-project-pages.md#live-update-record)
are independent of that tag.

## Authorized release only

After approval, dispatch a fresh run at the current `main` SHA with the
rehearsed selection and explicit `dry_run=false`. Branch runs, reruns and
stale commits fail closed. Keep tokens in this repository's Actions secrets.
The release step alone receives the selected author tokens for uploading.
The existing direct Gradle `publishModrinth` task remains Fabric-only and
requires a token and `-Pmodrinth_confirm_publish=true`. Use it only if
specifically requested. Never commit credentials or print headers.

Inspect `uploaded.txt`, the step summary, public file IDs, labels, hashes and
CurseForge review status. A submitted file can still await approval. After a
successful authorized Modrinth publish, tag its exact workflow head SHA with
an annotated `v<mod_version>` tag and push that tag. Create one GitHub Release
per mod version, linking the project and published version IDs. Record the run,
commit, file IDs and approval state in TODO and CHANGELOG.

## Recover a missing upload

Never rerun a whole live job. Check public and pending files first, especially
after a timeout or rejection. The script stops at the first failure without
redirects or retries. It records each returned ID immediately and refuses
existing Modrinth version numbers. Inspect CurseForge manually for duplicates.
Select only missing profiles and the missing destination.

For a completed `main` run with listed Modrinth files but missing CurseForge
files, reuse the exact validated bytes. Rehearse first, substituting the real
run ID and missing selectors.

```powershell
gh workflow run modrinth-publish.yml --ref main -f dry_run=true -f destination=curseforge -f modrinth_run_id=<run-id> -f release_profiles=neoforge-1.20.2-26.4.1
```

The workflow checks the repository, event, source job outcomes and an allowlist
of publisher/docs-only differences. It downloads that run's validated artifacts
and checks the listed Modrinth loader, versions, primary filename and hash.
Missing artifacts or mismatches block recovery. After separate approval use
the same inputs with a fresh live dispatch. A Modrinth-only retry validates
again and never calls CurseForge. Check equality with any existing store bytes.

## Historical Modrinth releases

Release `1.3.0` was published from commit
`5aeb5e71338ef024e35c8b825a0e538d83594c64` by GitHub Actions run
`27497063024`.

Release `1.4.0` was published from commit
`e1e15ccede53833f781d05cebd906f920c520c6e` by GitHub Actions run
`28090111826`.

Release `1.2.1` was published from commit
`f2d78fa95d2b7eff5fe2192b9aa542c86eb0327c` by GitHub Actions run
`27429181718`.

Release `1.2.0` was published from commit
`5d5c9d28a247d71cc9b5906c620a0480a3b628d6` by GitHub Actions run
`27090442427`.

Release `1.1.0` was published from commit
`8bebff4c76a764ae49ed9d237b5eac5d6fa50bd1` by GitHub Actions run
`27086049479`.

Release `1.0.0` was published from commit
`504a625dff156ac5689a806c991d3fbd677def56` by GitHub Actions run
`26956796078`.

Published Modrinth versions:

- `1.4.0+mc1.20-1.21.11`: `v0ZZSbOU`
- `1.4.0+mc26.1-26.3-snapshot-1`: `jYjUmqCJ`
- `1.3.0+mc1.20-1.21.11`: `EY25dRsh`
- `1.3.0+mc26.1-26.2-pre-3`: `ouw0TJqM`
- `1.2.1+mc1.20-1.21.11`: `OubGKHg0`
- `1.2.1+mc26.1-26.2-pre-3`: `HPDTTcI3`
- `1.2.0+mc1.20-1.21.11`: `aTPKOz6I`
- `1.2.0+mc26.1-26.2-pre-3`: `WO6HnQEM`
- `1.1.0+mc1.20-1.21.11`: `O1UvL8GT`
- `1.1.0+mc26.1-26.2-pre-3`: `ytzyFHiY`
- `1.0.0+mc1.20-1.21.11`: `N4AixEjM`
- `1.0.0+mc26.1-26.2-pre-3`: `KdsBXXNZ`
