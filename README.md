<!--
  Ghost Catalog
  SOM-DOC-11055-v1.0.0
  somacomarchy.cli — the carrier plugin for the somacomarchy
  command (SOM-DOC-11051): the command ships in this tree
  (the 11051 file through 0.1.x; evolved in place at 0.2.0),
  and the panel installs it, repairs it, and keeps the
  plugin current under the fleet update contract.
-->

# CLI

The carrier for the `somacomarchy` command: one command over
the whole fleet — an interactive numbered menu, scriptable
subcommands 1:1 (open / close / check / update / install /
refresh / serve / ryd-serve / ryd-install / preflight /
doctor / mem / list), a `--json` result mode for agents, a
receipted invocation log, and the read / act / sensitive
classes with the agent gate on the sensitive verbs. The
command itself is SOM-DOC-11051; this plugin is how it
gets onto the box and stays current. Since 0.2.0 the
command renders `list` from the shipped fleet data (its
own row included, marked `[self]`) and updates itself —
`somacomarchy update --self` runs its check, apply, and
installed-copy refresh in sequence — and it has a terminal
face: `somacomarchy-tui`, a full-screen TUI over the
command's own `--json` output (fleet, detail, invocation
log, and the fleet's keybinding maps).

## Install

```
omarchy plugin add https://github.com/SoMaCoSF/omarchy-cli --enable
```

Then open the CLI panel and press **Install / Repair** once:
it runs `bin/cli-install` from this tree, which puts the
command and its `fleet.json` into `~/.local/bin` — and,
since 0.2.0, the TUI payload beside them (`somacomarchy-tui`,
`clitui.py`, and the `keybindings/` data) — (a replaced,
differing file is backed up first, as `<name>.bk-<timestamp>`)
and maintains the alias block in `~/.bashrc` (and `~/.zshrc`
where one exists) between its markers — the same installer
discipline as SOM-DOC-11051, idempotent on re-run. Its
`--remove` (the panel's Remove button) deletes the command
and the TUI payload and strips the block, restoring the rc
files; the command's invocation log is never touched.

After this plugin itself updates, press Install / Repair
again so the command on the box matches the tree — the
Status tab says plainly when the installed copy is stale.
Or skip the panel for the whole loop: `somacomarchy update
--self` checks, applies, and refreshes the installed copy
from the terminal (the run itself is the pre-update copy;
the next invocation is the updated command, and the verb
says so).

Installs are fleet-driven too: `somacomarchy install
<name|id>` installs any fleet entry by short name or full
id — plugin-route entries by their plugin add (the CLI's
own entry included, labeled `[self]`), package-route
entries by their own route: the entry's fleet data
carries the route (installer script, package location,
the receipt the route writes, the record it grades
from), `install` runs it, `update` re-runs it, and
`check` grades from the route's own record. `somacomarchy
install all` sweeps the fleet index in order, running
each missing entry's route (receipted, one by one),
stating the installed ones, and counting package rows in
the same buckets as plugin rows — an entry whose data
records no installer (the theme: design-only) states
that truth wherever it is offered.

Updates have their sweep too (0.2.6): `somacomarchy
update --all` brings the whole fleet current in one pass
— the index refreshes first, every entry is graded then
updated in index order (its own verb, the generic apply,
or a package route run with its sweep args), the CLI
itself runs last, and one summary ends the pass with the
failed rows named; a row that refuses refuses in place
and never aborts the rest.

An update that changes a plugin's QML leaves the running
shell serving the old build until it restarts (the shell
caches compiled QML per path), and the CLI says so where
you are looking (0.2.7): the update diffs the installed
tree before and after, a QML change earns the outcome
line a "— restart the shell to load it" suffix (and the
`update --all` summary a line counting such rows), and
`check` notes a current row whose own plugin state
records a landed update with a restart still owed —
"installed current; running build predates the last
update (shell restart owed)". No record, no claim.

Forma's lanes are terminal acts too (0.2.8):
`somacomarchy forma --geometry [script]` derives the
script through forma and the geometry kernel and prints
both lanes' measurements with the agreement verdict;
`somacomarchy forma --blender [script] [--out PATH]`
assembles a forma GLB in headless Blender and prints
forma's receipt line, Blender's ASSEMBLED line, and the
PNG path. The script is a file when it names one, inline
pipe text otherwise; with none, each lane falls back to
the newest run's record. A missing engine or geometry
bridge is installed by forma's own install verb as part
of the act, receipted on the terminal; Blender absent
from PATH refuses, naming exactly that — system
software is Preflight's heal lane, not the CLI's. No
panel is required for either lane.

The pass verifies what a verb claims (0.2.9): an
update verb's verdict is read, not just its exit code,
and the tree is checked after it runs. A verb that
refused, failed, or left its tree unmoved falls back
to the generic apply, with the refusal named on the
row — a row can no longer read "updated" over a
refusal. A check verb's "ahead" for a panel that
declares a branch is confirmed against that branch
before it can strand the row, and `install` and a
single `check` refresh the fleet index before
resolving a name, so a panel the shipped snapshot
predates resolves instead of refusing as unknown.

## The TUI

```
somacomarchy-tui
```

Four views — **Fleet** (every row, versions, update
grades, and each row's install state: installed / not
installed / package), **Detail** (one plugin: grade,
verdict, footprint, its keymap), **Log** (the command's
invocation tail, filterable), **Keys** (the keybinding
maps: the TUI's own, the container's global map, every
panel's) — over the command's own `--json` output, so
every action it takes writes the command's invocation
receipt. Keys follow the fleet's grammar (SOM-DOC-11058):
`Alt+1..4` switches views, `Ctrl+U` runs the update check,
`i` installs the selected row and `I` installs all
missing rows (both through the command's install verbs;
a package-route row runs its own route through them,
and `u` re-runs it — a package route is its own update
path),
`Ctrl+/` opens the Keys view, `q` / `Esc` backs out.
`somacomarchy-tui --dump <view>` renders one frame as
plain text and exits.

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
| `bin/somacomarchy` | the command itself (SOM-DOC-11051; evolved in place at 0.2.0) |
| `bin/somacomarchy-tui` | the TUI launcher — runs `bin/clitui.py` |
| `bin/clitui.py` | the TUI: the command's terminal face over its `--json` output |
| `bin/keybindings/` | the SOM-DOC-11058 keybinding data the TUI's Keys view renders |
| `bin/cli-install [--remove]` | install / refresh / remove the command, the TUI payload + alias block |
| `bin/cli-probe` | one JSON status object for the panel |
| `bin/cli-state get|set` | the panel's own settings |
| `bin/cli-docs list|read` | the Docs seat whitelist |
| `bin/cli-update-check` | the update contract check (one JSON object) |
| `bin/cli-update` | the update contract apply (one verdict line) |
| `bin/cli-restart` | schedule a shell restart after an update |
