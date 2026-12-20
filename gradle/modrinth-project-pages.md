# HC Autopsy project listings

Keep the summary and description in sync on [Modrinth](https://modrinth.com/mod/hc-autopsy)
(`4eBkeUAl`) and [CurseForge](https://www.curseforge.com/minecraft/mc-mods/hc-autopsy)
(`1866986`). The [file workflow](modrinth-publishing.md) publishes the
jars and their changelogs. Listing changes use a separate
[manual workflow](../.github/workflows/sync-store-pages.yml). The project
icon is `src/main/resources/assets/hc-autopsy/icon.png`.

The copy below matches the released Fabric listing. Keep it intact during
the 1.5.0 review. Revisit the summary, opening paragraphs, audience and
install instructions only when a live multi-loader listing is requested.

## Sync the listings

Use the Summary and Description below as the source for both stores.
The [shared parser](../scripts/store_page.py) requires exactly one Summary,
Description and Live Update Record heading, in that order. The short summary
fits on one line of up to 256 characters. The body includes everything
after Description up to Live Update Record, including the feedback link.
Keep instructions here and verification history below the public copy.

From the repository root, check the working tree with Python 3.11 or newer.
These commands need no author credentials. They exit zero on a match and
report differences or errors with a nonzero exit code.

```powershell
python -B scripts/sync_modrinth_page.py
python -B scripts/sync_curseforge_page.py
```

If a listing differs, check the project identity and review the difference.
For a requested edit, update the copy here first. Check version claims against
[the compatibility table](../COMPATIBILITY.md) and get the change committed
and reviewed. Local commands include uncommitted edits.

### Push the CurseForge description

**Check first.** With the reviewed copy on `main`, run the following from
this checkout using the GitHub CLI. This selects only project `1866986`.

```powershell
gh workflow run sync-store-pages.yml --ref main -f destination=curseforge -f apply=false
```

[Verify this run](#verify-the-result). Stop if it matches, the identity
check fails or the read fails. The short summary is check-only. If only
that field differs, report it separately. An authorized summary edit uses
[General in the author portal](https://authors.curseforge.com/#/projects/1866986/general).

**Authorized description push only.** Use this command only when the owner
has requested a live update and the long description differs as expected.
It leaves the short summary, Modrinth, files and version notes untouched.

```powershell
gh workflow run sync-store-pages.yml --ref main -f destination=curseforge -f apply=true
```

**Local alternative for the same authorized push.** From a clean checkout
matching `origin/main`, run `python -B scripts/sync_curseforge_page.py --apply`
in place of the GitHub dispatch. Choose one write path. Always verify the result.

### Run both commands from GitHub

The [manual workflow](../.github/workflows/sync-store-pages.yml) defaults
to checking both stores. For Modrinth alone use `destination=modrinth`.

```powershell
gh workflow run sync-store-pages.yml --ref main -f destination=both -f apply=false
```

GitHub [requires the workflow on the default branch](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#workflow_dispatch).
It runs the offline tests first. Both read checks run even if Modrinth
reports drift. Pushes, PRs and releases never dispatch this workflow.

For a separately authorized update, select only the affected stores and
set `apply=true`. Writes require a new dispatch on the current `main` commit.
Modrinth runs first when both are selected. Its failure stops the CurseForge
write. If the second store fails, the first change may already be live.
For an authorized Modrinth-only edit from a clean checkout of `origin/main`,
the local alternative is `python -B scripts/sync_modrinth_page.py --apply`.

### Verify the result

Use the exact run URL printed by `gh workflow run`. Replace `<run-id>` with
the numeric ID in that URL. Check the commit and inspect the logs even when
a check fails.

```powershell
gh run watch <run-id> --exit-status
gh run view <run-id> --json headSha,conclusion,url,jobs
gh run view <run-id> --log
```

- Confirm the expected SHA. Check that the chosen steps ran and the others
  were skipped. The CurseForge-only run must skip the live Modrinth step. Look for
  `CurseForge 1866986 summary and rendered description match modrinth-project-pages.md`
  and, when selected, `Modrinth 4eBkeUAl summary and body match modrinth-project-pages.md`.
- After an edit, repeat the read-only check for both stores. A successful
  HTTP response alone cannot verify an edit. A verified description with
  a different short summary still produces a failed CurseForge check.
  Record the date, commit, run URL and result under Live Update Record.
- After a timeout, rejection or stale read, check the live state before
  doing anything else. Allow for moderation and up to an hour of
  [CFWidget caching](https://cfwidget.com/). Repeat the check with
  `apply=false` or use a direct read key. Never replay a write to verify it.
  Resolve any remaining drift before a new authorized dispatch for just
  the affected store.

### Recover after a partial update

If Modrinth succeeded and CurseForge failed, check both without author
credentials. Wait for cached text to expire and verify the remaining drift.
Only after new approval, target just the outstanding store. A changed
CurseForge summary must be handled separately. Save both check URLs.

### Credentials and request details

| Command | Compares | Authorized changes | Author secret |
| --- | --- | --- | --- |
| [Modrinth](../scripts/sync_modrinth_page.py) | Exact summary and Markdown | [PATCH](https://docs.modrinth.com/api/operations/modifyproject/) changed fields only | `MODRINTH_TOKEN` |
| [CurseForge](../scripts/sync_curseforge_page.py) | Summary and rendered HTML | Long description only | `CURSEFORGE_TOKEN` |

Each store step receives its own author secret only for a requested write.
Locally the scripts consult the environment, then the ignored root `.env`,
only when a supported field needs writing. Keep secrets out of command
arguments, logs and Git. Neither script follows redirects or retries writes.

The default CurseForge read uses CFWidget without credentials. To use
[direct reads](https://docs.curseforge.com/rest-api/#get-mod-description),
set `CURSEFORGE_CORE_API_KEY` in the environment or as a separate Actions
secret. This read key goes only to `api.curseforge.com`. The comparison
checks level-two headings, paragraphs, bullets, bold text, inline code and
link targets. Preserve line wraps in this copy and test any new formatting.

The [community-tested description endpoint](https://github.com/btwonion/mc-readme-sync/actions/runs/34520295906)
is undocumented in the [CurseForge upload guide](https://support.curseforge.com/support/solutions/articles/9000197321-curseforge-upload-api).
The command sends one `POST` to
`https://minecraft.curseforge.com/api/projects/1866986/update-project`
with `X-Api-Token` and one multipart field named `metadata`. Its JSON contains
only `description` (the Markdown body) and `descriptionType` (`markdown`).
The command reads the rendered result back and reports summary drift separately.

## Summary

Hardcore death stats, run history, and player leaderboards for Fabric servers. Optional Discord wipe summaries.

## Description

What happened when your Hardcore Minecraft run ended? HC Autopsy logs the first player death as a wipe, saves the death details and snapshots every player’s vanilla stats. Compare runs and lifetime totals after a server reset without digging through old saves or chat logs.

After each wipe, the mod posts an in-game summary and category-coloured leaderboards for playtime, blocks broken, damage taken, damage dealt and diamond ore mined. A Discord webhook can optionally post the results too. HC Autopsy runs on the dedicated Fabric server only; players do not need a client mod.

## Features

- Persistent Hardcore wipe history across server resets
- First-death wipe detection for active runs
- Death message, damage source, attacker, player, and world metadata
- Raw vanilla player stat snapshots for complete stat fidelity
- Stores per-run metadata, per-player snapshots, aggregated run totals, and
  cached player names
- Maintains lifetime player and server totals across wiped runs
- In-game wipe summary and post-wipe stat leaderboard after stat capture
  completes
- `/hcautopsy` commands for status, run history, cached players, player totals,
  server totals, and lifetime leaderboards
- Operator/console-safe tools for continuing a wiped run, recalculating
  lifetime totals, reloading config, broadcasting full post-wipe leaderboards,
  and testing Discord webhooks
- Optional Discord webhook notifications for wipe summaries and category-colored
  post-wipe leaderboards
- Automatic post-wipe awards for playtime, blocks broken, damage taken, damage
  dealt, and diamonds mined
- Launcher-agnostic app-data storage with first-launch migration from the old
  `config/hc-autopsy/` folder
- Defensive config/data loading and atomic writes for persisted HC Autopsy data
- Server-only install; no client mod required

## Good for

- Hardcore Fabric servers
- Challenge and limited-life runs
- Community worlds with seasonal resets
- Post-wipe stat review
- Comparing lifetime playtime, deaths, distance walked, and jumps
- Calling out the run's biggest post-wipe stat winners
- Rebroadcasting full post-wipe rankings to game chat and Discord
- Long-term server history
- Discord communities that want automatic wipe summaries
- Players who want the receipts after a run goes wrong

## Install note

Install Fabric Loader, Fabric API, and the HC Autopsy jar that matches your
Minecraft version.

HC Autopsy is designed for server-side use. Install it in the dedicated Fabric
server `mods` folder. It does not need to be installed on players' clients.

HC Autopsy stores config and run history outside launcher-local `.minecraft`
folders:

- Windows: `%APPDATA%\TempestStudios\HC-Autopsy\`
- macOS: `~/Library/Application Support/TempestStudios/HC-Autopsy/`
- Linux: `$XDG_DATA_HOME/tempest-studios/hc-autopsy/` or
  `~/.local/share/tempest-studios/hc-autopsy/`

On first launch, existing `config/hc-autopsy/` data is copied to the new
app-data folder when the new folder is empty. Old files stay in place as a
backup.

## Feedback and feature requests

Is your Minecraft version missing, or is there a feature you’d like to see?
[Open a GitHub issue](https://github.com/ThatMasonGuy/minecraft-hc-autopsy/issues/new). Include the mod name and Minecraft version so I can look into it.

## Live Update Record

- 2026-12-20. Migrated the original HC Autopsy copy from `7c6dd7b`.
  The one-line summary and full Markdown including line breaks compare
  exactly before and after parsing. Public reads matched the exact Modrinth text and the
  CurseForge summary and rendered body through CFWidget. Live writes
  remain unverified. The new workflow needs a separate merge to `main`
  before the two hosted read checks. Record their run URLs, SHAs, results and
  the skipped Modrinth step in the CurseForge-only run here.
