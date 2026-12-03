<!--
  Ghost Catalog
  SOM-DOC-11055-v1.0.0
  somacomarchy.cli — the carrier plugin for the somacomarchy
  command (SOM-DOC-11051): the command ships in this tree
  byte-identical, and the panel installs it, repairs it, and
  keeps the plugin current under the fleet update contract.
-->

# CLI

The carrier for the `somacomarchy` command: one command over
the whole fleet — an interactive numbered menu, scriptable
subcommands 1:1 (open / close / check / update / install /
refresh / serve / ryd-serve / ryd-install / preflight /
doctor / mem / list), a `--json` result mode for agents, a
receipted invocation log, and the read / act / sensitive
classes with the agent gate on the sensitive verbs. The
command itself is SOM-DOC-11051 and ships in this tree
unchanged; this plugin is how it gets onto the box and stays
current.

## Install

```
omarchy plugin add https://github.com/SoMaCoSF/omarchy-cli --enable
```

Then open the CLI panel and press **Install / Repair** once:
it runs `bin/cli-install` from this tree, which puts the
command and its `fleet.json` into `~/.local/bin` (a replaced,
differing file is backed up first, as `<name>.bk-<timestamp>`)
and maintains the alias block in `~/.bashrc` (and `~/.zshrc`
where one exists) between its markers — the same installer
discipline as SOM-DOC-11051, idempotent on re-run. Its
`--remove` (the panel's Remove button) deletes the command
and strips the block, restoring the rc files; the command's
invocation log is never touched.

After this plugin itself updates, press Install / Repair
again so the command on the box matches the tree — the
Status tab says plainly when the installed copy is stale.

## Tabs

- **Status** — the command's install state, read from the
  command itself: the installed copy's `--version` answer
  against the version this tree ships, the fleet data beside
  it, and the alias block's standing; plus the Install /
  Repair and Remove buttons.
- **State** — the standard blocks: identity, this plugin's
  update standing under the fleet update contract
  (SOM-DOC-11016) with the fixed authority rule (the repo
  clone fetched in the check run grades; the manifest fetch
  is advisory, and a disagreement is noted, never a veto),
  health, the panel's state footprint, the command's
  invocation count from its own log, and the last verdicts.
- **Docs** — the files this tree ships, read in-panel.

## Records

The panel's own state lives in
`~/.local/state/omarchy/cli-panel` (UI state, the persisted
update check, the update clone cache and backups, and
`verdicts.jsonl`). The command keeps its own state beside
it, in `~/.local/state/omarchy/somacomarchy-cli` — the
append-only `invocations.jsonl` the Records block counts.

## Verbs

| Verb | What it does |
|---|---|
| `bin/somacomarchy` | the command itself (SOM-DOC-11051), byte-identical |
| `bin/cli-install [--remove]` | install / refresh / remove the command + alias block |
| `bin/cli-probe` | one JSON status object for the panel |
| `bin/cli-state get|set` | the panel's own settings |
| `bin/cli-docs list|read` | the Docs seat whitelist |
| `bin/cli-update-check` | the update contract check (one JSON object) |
| `bin/cli-update` | the update contract apply (one verdict line) |
| `bin/cli-restart` | schedule a shell restart after an update |
