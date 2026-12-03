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
  INSTALL --> BIN["~/.local/bin/somacomarchy + fleet.json"]
  INSTALL --> RC["alias block in ~/.bashrc / ~/.zshrc"]
  BIN --> FLEET["the fleet's own verbs, per panel"]
  PANEL -->|Check / Update| CONTRACT["SOM-DOC-11016 update contract vs SoMaCoSF/omarchy-cli"]
  CONTRACT -->|clone grades, fetch advisory| TREE
```

```
manifest.json          id somacomarchy.cli, version 0.1.1
Panel.qml              Status / State / Docs
Probe.qml              bin/cli-probe on an interval
Service.qml            headless probe owner (keepLoaded)
bin/somacomarchy       the command — byte-identical to 11051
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

## Honest remainders

- The QML is **UNVERIFIED** until it renders on the box —
  the fleet's standing grade for panel QML written on this
  VM (the probe path seam is Qt.resolvedUrl, as with every
  sibling panel). The verbs, the installer, and the update
  grades are suite-proven here; the panel's rendering is
  the box's to prove.
- The command's own remainders from SOM-DOC-11051 carry over
  unchanged: the GYST invocation codes are PROVISIONAL, and
  the mem receipt is optional and its absence is stated.
  (The third 0.1.0 remainder — the staging `fleet.json`
  missing the CLI's own row — is closed by v0.1.1, above.)
