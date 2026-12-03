<!--
  Ghost Catalog
  SOM-DOC-11055-v1.0.0
  somacomarchy.cli — build record: the Somacomarchy CLI
  (SOM-DOC-11051) wrapped as a fleet plugin and shipped as
  SoMaCoSF/omarchy-cli.
-->

# CLI plugin — build record

## The order

Founder, 2026-12-02 ~23:06 PT, after asking whether the CLI
was a plugin and hearing that it was a bare command plus an
installer: "ok give it to me." The wrap makes
`omarchy plugin add` the delivery route: the command does not
change; the plugin is its carrier. The container spec
(SOM-DOC-11054 §9.3) names this build in advance as the
pattern's next instance: a tool that exists as a CLI grows a
plugin carrier; the CLI stays the tool.

## Shape

```mermaid
flowchart TD
  ADD["omarchy plugin add SoMaCoSF/omarchy-cli"] --> TREE["plugin tree at ~/.config/omarchy/plugins/somacomarchy.cli"]
  TREE --> PANEL["CLI panel (Status / State / Docs)"]
  PANEL -->|Install / Repair| INSTALL["bin/cli-install"]
  INSTALL --> BIN["~/.local/bin/somacomarchy + fleet.json + the TUI payload (0.2.0)"]
  INSTALL --> RC["alias block in ~/.bashrc / ~/.zshrc"]
  BIN --> FLEET["the fleet's own verbs, per panel"]
  PANEL -->|Check / Update| CONTRACT["SOM-DOC-11016 update contract vs SoMaCoSF/omarchy-cli"]
  CONTRACT -->|clone grades, fetch advisory| TREE
```

```
manifest.json          id somacomarchy.cli, version 0.2.0
Panel.qml              Status / State / Docs
Probe.qml              bin/cli-probe on an interval
Service.qml            headless probe owner (keepLoaded)
bin/somacomarchy       the command (the 11051 file through
                       0.1.x; evolved in place at 0.2.0 —
                       see the v0.2.0 section)
bin/somacomarchy-tui   the TUI launcher (0.2.0)
bin/clitui.py          the TUI itself (0.2.0)
bin/keybindings/       the SOM-DOC-11058 keybinding data,
                       snapshotted (0.2.0)
bin/fleet.json         the command's fleet data — a refresh of
                       the fleet index (see v0.1.1, below)
bin/aliases.sh         the alias block source — byte-identical
bin/cli-install        install-cli.sh, name/header adapted
bin/clilib.py          panel state + the command's install state
bin/updatelib.py       the update contract, from preflight v0.2.1
bin/cli-probe          one JSON status object
bin/cli-state          the panel's settings (get/set)
bin/cli-docs           the Docs seat whitelist
bin/cli-update-check   the contract check (one JSON object)
bin/cli-update         the contract apply (one verdict line)
bin/cli-restart        shell restart after an update
tests/run_tests.py     the 11051 suite, paths adapted
tests/test_plugin.py   the plugin suite (this build)
```

## What is byte-identical, and what is adapted

- `bin/somacomarchy` is the SOM-DOC-11051 file, unchanged —
  sha256 `d410cce1b02cefd63a6770154c2ee48d1b83059d9d8c210d63648a206e0b268a`,
  verified with `cmp` against the 11051 tree at build time.
  `bin/aliases.sh`
  (sha256 `72168596…`) is likewise an unmodified copy, and
  `bin/fleet.json` was one at 0.1.0 (sha256 `4cf752a8…`);
  at 0.1.1 it is a refresh of the fleet index instead (see
  v0.1.1, below). The three sit beside the command because the
  installer requires all three beside itself, and the command
  reads the fleet data beside its own realpath — in this tree
  both resolve to `bin/`, exactly as they resolved to the
  11051 tree root.
- `bin/cli-install` **is** `install-cli.sh` from 11051: the
  header comment and the usage string carry the new name;
  the discipline and the embedded installer are unchanged —
  binary + fleet.json into `${SOMACOMARCHY_BIN_DIR:-~/.local/bin}`,
  a replaced differing file backed up as
  `<name>.bk-<YYYYmmdd-HHMMSS>` first, the alias block between
  its markers in `~/.bashrc` (and `~/.zshrc` where one
  exists), idempotent on re-run, and `--remove` restoring
  (it never touches the command's invocation log).
- `bin/updatelib.py` is somacomarchy.preflight's update
  library (SOM-DOC-11044, the v0.2.1 shape) with only the
  plugin identity, repo, state-dir name, and env prefix
  (`CLI_PANEL_*`) changed. The authority rule is the fixed
  one: the repo clone fetched in the check run grades; the
  raw manifest fetch is advisory — a disagreement is
  recorded in the result's reason, never a veto; when no
  clone can be made, the fetch grades as the fallback with
  the clone failure stated; `ahead` is a fact, never an
  offer, and the apply verb refuses to overwrite it.
  `bin/cli-update` is preflight's apply verb under the same
  adaptation (snapshot into the panel state dir's `backups/`,
  never inside the plugins dir; enable via rescanPlugins +
  plugin enable; one final `verdict:` line; every verdict
  appended to `verdicts.jsonl`).

## The panel

A carrier panel, kept small. **Status** reads the command's
install state from the command itself: the probe runs
`--version` on the installed copy and on the copy this tree
ships and compares them as versions — `current`, `stale`,
`absent`, or `unreadable`, each stated plainly — plus the
fleet data beside the installed copy and the alias block's
standing in `~/.bashrc`. **Install / Repair** runs
`bin/cli-install` and shows its output lines; **Remove** runs
its `--remove`. **State** carries the standard blocks
(identity, update, health, footprint, records, verdicts);
Records counts the command's own `invocations.jsonl` — the
panel reads the command's receipts, it does not keep a
second set. **Docs** is the fleet whitelist seat over
README.md and this file. Panel settings (`activeTab`,
`expanded`) persist through `bin/cli-state` in the panel's
own state dir, `~/.local/state/omarchy/cli-panel` — distinct
from the command's state dir, which stays the command's.

One consequence worth printing: after this plugin updates
itself, the command in `~/.local/bin` is still the previous
copy until Install / Repair runs once. The Status tab says
so (`stale`) rather than hiding it — the plugin tree and the
installed command are two copies, and the panel's job is to
keep the seam visible and one tap wide.

## chat-surface.json: not registered, on purpose

This tree ships no `chat-surface.json`. A registration
declares a surface an agent can converse through — an
adapter verb, a thread key, proposal kinds (the conversation
panel's, SOM-DOC-11042, is the fleet's shape). This panel has
none of those: it is a carrier with three tabs and an
installer. The command's agent face already exists and lives
in the CLI itself (SOM-DOC-11051: `--json`, the invocation
receipts, the read / act / sensitive classes with the agent
gate). Registering a surface here would misdescribe both.
If the container (SOM-DOC-11054) later wants the CLI panel
addressable as a surface, that registration belongs to the
container's admission, not to a file this carrier invents.

## Tests

- `python3 tests/run_tests.py` — the 11051 stub suite
  carried over (fake HOME, stub plugin trees, stub
  omarchy-shell / omarchy): the command's dispatch, `--json`
  shape, invocation receipts, the agent gate, and the
  installer discipline, now driving `bin/somacomarchy` and
  `bin/cli-install`.
- `python3 tests/test_plugin.py` — the plugin suite: the
  manifest shape; the payload's provenance (the 11051 header
  and the `--version` answer); cli-install into a fake HOME
  (the command lands and runs `list` against stubs, the
  re-run is idempotent, `--remove` restores the rc
  byte-exact); the probe's absent → current readings; the
  state verb's round trip and refusals; the Docs whitelist;
  and the update-check grades — available / current / ahead
  / unknown, the stale-fetch / fresh-clone fixture (the
  founder's device case: the clone grades, the lagging fetch
  is noted, never a veto), the inflated-fetch fixture, and
  the clone-failure fallback. v0.1.1 adds
  `TestShippedFleetData`: the shipped fleet data lists
  `somacomarchy.cli` itself, at the index's refreshed rows.
  v0.2.0 extends the installer test: the TUI payload lands
  beside the command and the installed launcher renders a
  frame; `--remove` takes the TUI back out.
- `python3 tests/test_tui.py` — the TUI suite (v0.2.0):
  headless renders against a fake runner carrying fixture
  command JSON (the fleet view lists every row, the detail
  view shows the selected plugin's 11058 keymap, the keys
  view renders both scopes, a check action invokes the verb
  and the grade lands in the row, the self row's treatment),
  plus end-to-end `--dump` frames against the carried
  suite's stub HOME, where the check action runs the real
  command against stub panel verbs.
- `python3 tests/test_self.py` — the self-update suite
  (v0.2.0): the self row in `list` (text and `--json`), and
  `update cli` / `update --self` against stub verbs —
  check → apply → install in order, one receipt, the agent
  gate, the dry-run, the current-check no-op, and the
  old-copy note asserted in the output.
- `python3 tests/test_install.py` — the install suite
  (v0.2.0): a fixture fleet with mixed states (missing,
  installed, self, package-route) against a stub
  `omarchy` — install-all adds only the missing
  plugin-route entries in index order and receipts each,
  the package-route refusal names its route (by id and by
  suffix), the self-install is labeled, the agent gate
  refuses once, the dry-run runs nothing. The TUI suite
  covers the same offers from the face: per-row install
  states, `i` / `I` invoking the command's verbs only
  where they should, and an end-to-end `--install-all`
  frame where exactly one add — the CLI's own — is issued
  against the stub fleet.

Tallies are recorded in the ship report for this build; the
suites run green on the final bytes and again from a fresh
clone of the pushed repo.

## v0.1.1 — the fleet data refresh

The 0.1.0 remainder below named the gap: the shipped
`bin/fleet.json` was the CLI's staging copy — behind the
fleet index and missing the CLI's own row. v0.1.1 closes it
by refresh, not by hand-editing rows: `bin/fleet.json` is
now a byte-identical copy of the fleet index in
SoMaCoSF/somacomarchy-plugins (sha256 `15c3d721…`, 10
entries, `somacomarchy.cli` among them; verified with
`cmp`). No transform was needed — the command's
`load_fleet()` reads the same list-of-entries shape the
index publishes — and the command file does not change:
its sha256 stands at `d410cce1…`, still the 11051 file.
One nuance, stated plainly: the printed `list` table is
drawn from the command's built-in panel table (which
predates this wrap and has no CLI row), so the CLI's row
lives in the fleet data the command loads — asserted at
that level by the plugin suite's new
`TestShippedFleetData`, which also runs the tree command's
own loader and `list` against the shipped file. The
index's CLI row still reads 0.1.0 until the index itself
is bumped; that bump is the index's own act, not this
tree's.

## v0.2.0 — the TUI, and the CLI learns to update itself

Two founder orders, one release. First (2026-12-02 ~22:25
PT, after running the CLI on his box): "lets make a
somacomarchy worthy cli" — the command earns a real
terminal interface. Then the catch (~22:30 PT): "there is
no update for cli in cli — only the panels. whats the cli
to update the cli :)" — the 11051 panel table predates the
wrap, so the CLI had no self row and no self-update path
from within itself. Both land here.

### The harvest (REA Tier 1, ideas only)

rothgar/awesome-tuis (21k stars) — the canonical TUI
catalogue, scanned for the patterns that make a fleet TUI
good. License: the repo carries no LICENSE file
(NOASSERTION) — ideas only, as with any catalogue pass.
TAKEN: the k9s spine (a resource table, Enter drills into
detail, a log view one key away); the lazygit/lazydocker
posture (a persistent header with the counts that matter,
footer key hints, single-key actions); the gonzo/hwatch
log tail (the tail is the default reading position, and it
filters); gh-dash's data-driven detail (the detail pane
renders from the row's own data, no second model).
NOT-TAKEN: live polling and metrics graphs (bottom/htop's
sampled truth — the fleet's truth is the check-on-demand
typed state of SOM-DOC-11016, not a sampler), mouse
support, config-file theming, widget dashboards.

### The renderer call

textual: not on this VM and not on the box — adopting it
would add a Python toolchain the plugin does not otherwise
need, and the payload would have to vendor or fetch it.
Rejected. curses: stdlib, but its window model fights
headless testing — every render wants a real terminal.
Rejected. Hand-rolled: a pure render function
(state → styled lines at a fixed width) under a thin
termios key reader. Zero dependencies, snapshot-testable
headless, full control of the palette. Chosen. The style
is restraint, per brand law: dark, mono, dense; gold only
for the selected row, the active view, and the `available`
grade — the states that are live or want action. No
hex-tile cosplay; legibility is the aesthetic.

### The shape of the launch

A sibling bin, not a verb inside the command: through
0.1.x the command was a hash-recorded payload with a
closed verb table, and a UI must never be a reason to
churn it. The dispatch point therefore sits with the
installer, which already owns placing files beside the
command: `bin/somacomarchy-tui` (a five-line launcher)
imports `bin/clitui.py`, and cli-install lands both —
plus the `keybindings/` data — beside the command in
`~/.local/bin`, under the installer's standing discipline.
The founder runs `somacomarchy-tui`. (The same release
does evolve the command itself — the self-update below —
by the founder's direct order; the TUI still never links
into it. The face/program boundary is the subprocess
contract, not the file boundary.)

### The face rule

The TUI is a face, never a second logic path. It renders
the command's own `--json` output (`list`, `check`) and
every action it takes is an invocation of the command, so
every action writes the command's own invocation receipt
exactly as a typed verb does — the e2e tests watch the
stub log fill with the check verbs and the mem receipts
fire. The only files it reads directly are data the
command itself reads: `fleet.json` (repo, status, note —
display data; states and grades never come from it) and
the command's `invocations.jsonl` (the LOG view is a
reader of the operator's record, not a second store).

Views (Alt+1..4, the tab-seat convention): **FLEET** —
every fleet row: name, id, fleet version, installed
version, grade, repo state, the command's own counts in
the header. **DETAIL** — one plugin: versions, grade and
the check's verdict, repo data, its footprint on the box
(plugin dir, entries, bytes), and its SOM-DOC-11058
keymap. **LOG** — the invocation tail, filterable with
`f`. **KEYS** — the terminal twin of the container's
shortcuts popup: this TUI's own map, the container's
global map, then every panel's map, rendered from the
11058 data snapshotted into `bin/keybindings/` (a byte
copy of the workspace data, provenance noted in its
README; refresh by re-copying). The keyboard grammar is
11058's conventions, not a new one: Alt+<n> switches
views, Ctrl+U runs the update check (all panels in
FLEET, the shown panel in DETAIL), Ctrl+/ jumps to KEYS,
`q` / Esc backs out, `r` refreshes. For agents and tests,
`--dump <view>` renders one frame as plain text through
the same data path and exits.

### Self-update — the founder's catch, closed

- `list` now renders the shipped fleet data (the
  `fleet.json` refreshed at 0.1.1) instead of the built-in
  table: all ten rows, each with its installed version
  from the box's own manifests, the CLI's own row marked
  `[self]` in text and `"self": true` in `--json` (which
  also carries `"panel"` per row, so faces know which rows
  the command can act on). With no fleet data at all, the
  built-in table stands in, stated on the fleet-data line.
  This supersedes the v0.1.1 nuance above: the CLI's row
  is now in the printed table itself, not only in the data
  under it.
- The panel table gains `cli` (check `cli-update-check`,
  apply `cli-update`, door toggle), so `check cli` grades
  like any panel — including the nested `plugin` versions
  in its check's JSON, which `check` now reads.
- `update cli` — and its explicit spelling
  `update --self` — runs the full sequence as one
  sensitive action with one receipt: the 11016 check
  grades; on `available`, the apply replaces the plugin
  tree; then cli-install, resolved again from the NEW
  tree, refreshes the installed copy (command, TUI
  payload, keybinding data, fleet.json). A `current` or
  `ahead` check applies nothing. The agent gate applies
  once, at the door. And the restart truth is stated in
  the verb's own output, never hidden: *this process is
  the pre-update copy — the updated command is what the
  next invocation runs* (in `--json`, the steps and the
  note ride in the result object).
- The TUI's fleet view shows the self row with the same
  treatment as any other row — grade from the same check
  path (Ctrl+U includes it), a `self` tag on the row, and
  a DETAIL line naming the self-update spellings.

The byte-identity era ends here, by the founder's order:
`bin/somacomarchy` at 0.2.0 is sha256
`c2f1741711ab94feddec9f280e7b5d5e9a3205f3bba0da06df0d133e75f53788`
(the 11051 file's `d410cce1…` stands in the 0.1.0 record
above as history). `bin/aliases.sh` is still the
unmodified copy (`72168596…`), and `bin/fleet.json` is
still the 0.1.1 refresh (`15c3d721…`), unchanged. The
command's version answer moves with it: `somacomarchy
0.2.0` — the probe's installed-vs-tree comparison keeps
working, since both sides read the command's own answer.

### Install-all — the founder's second catch

Later the same night (~23:35 PT): the CLI/TUI "should be
able to install all our plugins from cli/tui." The Fleet
menu's install entry read the same built-in table as the
old list; the update path beside it was already
device-proven (the founder had updated preflight
0.2.2 → 0.2.3 through the CLI menu that evening — fetch,
snapshot, install, verdict, the full flow on the box).
Install was the missing sibling. It is now fleet-driven
like everything else at 0.2.0:

- The route classification comes from the shipped data:
  an entry is plugin-route exactly when its own `install`
  line is an `omarchy plugin add` — the shell's route, the
  same mechanics the manual adds use. Seat and theme
  carry no such line; they are package-route, and they
  are named with their route wherever installs are
  offered, never presented as plugin-add offers. A
  wrong-route install is a defect, and the data — not a
  hard-coded list — is what prevents it. `list` carries
  the classification per row (`"route"`), so every face
  agrees.
- `install <name|id>` resolves against the fleet data:
  panel keys, full ids, and id suffixes all work, for any
  plugin-route entry — not only the seven panels the
  built-in table knew. The CLI's own entry installs like
  any other and is labeled `[self]`: installing it is
  installing its carrier plugin, which is how the command
  arrived on the box in the first place. A single explicit
  install remains the operator's named intent; the
  never-re-add rule binds the sweep.
- `install all` sweeps the index in order: each missing
  plugin-route entry gets its plugin add and its own
  invocation receipt; installed entries are stated as
  installed and never re-added; package-route entries
  are named and passed over. One sensitive action, gated
  once at the door (an agent caller without
  `--human-present` gets one refusal receipt, not eight).
  The menu's Fleet section offers the same sweep and a
  fleet-driven picker (missing plugin-route entries only,
  the CLI labeled `[self]`).
- The TUI carries the same actions: `i` installs the
  selected row through the command's verb, `I` runs the
  sweep, and every row shows its install state —
  installed / not installed / package — from the plugins
  dir and the shipped data. On a package-route row `i`
  runs nothing and names the route; on an installed row
  it states the fact. After any install action the TUI
  re-reads the fleet through the command: the box is the
  truth about what landed, not the TUI's hope.

### Rendering grade

Headless-tested here: the module suites render every view
at fixed widths against fixtures, the `--dump` frames run
end to end against stub fleets, and the plugin suite
renders a frame from the *installed* launcher in a fake
HOME. The interactive terminal — raw-mode key handling,
the alternate screen, a real box's termios — is
**UNVERIFIED** until the founder runs `somacomarchy-tui`
on OMEN-02; that run is the acceptance, and this record
does not claim it.

## v0.2.1 — the device-defect fixes

Three defects, all from the founder's box session
2026-12-03 ~00:00 PT (OMEN-02, CLI 0.2.0 installed), all
evidenced in his screenshots:

**D1 — check could not grade verb-less installs.** The TUI
fleet view graded tessera / ryd / conversation / mem /
forma / manager `unknown`; forma's DETAIL verdict stated
why: *"somacomarchy.forma has no forma-update-check bin in
its tree — no check verb exists."* His installed copies
predate the 11016 verbs (forma 0.2.0, conversation 0.1.0,
mem 0.1.0, manager 0.1.0, tessera 0.11.0); only preflight
and the CLI graded.

**D2 — update had the same hole, and install-all lied by
omission.** *"install all complete"* printed while stale
rows (forma 0.2.0 vs fleet 0.3.0, tessera 0.11.0 vs 0.12.0)
stayed stale: install adds missing rows and called it
done. His words: *"it doesnt install or check properly."*

**D3 — the fleet data was a stale snapshot and the
surfaces disagreed.** The TUI showed NO container row (the
shipped `fleet.json` predated the container joining the
index), and the founder caught list / detail / menu
reading different truths: *"the details says installed but
menu doesnt."*

### The fixes

**D1 — the clone-grade fallback.** When the installed tree
lacks its check verb (or its verb runs but does not
grade), the command's check falls back to the grade the
contract itself mandates: a fresh clone of the plugin's
repo, installed manifest against published manifest. The
verdict states its basis — *"graded from clone; the
installed copy predates the check verb"* — and the grade
rides the same `--json` shape a verb grade carries
(`check.source: "clone"`). `unknown` remains only for a
failed clone, with the reason named. The grade is layered:
a verb that grades — including grading `unknown` — keeps
its grade; the fallback never overrides a grading verb.
Two verb shapes grade: the typed 11016 shape, and the
manager-probe rows shape (its `older` / `newer` rows map
to available / ahead), so the manager grades from its own
probe instead of falling through. One guard: an installed
tree that is a git checkout on a different branch than
the clone (the RYD branch build is the live case) grades
`unknown` with the reason stated — a main-branch clone
must never grade a branch build. The TUI's Ctrl+U faces
the command, so it inherits the fix whole; its detail
view renders the basis line.

**D2 — the generic apply, and a truthful sweep.** When
the installed tree lacks its update verb, update falls
back to the generic 11016 apply — the manager's proven
path: clone-grade gate (unknown stops, ahead is refused
and never overwritten, current reports already current),
the occupant's manifest id verified, the installed tree
snapshotted into this plugin's state-dir
`backups/<id>/<stamp>`, the tree replaced from the clone,
then `rescanPlugins` + `omarchy plugin enable`. The whole
act is one receipted invocation; the agent gate refuses
it at the same door as every other update. And
install-all's completion line now tells the whole truth:
counts of added / already current / present but stale /
package-route / failed, with each stale row naming its
update verb (`update it with: somacomarchy update
<name>`) — the word *complete* is never printed over
stale rows. The TUI's install-all status line was fixed
to the same standard: it claims *complete* only when
every plugin-route row is present AND current, and names
missing or out-of-step rows otherwise.

**D3 — fresh data, one probe.** (a) The shipped
`fleet.json` is refreshed byte-identical to the super
repo index: 11 entries, the container
(`somacomarchy.container` 0.2.0) among them; the command
file also gains the container's panel row (its own door,
`container-update-check` / `container-update` verbs).
(b) The check-all and install-all sweeps refresh the
index from the super repo first (clone/pull into the
state dir); the freshest copy on disk governs afterwards,
and when a refresh fails the sweep proceeds on the
snapshot *with its age stated in the output* — a stale
snapshot never silently governs. `list` states its data's
provenance on its face (named env data / refreshed copy
with age and head / shipped snapshot with file age).
(c) One probe path: the numbered menu, `list`, the TUI
fleet view and the TUI detail all render the per-plugin
probe result the command computes. The TUI's last private
re-derivation — a manifest-reading fallback in `refresh()`
that could disagree with the command's rows — is removed;
rows are the command's, whole.

### Tests

- `tests/test_fleetfix.py` (27 checks): the verb-less
  forma-shaped fixture grades available-from-clone with
  basis; a failed clone grades unknown, reason named; the
  manager-rows shape grades; the generic apply lands the
  new manifest with snapshot, enable sequence and receipt;
  ahead refused; the agent gate holds; install-all over a
  mixed fixture prints the three counts truthfully and
  never claims completion over a stale row; a fixture
  index entry the snapshot lacks governs the sweep after
  refresh; a failed refresh proceeds on the snapshot with
  its age stated; and the four-surface agreement test —
  menu, `list` (text and `--json`), TUI fleet and TUI
  detail render the same probe result for a fixture fleet
  holding a verb-less installed plugin and a not-installed
  one.
- `tests/test_bootstrap.py` (7 checks): the founder's
  path. The 0.2.0 tree is taken from this repo's own
  history, installed into a fake HOME, pointed at a stub
  remote carrying the current tree — its own
  `somacomarchy update --self` lands 0.2.1, refreshes the
  installed command, and the new `list` shows the
  container row.
- Prior suites, with their pins moved to the new truth:
  the carried suite 41/41 (its Env now fails the index
  refresh fast and locally, so sweeps stay hermetic), the
  plugin suite 14/14 (manifest / `--version` / probe pins
  at 0.2.1; shipped-data pins at 11 entries), TUI 32/32
  (the e2e install-all now adds the container too), self
  14/14 (11 panel rows), install 15/15 (the new summary
  wording; the sweep's own receipt closes the log).
  Total on the shipped bytes: 150 checks, all green.
- The command file is no longer byte-identical to the
  11051 original — deliberately, since 0.2.0; at 0.2.1
  `bin/somacomarchy` sha256 is `39480a94…` and
  `bin/clitui.py` is `063b0789…`.

## v0.2.2 — one resolution table, a TUI update action, and the stale-binary trap

Device report, founder, 2026-12-03 ~00:17 PT: *"i cant
install update container from the tui"* — followed at
00:19 PT by the screenshot that pinned it:
`somacomarchy update container` → **"unknown panel:
container"** + a usage dump, on a box whose CLI check
graded current at 0.2.1. Diagnosed before any fix, with
fixtures (a stub HOME, container 0.1.0 installed with its
real verb names, stub `omarchy` on PATH):

**A — the device symptom is the 0.2.0 binary's, verbatim.**
The 0.2.0 command extracted from git (766c455) against
the fixture answers `update container` with rc=2 and
`unknown panel: container` — its resolution table (and
its shipped fleet.json) had never learned the container.
The shipped 0.2.1 source resolves the container: the row
was hand-added to the table at 0.2.1. So the box's
running binary behaved as 0.2.0 under a tree that graded
0.2.1 — see the trap, below.

**B — the defect class is alive in 0.2.1: resolution was
a second, hand-kept table.** `list` and `install` are
fleet-driven; `check` / `update` / `open` resolved
against PANELS only. Fixture proof on the 0.2.1 bytes: a
fleet entry the table never learned (`somacomarchy.
newpanel`, installed, conventional stub verbs) is shown
by `list`, installed by `install`, and refused by
`check`, `update`, and `open` — by short name AND by full
id, rc=2 + usage each time. The next index addition would
re-break the founder in exactly the founder-visible way.

**C — the trap that made A stable: a current tree over a
stale binary, self-concealing.** `act_update_self`, when
its check graded `current`, returned "nothing to apply"
and never ran cli-install. The tree can land by the
panel's bare apply (cli-update replaces the tree; nothing
refreshes ~/.local/bin), after which: the check grades
the TREE and says current; `update --self` says nothing
to apply; the stale binary keeps answering every verb —
including verbs it never learned. No surface stated the
divergence. (The box's exact binary state is the box's;
this mechanism is proven in the source and reproduced in
the suite — the tree-current/binary-stale fixture below.)

**D — the TUI had no update action at all.** Its keys
invoke list / check / install only: Ctrl+U checks, `i` on
an installed row answers "already installed — not
re-added", and no key reaches the command's update verb
(fixture: pressing u / U / Ctrl+Shift+U over an
installed-stale container produced zero update
invocations). What install it does run, it runs
in-process under its raw terminal with a 120 s runner
timeout — the fleet's install-class acts elsewhere
(tessera-deps, container-fleet, the preflight heals) are
terminal-mediated. And the TUI never stated its own
staleness: a stale face presented exactly like a fleet
failure.

### The fixes

**One resolution table (the brief's core).** `panel_
tables()` derives every resolvable panel from the fleet
data: PANELS is demoted to the verb/door OVERLAY for the
convention-breaking panels (tessera's `plugin-update`,
ryd's `ryd-plugin-update`, the manager's probe/install
pair). Every plugin-route fleet entry resolves — by
short name and by full id — for check, update, and open;
an entry with no overlay record gets the conventional
verb names (`<short>-update-check` / `<short>-update`),
and bin_path's existence test decides whether they run
or the 0.2.1 verb-less fallbacks (clone-grade / generic
apply) engage. Overlay nicknames AND id tails both
resolve (ryd / removeyourdata, mem / imbuuid-mem — the
regression suite caught the tails refusing on the first
run), as do the doorless tails (imbue-seat / imbue-theme
alongside seat / theme); aliases never double-list in
sweeps or menus. `check`'s unknown-name refusal now
names the panel like the other verbs do. The usage
text's panels line is derived from the same table.
Pinned by tests/test_resolution.py: for EVERY entry in
the shipped fleet.json, check and update resolve in both
name forms (typed not-installed / route-named answers,
never the usage error), a non-entry still earns
"unknown panel", and the fleet-only fixture entry
grades, sweeps, and dry-run-updates through its
conventional verbs.

**The self-update reconciles the installed copy.** On a
`current` / `ahead` grade, `update --self` now compares
the running file's bytes with the tree's
bin/somacomarchy: a difference runs cli-install (the
apply step does not run — there is nothing to apply) and
the verdict says *"the installed copy differed from the
tree — cli-install refreshed it"*; a match keeps the old
verdict with *"; the installed copy matches the tree"*
stated. And the seam that created the state is closed at
its source: **cli-update (the bare apply) now runs the
new tree's cli-install as its final step**, its verdict
stating the refresh outcome either way — a panel-side
update can no longer land a tree the binary never
follows. Recovery for a box already in the trap: run the
tree's bin/cli-install once (or the panel's Install /
Repair), after which `update container` resolves; from
0.2.2 on, `update --self` heals the divergence itself.

**The TUI gains its update action.** `u` (Fleet and
Detail) runs the command's update verb for the row —
`update --self` for the cli row — and `--dump --update
<name>` is its scripted form. Interactively, install /
update / install-all are **mediated**: they spawn the
typed command in a detached terminal (xdg-terminal-exec,
the bash stays open on the verdict, start_new_session;
SOMACOMARCHY_TUI_RUNNER overrides the launcher, the
CONTAINER_FLEET_RUNNER convention), the status line
states the spawn and the refresh key, and a failed spawn
states itself plus the typed command that does the act
by hand — no silent in-process fallback. In --dump and
in tests the actions run in-process through the runner,
receipted as before. **Self-staleness is on the face:**
the header gains a gold line when the running TUI is
behind the index's cli row (*"this CLI is X — the fleet
index serves Y: select the cli row and press u"*) or
behind the installed plugin tree (*"the installed plugin
tree carries Y: somacomarchy update --self refreshes the
installed copy"* — the trap, named where the operator
looks first). **No silent failures:** refused and failed
install/update statuses carry the command's own verdict
/ error text, and `i` on an installed row now points at
`u`.

### Tests (v0.2.2)

- tests/test_resolution.py (new): 13 checks — the
  fleet-wide resolution contract above, both name forms,
  nickname + tail aliases, the unknown-name control, the
  fleet-only entry end to end (grade, sweep membership,
  dry-run update executing nothing, generic-toggle open,
  list panel=true).
- tests/test_self.py: +2 — the trap fixture (current
  tree, differing copy → cli-install runs, apply does
  not, the divergence is stated) and the matched fixture
  (nothing runs, the match is stated). 16/16.
- tests/test_tui.py: +15 — the u action (per-row verb,
  the self spelling, missing/package statements, the
  i→u pointer), failure and refusal reasons carried,
  mediated spawns for u and i (the typed line lands in
  the stub runner's log, nothing runs in-process), the
  failed-spawn statement, both self-staleness lines
  rendered in the header, and the e2e `--dump --update
  forma` running the real stub verb. 47/47.
- Carried suites unchanged in shape: run_tests 41/41,
  fleetfix 27/27, plugin 14/14 (version pins moved to
  0.2.2; the shipped-data pin still reads 11 entries),
  install 15/15, bootstrap 7/7 (0.2.0's self-update
  carries the fixture box to 0.2.2, container row and
  all). Total on the shipped bytes: **180 checks, all
  green** — and the same total again from a fresh clone
  of the pushed repo.
- `bin/somacomarchy` sha256 `e53c70d7…`, `bin/clitui.py`
  `105b2b02…`, `bin/cli-update` `6de977d5…` at 0.2.2.
  The fleet index row bump is the parent agent's act, as
  before.

## v0.2.3 — every grading act refreshes the index

The founder's box, 2026-12-03 ~01:24 PT (screenshot): the
TUI's fleet table showed conversation fleet 0.4.3,
preflight 0.3.0, container 0.2.0 — the index by then
served 0.4.6, 0.4.1, 0.5.1. The updates existed; the
table never offered them, because the data it graded
against was hours-to-days old and nothing said so.

### Diagnosis

- v0.2.1 taught the SWEEPS to refresh: `begin_sweep`
  (refresh the index clone, then grade) is called by
  `act_check` only in its `all` branch and by
  `act_install_all`. The acts the operator runs one at a
  time never refreshed at all: `act_list` — the TUI's
  ONLY data source (its `refresh()` runs `list --json`)
  — a single `check <panel>`, and a single
  `update <panel>` all graded against whatever
  `load_fleet()` picked.
- What it picked on the box was the shipped snapshot.
  `load_fleet()` races the index copy's fetch stamp
  against the snapshot's file mtime, freshest first —
  and every `cli-install` RE-COPIES the snapshot beside
  the installed command, stamping ship-time data with
  copy-time freshness. The founder ran cli-install that
  evening (the v0.2.2 stale-binary recovery), so the
  snapshot outranked any earlier index fetch from then
  on, and its contents — conversation 0.4.3, preflight
  0.3.0, container 0.2.0, the values in the screenshot —
  governed every unrefreshed surface. The list footer
  named the snapshot and its age (the D3 discipline),
  but the TUI renders the rows, not the footer, and no
  surface treated the age as part of the grade.

### The fix

- `begin_grading(ctx)` (bin/somacomarchy): the sweep's
  refresh discipline extended to the single acts. It
  runs `refresh_fleet_index()`, stores the outcome on
  `ctx.fleet_index` (so `--json` verdicts carry it via
  `emit()`), and marks it `stale` when the refresh
  failed and the data is not operator-named. Hooks:
  `act_check`'s single branch, `act_list` (its footer
  already states the refreshed provenance, so the
  refresh is not announced twice there — a failure still
  prints), `act_update`'s non-self path, and
  `act_update_self` after its gate and dry-run stand-in
  (a refused or rehearsed self-update does no network
  work). The sweeps keep `begin_sweep` and its wording.
- The stale verdict, never silent: on a failed refresh
  the text surfaces print, above the grades —
  `fleet data stale — grades may understate available
  updates (fleet index refresh failed: <err> — grading
  on the <kind> copy, age <age>)` — and `--json` objects
  carry `fleetIndex.stale: true` with the banner as
  `fleetIndex.staleNote` and the data's `ageSeconds`.
  Operator-named data ($SOMACOMARCHY_FLEET_JSON) is not
  stale: it governs deliberately, and the info says so.
- The TUI states the age on its face: `App.refresh()`
  keeps the list object's `fleetData` and `fleetIndex`;
  the header gains the fleet-data line under the
  self-staleness line — gold with the stale banner when
  the refresh behind the list failed, dim with the
  copy's kind and age otherwise (`fleet data: refreshed
  copy, age 3m`). No line is claimed before a list has
  run or when the age is unknown.
- `load_fleet()`'s freshest-first rule is unchanged:
  with refresh-first, a successful refresh stamps the
  index copy newest at every grade, so the contest only
  decides WHICH local copy grades under a failed
  refresh — and either grades under the banner. (The
  fixture work for this build met the contest directly:
  a two-hour-old index copy loses to a minutes-old
  snapshot file. That is the box trap's mechanism, and
  refresh-first is what disarms it — the snapshot's
  stamp can no longer outlive the next grade.)

### Tests (v0.2.3)

- tests/test_fleetrefresh.py (new): 12 checks —
  R1: a fixture index advancing between runs (first
  list grades v1; the second list, no manual step,
  grades v2; a single check refreshes and grades the
  advance; the update the stale table never offered
  lands). R2: a refreshed-then-vanished remote (list
  and a single check proceed under the stale banner,
  age stated; --json carries stale: true + the note).
  R3: the TUI in-process (refresh() follows the index
  advance; a failed refresh leaves the banner in the
  header).
- Hermetic grading: test_self, test_plugin, and
  test_bootstrap now name a nonexistent local index
  target (the run_tests v0.2.1 pattern), since list /
  check / update refresh first — the refresh fails fast
  and grading proceeds on the snapshot, as specified.
  Version pins moved to 0.2.3.
- Totals on the shipped bytes: run_tests 41/41,
  test_plugin 14/14, test_tui 47/47, test_self 16/16,
  test_install 15/15, test_resolution 13/13,
  test_fleetfix 27/27, test_bootstrap 7/7,
  test_fleetrefresh 12/12 — **192 checks, all green**,
  and the same total again from a fresh clone of the
  pushed repo.
- `bin/somacomarchy` sha256 `ec93bb5f…`, `bin/clitui.py`
  `8d6127d3…`, `bin/cli-update` `6de977d5…` (unchanged)
  at 0.2.3. The fleet index row bump is the parent
  agent's act, as before.

## v0.2.4 — package routes are first-class installs

Founder order, 2026-12-03 ~01:24 PT, from the TUI detail
page of somacomarchy.imbue-seat: *"need to hit the not
plugin install things too."* The detail page offered
`i install · u update` for the seat; neither press
executed anything.

### Diagnosis (fixture-proven before the fix)

Against the shipped fleet data in an empty fixture HOME,
on the 0.2.3 bytes:

- `install seat` → refusal, exit 1, exit-state
  `package-route` ("not a plugin-add install — its route
  is package: …"). Nothing executes.
- `update seat` and `check seat` → the doorless note,
  exit 1. Nothing executes; no grade for a package entry
  exists anywhere in the command.
- The TUI: `i` / `u` on a package row set a status line
  and never invoke the command; Ctrl+U skipped package
  rows (`check_all` filtered `row["panel"]`, and detail
  Ctrl+U required it too).
- `install all` appended package entries to a `packaged`
  bucket — printed as "package route — not a plugin add",
  counted in the summary as scenery. Never installed,
  never graded.
- The route itself was not data: the seat's fleet entry
  named install-seat.sh only in prose (its `note`). There
  was nothing for a verb to run.

### The route as data

A package-route entry now carries a `package` object in
the fleet data: `script` (the installer; null when none
exists), `why` (for a script-less entry, the stated
reason), `args` / `sweep_args`, `locate_env`, `repo`,
`dirs`, `receipt` (the receipt the route itself writes;
`${XDG_STATE_HOME}` and `~` expand), `receipt_field`,
`record_file`, `record_field`. The seat's: script
install-seat.sh, located via $SOMACOMARCHY_SEAT_PACKAGE_DIR,
the staging dir (state dir `packages/imbue-seat`), or a
fetched `repo` if the data ever names one — the package
is carried in no repo today (its 480 MB artifact), so it
is located, never conjured, and a failed location names
every place looked. Its receipt is
`${XDG_STATE_HOME}/omarchy/imbue-seat/installed.json`
(the installer's own step 5) and its record the package's
`artifact/ARTIFACT.json`, both graded on `imbue_version`.
The theme's: `script: null` with the design-only why
(SOM-DOC-11008) — its truth, stated, not a route invented
against its own record.

### The verbs

- `install <package>` (act_install_package): an installed
  entry (the route's receipt parses) is stated, never
  re-run — `update` is the refresh act, the plugin rows'
  own law. Otherwise the package is located and its
  script runs through `run_action` (the agent gate, the
  dry-run, and the receipt are the fleet's own); after a
  clean run the receipt is read back and stated.
- `update <package>` (act_update_package): re-runs the
  route — a package route is its own update path (the
  seat's installer says so on its face). Runs installed
  or not; the installed record is stated first.
- `check <package>` (act_check_package + package_grade):
  the grade comes from the route's own record — the
  receipt's version against the located package's record
  version: current / available / ahead. Installed with
  nothing honest to grade against (no package located,
  an unreadable record, unorderable versions) is
  **unknown with the reason stated, never fake-current**.
  Not installed answers like a panel's not-installed.
  `check all` grades package rows alongside panels (a
  not-installed package row is a stated line, never a
  sweep failure — the panels' treatment). Single check /
  update refresh the index first, per v0.2.3's
  begin_grading.
- `install all` (sweep_package): package entries are
  processed in index order in the SAME buckets as plugin
  rows — added (the route ran), already current, present
  but stale (record vs the located package's record; the
  update verb named), failed. What has no bucket is named
  in the summary's addendum and the JSON summary's
  `package` object: grade-unknown (with reasons),
  package-not-located, nothing-to-install-by-design. The
  sweep runs routes with their `sweep_args` (the seat's
  `--no-restart`: a sweep never restarts the shell
  mid-pass). The old `packageRoute` skip bucket and the
  summary's skip count are gone.
- `list`: a package row's installed version is the
  route receipt's record version (not a plugin manifest
  version — the seat lands a plugin manifest too, and
  its 0.2.0 is a different namespace from the package's
  record); the row carries the `package` data and a
  `routeRecord` (version, receipt path, installed_at).
  List never fetches a package (read-class stays local).
- The menu's install picker offers a package entry whose
  data records a route and whose route has not run.

### The TUI

Rows carry the route data (`package`, `routeRecord`).
`i` on a package row with route data runs the command's
install verb (mediated detached terminal, like every
install-class act); on an installed package row it
states, never re-runs; `u` runs the update verb (the
route re-runs). A row whose data records no installer
states why and runs nothing. Ctrl+U grades package rows
(check-all and detail alike). The detail page states the
route ("i runs its route (install-seat.sh)" / "u re-runs
%… (the route is its own update path)") and the record
line from the receipt. The install-all status names
package rows still missing after the sweep. The fleet
grid's install column keeps the `package` label — it
names the route class; the detail page states the
install fact.

### Tests (v0.2.4)

- tests/test_package.py (new): 24 checks against a STUB
  package route (a fixture script that writes a marker
  and the route's receipt from its own artifact record)
  — not-located stated with the places looked; the agent
  gate and dry-run hold; install runs it, receipt stated;
  second install stated, never re-run; check grades
  current, then available when the record moves;
  install-all counts the stale package row as stale with
  its update named and the design-only row in the
  addendum, without re-running it; update re-runs and
  the grade follows; package gone → unknown with reason;
  the staging dir locates with no env var; design-only
  stated on all three verbs. The shipped seat/theme
  entries are exercised read-only in an empty HOME
  (check → not installed; install → package-not-located;
  no imbue binary appears). **The real seat install is
  never run in tests** — it drops a ~480 MB debug binary;
  its box run is the operator's press.
- Superseded assertions, updated in place: test_install
  (the no-route-data package entry's sweep treatment and
  summary; the single-install statement), test_fleetfix
  D2b (the summary line), test_tui (check-all now checks
  the seat row and its grade lands; the i/u no-route
  assertions now name the no-installer case), test_plugin
  (version pins 0.2.4).
- Totals on the shipped bytes: run_tests 41/41,
  test_bootstrap 7/7, test_fleetfix 27/27,
  test_fleetrefresh 12/12, test_install 15/15,
  test_package 24/24, test_plugin 14/14,
  test_resolution 13/13, test_self 16/16, test_tui 53/53
  — **222 checks, all green**, and the same total again
  from a fresh clone of the pushed repo.
- The fleet index row bump is the parent agent's act, as
  before. One index note rides with it: the super repo's
  fleet.json entries for the seat and theme need the
  same `package` objects this build adds to the shipped
  snapshot — the refreshed index governs the box's
  sweeps, and an index copy without the route data
  grades package rows from the receipt alone (install /
  update then state package-not-located until the data
  lands). The local index clone carries the objects,
  uncommitted, for that act.

## v0.2.5 — the declared branch (the founder's RYD press)

Founder's box, 2026-12-03 ~01:53 PT: the TUI `u` on RYD
failed at step check — "the installed copy is a checkout
of branch imbuement-first-class; the clone grades branch
master only — no grade claimed". The founder authorized
the fix on both trees the same night.

### Diagnosis (two facts composing one wall)

1. **The press went through the generic apply because the
   verb did not exist on his box.** `act_update`'s
   selection is, and was, an existence test: the plugin's
   own update verb (`bin_path`) is preferred whenever the
   installed tree carries it; the generic apply is the
   fallback for verb-less installs. His installed RYD
   (0.5.0 at an old branch head) predated
   bin/ryd-plugin-update entirely — the manual `git pull`
   that later fixed his box is what created the verb. No
   selection change was needed or made; the preference is
   now pinned by test (test_branch.py E).
2. **The generic path was branch-blind.** `clone_grade`
   cloned the repo's default branch and refused any
   installed checkout on another branch. RYD tracks
   imbuement-first-class by design (master carries the
   older 0.4.0 line), so a branch-tracking plugin could
   never be graded or generically updated — and RYD's own
   check verb hardcoded master the same way (fixed in
   RYD v0.5.2, same tranche).

### The fix

- **The branch is data.** `declared_branch(key)` resolves
  the plugin's tracking branch from (a) the plugin's own
  manifest in its installed tree ("branch" field), then
  (b) the fleet index entry's "branch" field. Prose (the
  index note was the only place the branch was written)
  is never read. The CLI resolution reads exactly these
  two fields — `branch` on the installed manifest.json,
  `branch` on the fleet.json entry — so the index edit
  that lands the field is what the box's sweeps will read.
- **clone_grade grades the declared branch.** The clone
  is made with `--branch <declared>` (clone_or_pull gained
  the branch parameter: fetch, check out, fast-forward
  along the named branch; an existing dest that lacks the
  local branch creates it from the remote's). The refusal
  now fires only when the installed checkout's branch
  differs from the DECLARED branch, and its reason names
  both. With no declaration anywhere, the code path is
  byte-for-byte the old one (test_branch.py F).
- **The generic apply follows.** It grades and replaces
  from the declared-branch clone; the tree it lands is the
  branch's — which carries the plugin's own update verb,
  so the next update runs the verb.
- The shipped snapshot (bin/fleet.json) is refreshed for
  the two rows this tranche moves: cli 0.2.5; ryd 0.5.2
  with "branch": "imbuement-first-class" on its entry.
- SOM-DOC-11016 prescribes no branch field; this build
  records the convention here (a plugin that tracks a
  non-default branch declares it in its manifest; the
  index mirrors it) rather than amending the contract
  from one lane.

### Tests (v0.2.5)

- tests/test_branch.py (new): 10 checks — A: check grades
  available from the declared branch's clone (declaration
  on the index entry; the installed manifest predates the
  field). B: the update lands 0.6.0 along the branch
  through the generic apply, enable sequence run. C: a
  checkout on an undeclared branch grades unknown naming
  both branches; update fails at step check, tree
  untouched. D: the declaration resolves from the
  plugin's own manifest first. E: a plugin carrying its
  own update verb is updated by it, never generically.
  F: no declaration anywhere — the old default-branch
  refusal, verbatim.
- test_plugin version pins moved to 0.2.5. All prior
  suites unchanged in shape.
- Totals on the shipped bytes: run_tests 41/41,
  test_bootstrap 7/7, test_fleetfix 27/27,
  test_fleetrefresh 12/12, test_install 15/15,
  test_package 24/24, test_plugin 14/14,
  test_resolution 13/13, test_self 16/16, test_tui 53/53,
  test_branch 10/10 — **232 checks, all green**, and the
  same total again from a fresh clone of the pushed repo.
  (RYD v0.5.2, the companion ship: 57/57 tree + clone.)
- The fleet index row bumps (cli 0.2.5, ryd 0.5.2) are
  the parent agent's act, as before — with one field
  riding: the index's ryd entry gains
  "branch": "imbuement-first-class", the field this
  build's resolution reads (see the fix, above).

## v0.2.6 — update --all: the whole fleet, one command

Founder, 2026-12-03 ~02:10 PT: "still feel like im
jumping through hoops to update — on cli somacomarchy
update --all need to do them all."

### What was missing (the delta, stated first)

**Everything.** `update --all` did not exist in any form:
the words resolved "all" as a panel name and refused it
as unknown (exit 2 with usage). `check all` and
`install all` were sweeps; update was one press per row,
plus a separate `update --self` errand for the CLI's own
row. The per-row machinery was all there — own verbs,
the generic apply, package routes, the self-update —
behind eleven separate invocations. This tranche is the
sweep itself, its per-row grading, and the self row's
place in it. Nothing underneath was reimplemented.

### The contract as built (`act_update_all`)

1. **Refresh first.** `begin_sweep` — the sweeps'
   discipline since v0.2.1, the grading discipline since
   v0.2.3: the pass grades against the freshly fetched
   index; a failed refresh proceeds on the local copy
   with the failure and the copy's age printed.
2. **Every entry, in index order, graded before it is
   touched.** The grade is the check's own grading
   (`_grade_panel`: the installed check verb parsed by
   act_check_one's reader, else the clone-grade fallback)
   computed quietly; the act is the single update's own
   path:
   - `available` + an installed update verb → the verb
     (the v0.2.5 existence-test preference);
   - `available`, verb-less → the generic apply
     (clone-grade, snapshot, replace, enable), with
     v0.2.5's declared-branch grading honored throughout;
   - `current` / `ahead` → stated, never churned — a
     current row's update verb does not run;
   - no honest grade + a verb → the verb runs (it is the
     authority the grade could not read; the tree states
     the outcome: a moved version is the update, an
     unmoved one was current);
   - no honest grade, verb-less → **refused in place**,
     the reason on the row and receipted: the undeclared
     checkout lands here, both branches named by
     clone_grade, its tree untouched.
   Package entries grade from their route's own record
   (package_grade) and update by re-running the route
   with the sweep's argv tail (`sweep_args` — the seat's
   `--no-restart`, so a pass never restarts the shell
   mid-run); the install-all sweep's package treatment
   carries over (current/ahead stated, grade-unknown
   named and not run blind, not-located named with every
   place looked, script-less entries skipped by design
   with their why).
3. **The CLI itself last.** The cli row is deferred out
   of the index-order loop, and the pass says why on its
   face before the row is processed: this process (the
   pre-update copy) finishes the fleet pass on its own
   bytes; a newer CLI the index serves then runs
   `act_update_self` — unchanged — as the final act. An
   index that serves the installed version (or an older
   one) states the row current (or ahead) and runs
   nothing; an unorderable pair defers to the self
   sequence's own check.
4. **One truthful summary.** Per row, one outcome line
   as it lands; at the end, one summary line — counts
   per bucket (updated with old -> new on the row lines,
   current, ahead, refused, failed, not installed,
   package not located, skipped by design, grade
   unknown, installed-by-route) and the row total, the
   counts adding up by construction — plus, on a
   non-zero exit, the failed rows named. `--json` ends
   with the pass's own object: `{summary: {rows,
   counts}}`. Exit 0 when no row failed or refused;
   stated rows (not installed, ahead, not located, by
   design, grade unknown) are named, not failures — the
   check-all / install-all precedent. One failure never
   aborts the pass: it is receipted and the pass
   continues. The whole pass is one sensitive action,
   gated once at the door (an agent without presence is
   refused whole, exit 3, nothing run). `--dry-run`
   follows the house pattern: the plan prints per row,
   nothing executes — grading subprocesses included.
   The bare spelling `update all` works too, matching
   check/install; the numbered menu's Updates list gains
   "update all (--all)".

### Tests (v0.2.6)

- tests/test_updateall.py (new, 25 checks): ONE fixture
  fleet behind a fixture index repo — the refresh-first
  discipline is proven by the rows themselves, since the
  fixture entries exist nowhere else. In one invocation:
  forma updated through its own verb; a verb-less plugin
  updated through the generic apply; a branch-tracking
  plugin updated along its declared branch; the package
  route re-run with its sweep args (marker and receipt
  at the new record); conversation current (its verb
  never ran); tessera ahead (left as is); the design-only
  package skipped by design; an unlocatable package named
  with the places looked; preflight not installed,
  stated; an undeclared checkout REFUSED in place — both
  branches named, tree byte-untouched — and the pass
  completing the rest around it. The CLI's row, placed
  mid-index in the fixture, runs LAST (the stub log's
  order proves it) under the pass's printed ordering
  statement. Summary counts add up (5 updated, 1 current,
  1 ahead, 1 refused, 1 not installed, 1 package not
  located, 1 skipped by design — 11 rows), the refused
  row is named a failed row, exit 1; the same fleet
  without the rogue exits 0, in text, in --json (the
  final object is the pass summary, counts summing to
  the row count), and under the bare `update all`
  spelling. The agent gate refuses the pass whole; the
  dry-run prints the plan and runs nothing.
- Superseded assertion, updated in place with the
  supersession named: test_fleetfix's menu drive — the
  Updates menu gained an item at position 2, so its
  numeric path to "check forma" moved from 5 to 6.
- test_plugin version pins moved to 0.2.6. All prior
  suites otherwise unchanged and green.
- Totals on the shipped bytes: run_tests 41/41,
  test_bootstrap 7/7, test_branch 10/10,
  test_fleetfix 27/27, test_fleetrefresh 12/12,
  test_install 15/15, test_package 24/24,
  test_plugin 14/14, test_resolution 13/13,
  test_self 16/16, test_tui 53/53,
  test_updateall 25/25 — **257 checks, all green**, and
  the same total again from a fresh clone of the
  pushed repo.

### Snapshot and index

- The shipped snapshot (bin/fleet.json) moves only the
  cli row: 0.2.6.
- The fleet index row bump (cli 0.2.6) is the parent
  agent's act, as before.

## v0.2.7 — the running-build gap, surfaced at update time

Founder box evidence, 2026-12-03 ~03:21 PT: forma would
not open after its update. The forma probe's own
lastVerdict read "verdict: updated plugin 0.3.0 -> 0.3.1
— restart the shell to load it" — the diagnosis existed
in the plugin's state the whole time, but nothing
surfaced it at the point of update; the founder spent
twenty minutes trying doors against a shell still
running the old build. The mechanism is the one the
Bugs harvest identified (SOM-DOC-11067, capability 6):
the shell caches compiled QML per path for its whole
run, so updated QML on disk is not the running build
until the shell restarts.

### The detection method

No plugin list, no verb's word: **the update's own
changed-file set**. `_tree_fingerprint` hashes every
file in the installed tree (.git excluded); two
fingerprints — before the act, after it — diff into the
changed set (`_changed_paths`), and `_qml_in` asks the
one question that strands a running build: does the set
carry a `.qml` path? Those two states are the same two
the verbs' own snapshot and clone hold; the CLI reads
them from the tree itself, so the claim is evidenced
whether the act ran a plugin's verb or the generic
apply. An unreadable tree fingerprints empty — no
evidence, no claim.

### What changed

1. **Update outcomes name the restart when it is
   owed.** In `update --all`, an `updated` row whose
   diff carries QML gains the suffix " — restart the
   shell to load it" (`_update_all_line`), and the pass
   prints one more summary line when any row carried
   it: "N updated plugin(s) carry QML changes: the
   running shell still serves the old build until it
   restarts." (the rows and a `qmlRestart` count ride
   the --json summary object). A single `update <panel>`
   through the panel's own verb prints the CLI outcome
   line in the same shape when its diff carries QML.
   The CLI's own row in the pass is fingerprinted the
   same way — its tree carries Panel.qml like any
   other.
2. **The generic apply's restart clause is earned.**
   Its verdict claimed the restart unconditionally;
   it now diffs its own snapshot against the clone it
   installed and carries the clause only when that
   diff carries QML. A data-only generic update's
   verdict no longer claims a restart it does not owe.
3. **Check surfaces the record a plugin's state
   already carries.** `restart_owed` reads the newest
   verdict in the plugin's own state — both fleet
   shapes: `verdicts.jsonl` ({"ts", "line"} rows, the
   updatelib family) and `ui-state.json`'s `lastVerdict`
   (forma's shape; the file's mtime is its timestamp) —
   across the candidate state dirs the fleet actually
   uses (the panel key, the id's tail,
   `somacomarchy-<tail>`, `<key>-panel`, the dashed
   id; existence decides). The record qualifies only
   when the verdict names an update that landed
   (`updated plugin ... -> V`, with V the version now
   installed) and a shell restart. A `current` row then
   gains the printed note — "installed current;
   running build predates the last update (shell
   restart owed)" — and a `restartOwed` object in
   --json. Read-only; a plugin whose state carries no
   such record gains nothing, and a record that landed
   some other version earns no note.

### The per-plugin half, noted not changed here

The fleet's own update verbs (forma-update,
cli-update, the updatelib family) persist the restart
clause in their verdicts **unconditionally** — that is
where forma's lastVerdict got it, and it is true often
enough (a version bump usually touches QML) but it is
boilerplate, not evidence. Those verbs live in their
own trees and are out of this tranche's reach; the
verb-side refinement — each verb conditions its clause
on its own snapshot/clone diff, the way the generic
apply now does — is the noted follow-up for their next
versions. What this tranche closes is the CLI's side:
the outcome lines, the pass summary, and check now
evidence the gap at the point of update, whatever the
verbs claim.

### Fixtures (tests/test_qmlrestart.py, 15 checks)

One fixture fleet behind a fixture index, in the
updateall harness's shapes: a QML-changing verb update
(single: the CLI outcome line carries the suffix; in
the pass: its row does, and the summary line counts
it), a data-only verb update (no suffix anywhere), a
verbless QML update through the generic apply (row
suffix + the apply verdict's earned clause), a
data-only generic update (no suffix; the verdict does
not claim a restart), and the check notes — forma's
ui-state shape, the verdicts.jsonl shape, a record
that landed another version (no note), and a plugin
with no record at all (no note). test_plugin's version
pins moved to 0.2.7; all prior suites otherwise
unchanged.
- Totals on the shipped bytes: run_tests 41/41,
  test_bootstrap 7/7, test_branch 10/10,
  test_fleetfix 27/27, test_fleetrefresh 12/12,
  test_install 15/15, test_package 24/24,
  test_plugin 14/14, test_qmlrestart 15/15,
  test_resolution 13/13, test_self 16/16,
  test_tui 53/53, test_updateall 25/25 — **272 checks,
  all green**, and the same total again from a fresh
  clone of the pushed repo.

### Snapshot and index

- The shipped snapshot (bin/fleet.json) moves only the
  cli row: 0.2.7.
- The fleet index row bump (cli 0.2.7) is the parent
  agent's act, as before.

## v0.2.8 — forma's lanes, launched from the terminal

The founder's sixth catch (2026-12-03 ~03:32 PT): "the
cli needs to launch somacomarchy forma --blender or
--geometry" — with the naming ruling that the kernel
lane's harvest codename never appears on a product
surface (the lane's public name is GEOMETRY). His forma panel
would not launch on the box that night (the v0.2.7
running-build gap, still owed its shell restart), and
the Blender test he wanted to run — forma's GLB
assembled by the Blender Preflight had just healed
into place — could not depend on the panel. So the
lanes became CLI acts, composing forma's own verbs;
the CLI derives nothing itself.

### What landed

- `somacomarchy forma` resolves forma through the one
  resolution table (short name and full id alike); any
  other use of the name is a usage error naming the two
  lanes. The acts are sensitive-class (they may install
  engines and run builds): an agent actor without
  --human-present refuses with a receipt.
- `--geometry [script]` runs the installed tree's
  forma-run eval --kernel and prints the receipt in the
  CLI's voice: forma's line (volume · watertight · verts
  / faces · ms), the geometry lane's line (volume ·
  valid · closed · counts · pin), the agreement line
  (Δvolume · Δbbox — PASS/DIVERGED, problems named), and
  the run receipt's path. A non-compared kernel block
  (refused / unavailable / failed / unmeasured) prints
  its status and reason instead — stated, never dressed
  as a comparison. --json carries the kernel block and
  the run's outputs in the one object.
- `--blender [script] [--out PATH]` runs forma 0.4.1's
  forma-blender and prints forma's receipt line,
  Blender's ASSEMBLED line, and the PNG path. With a
  script, forma-blender evals fresh; without one, it
  assembles the newest run's GLB (the CLI passes nothing
  and needs no engine for that path).
- Script resolution, one rule both lanes: an existing
  file is a script file; anything else is inline pipe
  text; no argument falls back to the newest run's
  script (the forma-chat pattern) for --geometry and to
  forma-blender's own newest-GLB resolution for
  --blender.
- Prerequisites, in the open: a missing engine
  (state bin/forma) or geometry bridge
  (bin/forma-og-bridge) is installed by forma's own
  install verb as part of the act — stated before it
  runs, its result line printed after; an install
  failure ends the act with the verb's own error. The
  founder's order was that the launch works, not that
  it refuses. Blender is the one hard refusal: absent
  from PATH, --blender refuses naming exactly that,
  BEFORE any install chain (system software is
  Preflight's heal lane, never the CLI's) — the fixture
  proves the refusal precedes the installs with the
  engine also missing.
- The naming ruling rides this build: the kernel lane's
  public name is the GEOMETRY lane (the flag, the
  printed lines, the docs); the harvest codename for
  its source project appears on no product surface —
  swept in the forma tree's READMEs in the same act
  (forma v0.4.1).

### Fixtures

tests/test_forma_lane.py (new, 41 checks) against a
stub forma tree in a fake HOME: the cold geometry act
installs engine then bridge then runs, in that order,
with the installs stated; the warm act installs
nothing; the no-argument fallback hands forma-run the
newest run's script; the no-script refusal names
itself; --json carries the verdict; the blender act
prints forma's receipt, the ASSEMBLED line, and the
PNG path for a script, the newest GLB, and a stated
--out; the missing-Blender refusal names it and runs
no install first; the agent gate refuses and then
admits with presence; dry-run plans without running;
bare `forma` is usage; the full id resolves.
- Totals on the shipped bytes: run_tests 41/41,
  test_bootstrap 7/7, test_branch 10/10,
  test_fleetfix 27/27, test_fleetrefresh 12/12,
  test_install 15/15, test_package 24/24,
  test_plugin 14/14, test_qmlrestart 15/15,
  test_resolution 13/13, test_self 16/16,
  test_tui 53/53, test_updateall 25/25,
  test_forma_lane 41/41 — **313 checks, all green**,
  and the same total again from a fresh clone of the
  pushed repo.

### Snapshot and index

- The shipped snapshot (bin/fleet.json) moves only the
  cli row: 0.2.8.
- The fleet index row bumps (cli 0.2.8, forma 0.4.1)
  are the parent agent's act, as before.

## v0.2.9 — the trusted-verdict gap (update --all, proven end to end)

The founder's seventh catch (2026-12-03 ~04:46 PT:
"somacomarchy update needs to successfully update
everything"), convicted by his own box run of the pass
(~04:58 PT, index @ f7fdfd2): 9 updated, and one
contradiction — the manager's verb printed "verdict:
failed at step check: fleet.json claims 0.1.1 but the
repo's manifest reads 0.1.4 — refusing to install on a
disagreement", and the pass then printed "manager:
updated 0.1.2 -> 0.1.4" over a tree that never moved.

The two halves, each convicted on evidence:

- **The manager's half** (that tree's to fix; named
  here, dispatched separately): manager-install reads
  the manager's OWN fetched index copy
  (~/.local/state/omarchy/somacomarchy-manager/repo/
  fleet.json), refreshed only by manager-fetch — a verb
  nothing in the pass runs. The CLI's refresh writes
  the CLI's copy, a different state dir. The box's copy
  was of the 0.1.1 era, so the verb's disagreement
  check fired against stale data. And the verb exits 0
  on every handled path, failure verdicts included —
  still true at manager HEAD (0.1.4).
- **The CLI's half** (fixed here): the pass trusted the
  verb's exit code, never re-read the tree, and printed
  "updated" from the grade's numbers.

### What landed

- The pass now runs a plugin's update verb CAPTURED
  (_run_update_verb): the output is echoed, the
  verdict line is read, and a "verdict: failed /
  refused" line is a refusal whatever the exit code
  said. The tree is then verified: a verb that
  refused, failed, or exited 0 over an unmoved tree
  falls back to the generic apply (verb_fallback), and
  the row line names the verb's refusal beside the
  outcome — "manager: updated 0.1.2 -> 0.1.4 — via the
  generic apply (its update verb refused: verdict:
  failed at step check: fleet.json claims 0.1.1 ...)".
  A refusal the generic apply cannot settle ends the
  row as refused, the disagreement named. The two
  lines can no longer contradict.
- A check verb's "ahead" for a branch-declaring panel
  is confirmed against the declared branch's clone
  grade before it can strand a row (_grade_panel, and
  the same rule on the single-check surface): RYD's
  0.5.1 verb grades latest from the default branch
  (0.4.0, master) because it predates the branch
  declaration its own 0.5.2 manifest carries; the
  index's declared branch is the authority.
- A single `install <panel>` refreshes the fleet index
  before resolving its target (act_install), and a
  single `check <panel>` refreshes before resolving
  its name (act_check) — install was the one
  fleet-data act that never refreshed, and the
  shipped snapshot it fell back to lacked the widgets
  board entirely: `install widgets` refused as
  "unknown install target" on a fresh box.
- The shipped snapshot (bin/fleet.json) is re-synced
  to the live index (12 entries, the widgets board
  among them; the cli row reads 0.2.9, the standing
  practice).

### Fixtures

- test_updateall gains the refusal scenario (32/32):
  a refuser (the manager's shape — failed verdict,
  exit 0, unmoved tree), a staller (a success verdict
  over an unmoved tree), and branchy2 (a wrong-branch
  "ahead" with the declared branch carrying the
  update) — every row lands, the refusal named, the
  second pass idempotent.
- test_install_refresh (new, 4/4): a target that
  exists only in the refreshed index installs by
  name; a target in no index still refuses, named.
- Fixture repairs the snapshot re-sync forced, each
  a coupling to the old snapshot's contents:
  test_plugin's shipped-data pins (12 entries, the
  sync moment's versions), test_self's list count
  (12), test_tui's install-all adds (the widgets
  board's add joins the list), test_fleetrefresh
  R2's local-copy grade (provenance-relative: the
  expected version is whichever copy the footer
  names). test_updateall's forma fixture verbs are
  honest now: the check verb grades its own tree and
  the update verb moves it — a fixture verb that
  claims an update must land it, under the new law.

### The rehearsal

tests/rehearse_update_all.py (new, re-runnable):
a sandbox HOME, the fleet installed at its previous
releases through the CLI's own install path (a stub
`omarchy` whose plugin add/update do what the
shell's do), the REAL index and repos, two passes.
Phase 1 (the released 0.2.7 driver): every
non-convicted row updated and idempotent — tessera
0.12.1 -> 0.12.2 through its own verb, conversation
0.4.7 -> 0.4.8, mem 0.2.0 -> 0.2.2, forma 0.4.4 ->
0.4.8, preflight 0.4.3 -> 0.4.6, container 0.5.1 ->
0.5.3, widgets 0.1.0 -> 0.1.1, the CLI itself
0.2.7 -> 0.2.8, last; seat stated not-located, theme
by design. Phase 2 (the fixed driver, the box's own
conditions): widgets installed by name; the manager
at 0.1.2 with its fetched copy seeded at the
0.1.1-era index commit c2f279c4 — its verb refuses
in the founder's exact words and the pass lands
0.1.4 via the generic apply with the refusal named;
RYD at 0.5.1 lands at its branch tip 0.5.3 (its own
verb refused at fetch in the sandbox — a
branch-tracking artifact of the hand-made checkout —
and the same fallback carried it). Second phase-2
pass idempotent, exit 0. **REHEARSAL PASSED.** The
founder's box remains the acceptance grade.

### Tallies

- test_bootstrap 7/7, test_branch 10/10,
  test_fleetfix 27/27, test_fleetrefresh 12/12,
  test_install 15/15, test_install_refresh 4/4,
  test_package 24/24, test_plugin 14/14,
  test_qmlrestart 15/15, test_resolution 13/13,
  test_self 16/16, test_tui 53/53,
  test_updateall 32/32, test_forma_lane 41/41,
  run_tests 41/41 — **324 checks, all green**, and
  the same total again from a fresh clone of the
  pushed repo (verified on the shipped bytes,
  b5b6ad6).

### Snapshot and index

- The shipped snapshot is the live index as of the
  ship (see above), cli row 0.2.9.
- The fleet index row bump (cli 0.2.9) is the parent
  agent's act, as before.

## Honest remainders

- The QML is **UNVERIFIED** until it renders on the box —
  the fleet's standing grade for panel QML written on this
  VM (the probe path seam is Qt.resolvedUrl, as with every
  sibling panel). The verbs, the installer, and the update
  grades are suite-proven here; the panel's rendering is
  the box's to prove.
- The TUI's interactive rendering is **UNVERIFIED** until
  it runs on the box (see the v0.2.0 rendering grade,
  above); its headless renders and data path are
  suite-proven here.
- The command's own remainders from SOM-DOC-11051 carry over
  unchanged: the GYST invocation codes are PROVISIONAL, and
  the mem receipt is optional and its absence is stated.
  (The third 0.1.0 remainder — the staging `fleet.json`
  missing the CLI's own row — is closed by v0.1.1, above;
  and the printed table's missing CLI row, the nuance
  v0.1.1 stated, is closed by v0.2.0's fleet-driven list.)
- v0.2.1's clone-grade is a fallback, not an override: a
  verb that grades — even grading `unknown` — keeps its
  grade, and only a verb-less or non-grading tree falls
  through to the clone. (Its branch clause is superseded
  by v0.2.5, above: a branch-checked-out install whose
  branch is DECLARED now grades from the clone of that
  branch; the `unknown` grade remains for checkouts on
  branches nothing declares.)
- The sweeps' index refresh is best-effort by design: on
  a box with no network the refresh fails, the failure and
  the snapshot's age print on the sweep's face, and the
  sweep proceeds — the founder sees the staleness instead
  of being governed by it silently.
- v0.2.2's mediated TUI actions are suite-proven against
  a stub launcher; the real xdg-terminal-exec spawn on
  the box is UNVERIFIED until the founder presses u there
  (the fleet's pattern is device-proven via tessera-deps
  and container-fleet; this face's use of it is new). A
  box already in the stale-binary trap cannot heal
  through its own stale binary's `update --self` — the
  one-time recovery is the tree's bin/cli-install (or the
  panel's Install / Repair); 0.2.2's self-update and
  cli-update then keep tree and copy reconciled on every
  later path.
- The resolution table derives from the fleet data the
  command loads at run time; a box whose fleet data is
  the stale shipped snapshot resolves the snapshot's
  fleet (the sweeps refresh first, and list states the
  data's provenance and age — the D3 discipline, kept).
  v0.2.3 narrows this remainder: the grading acts now
  refresh first (above), so the snapshot's fleet governs
  a grade only under a failed refresh, bannered; the
  non-grading resolutions (open, install target
  resolution) still read the loaded data as it stands.
