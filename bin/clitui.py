#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli TUI | SoMaCoSF
"""clitui — the terminal face of the somacomarchy command.

A face, never a second logic path. Everything this program
knows about the fleet comes from the `somacomarchy` command's
own --json output (list / check), from the fleet.json data file
the command itself reads, and from the SOM-DOC-11058
keybinding data shipped beside it. Every action it takes is an
invocation of the command, so every action writes the
command's own invocation receipt, exactly as a typed verb does.

Renderer: hand-rolled, stdlib only. The alternatives were
weighed in BUILD.md (v0.2.0): textual is not on the box and
would add a toolchain the plugin does not otherwise need;
curses fights headless testing; a pure render function
(state -> styled lines) snapshot-tests at any fixed width and
ships with zero dependencies. The terminal layer is a thin
termios reader under the pure renderer.

Views (Alt+1..4, the tab-seat convention of SOM-DOC-11058):
  FLEET   the fleet table: id, versions, repo state, grade
  DETAIL  one plugin: versions, grade + verdict, repo data,
          its footprint on the box, its 11058 keymap
  LOG     the command's invocations.jsonl, tail-first reading
          order, filterable (f)
  KEYS    the keybinding maps: this TUI's own, the
          container's global map, then every panel's map

Grammar (11058 conventions): Alt+<n> switches views, Ctrl+U
runs the update check (all panels in FLEET, the shown panel
in DETAIL), Ctrl+/ jumps to KEYS, q / Esc backs out, r
refreshes the fleet data. Grades are the command's typed
states (SOM-DOC-11016): current / available / ahead /
unknown, plus the command's own not-installed answer.

Actions (v0.2.2): i installs the selected row, u updates
it (the cli row self-updates), I runs the install-all
sweep. Before 0.2.2 the TUI had NO update action at all —
an installed-but-stale row could be checked and nothing
more ("i cant install update container from the tui",
the founder's box, 2026-12-03). Interactively, install
and update are install-class acts: they run in a DETACHED
terminal of their own (the fleet's pattern — tessera-deps,
container-fleet: xdg-terminal-exec with a bash that stays
open on the verdict), never in the TUI's own raw terminal,
where they would freeze the face for the whole fetch and
die at its runner timeout mid-apply. The TUI states the
spawn and the refresh key; the detached command is the
command itself, typed form, so its receipts and its agent
gate are the command's own. In --dump (and in tests) the
same actions run in-process through the runner, receipted
as before. The header states the TUI's own staleness when
the running copy is behind the index or the installed
plugin tree — a stale face never masquerades as a fleet
failure.

Non-interactive frame: `somacomarchy-tui --dump <view>
[--panel <name>] [--check] [--install <name>]
[--update <name>] [--install-all] [--width N]
[--height N] [--filter <text>]` renders one frame as
plain text and exits — the same data path, for agents and
tests. Install state is shown per row — installed / not
installed / package — the package-route rows (seat,
theme) naming their route class in the grid. Since v0.2.4
the package rows are first-class: i runs the entry's own
package route through the command's install verb, u
re-runs it (a package route is its own update path), and
Ctrl+U grades a package row from the route's own record —
never a plugin add, which would be a wrong-route defect.
A package entry whose data records no installer (the
theme: design-only) states that truth and runs nothing.

Env overrides (tests, embedding):
  SOMACOMARCHY_CMD             the command to face
                               (default: `somacomarchy`
                               beside this file)
  SOMACOMARCHY_KEYBINDINGS_DIR the 11058 data directory
                               (default: keybindings/ beside
                               this file)
  SOMACOMARCHY_FLEET_JSON      passed through to the command;
                               also read here for repo data
  SOMACOMARCHY_TUI_RUNNER      overrides the detached-
                               terminal launcher for
                               install-class actions (tests
                               point it at a logging stub);
                               the fleet's CONTAINER_FLEET_
                               RUNNER convention, same shape
"""

import json
import os
import shlex
import subprocess
import sys

TUI_VERSION = "0.2.4"

HERE = os.path.dirname(os.path.realpath(__file__))
PLUGINS_DIR = os.path.join(os.path.expanduser("~"),
                           ".config", "omarchy", "plugins")
STATE_DIR = os.path.join(
    os.environ.get("XDG_STATE_HOME")
    or os.path.join(os.path.expanduser("~"), ".local", "state"),
    "omarchy", "somacomarchy-cli")
LOG_PATH = os.path.join(STATE_DIR, "invocations.jsonl")

VIEWS = ["fleet", "detail", "log", "keys"]
VIEW_TITLES = {"fleet": "FLEET", "detail": "DETAIL",
               "log": "LOG", "keys": "KEYS"}

# The TUI's own map, stated in the KEYS view. It follows the
# 11058 conventions rather than inventing a grammar: Alt+<n>
# tab seats, Ctrl+U the update check, Ctrl+/ the keys view.
TUI_KEYS = [
    ("Alt+1..4", "Switch views: Fleet / Detail / Log / Keys"),
    ("Up/Down or j/k", "Move the selection / scroll"),
    ("PgUp/PgDn, g/G", "Page / jump to the ends of a view"),
    ("Enter", "Open the selected plugin's detail"),
    ("Ctrl+U", "Update check (all panels; the shown panel "
               "in Detail)"),
    ("Ctrl+/", "Go to the Keys view"),
    ("r", "Refresh the fleet data"),
    ("i", "Install the selected row (Fleet / Detail) — "
          "the command's install verb, in a detached "
          "terminal; a package-route row runs its own "
          "route (the seat's install-seat.sh)"),
    ("u", "Update the selected row (Fleet / Detail) — "
          "the command's update verb, in a detached "
          "terminal; the cli row runs the self-update; a "
          "package-route row re-runs its route"),
    ("I", "Install all missing plugins (the command's "
          "install all sweep)"),
    ("f", "Filter the log (in the Log view)"),
    ("q / Esc", "Back out; q on the Fleet view quits"),
]

GOLD = "gold"
DIM = "dim"
BOLD = "bold"
RED = "red"
PLAIN = "plain"

ANSI = {GOLD: "\x1b[38;5;178m", DIM: "\x1b[2m", BOLD: "\x1b[1m",
        RED: "\x1b[31m", PLAIN: ""}
RESET = "\x1b[0m"


# ---------------- locating the command and its data ----------

def command_path():
    env = os.environ.get("SOMACOMARCHY_CMD")
    if env:
        return env
    return os.path.join(HERE, "somacomarchy")


def keybindings_dir():
    env = os.environ.get("SOMACOMARCHY_KEYBINDINGS_DIR")
    if env:
        return env
    return os.path.join(HERE, "keybindings")


def load_keybindings():
    """{surface_id or 'global': {"keys": [...], "note": ...}}.
    Missing data is a stated absence, never an exception."""
    out = {}
    kdir = keybindings_dir()
    if not os.path.isdir(kdir):
        return out
    for name in sorted(os.listdir(kdir)):
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(kdir, name)) as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict) or "keys" not in data:
            continue
        if name == "global.json":
            surface = "global"
        else:
            surface = data.get("surface") or name[:-len(".json")]
        out[surface] = data
    return out


def load_fleet_entries(cmd=None):
    """The fleet.json rows, from the same candidates the
    command reads (env, then beside the command). Data only:
    versions, repos, statuses, notes. Fleet truth — states and
    grades — comes from the command's --json, never from here.
    """
    candidates = []
    env = os.environ.get("SOMACOMARCHY_FLEET_JSON")
    if env:
        candidates.append(env)
    base = os.path.dirname(os.path.realpath(cmd or command_path()))
    candidates.append(os.path.join(base, "fleet.json"))
    candidates.append(os.path.join(
        PLUGINS_DIR, "somacomarchy.manager", "fleet.seed.json"))
    for path in candidates:
        if os.path.isfile(path):
            try:
                with open(path) as f:
                    data = json.load(f)
                if isinstance(data, list):
                    return data
            except (OSError, ValueError):
                continue
    return []


def read_invocations(limit=None):
    """The command's invocation log, oldest first. A line that
    does not parse is kept as raw text — the log is the
    operator's record, the TUI does not silently drop it."""
    rows = []
    if not os.path.isfile(LOG_PATH):
        return rows
    try:
        with open(LOG_PATH) as f:
            lines = f.readlines()
    except OSError:
        return rows
    for line in lines:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
            if isinstance(rec, dict):
                rec["_raw"] = line
                rows.append(rec)
                continue
        except ValueError:
            pass
        rows.append({"_raw": line})
    if limit:
        rows = rows[-limit:]
    return rows


def plugin_footprint(panel_id):
    """What the plugin's install occupies on this box:
    (present, top-level entries, total bytes)."""
    pdir = os.path.join(PLUGINS_DIR, panel_id)
    if not os.path.isdir(pdir):
        return (False, 0, 0)
    total = 0
    entries = 0
    for root, _dirs, files in os.walk(pdir):
        if root == pdir:
            entries = len(_dirs) + len(files)
        for name in files:
            try:
                total += os.path.getsize(os.path.join(root, name))
            except OSError:
                pass
    return (True, entries, total)


def human_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return "%d %s" % (n, unit) if unit == "B" \
                else "%.1f %s" % (n, unit)
        n = n / 1024.0


# ---------------- the command runner -------------------------

class SubprocessRunner:
    """Invokes the command with --json and parses its single
    JSON object. Returns (obj, exit_code); obj is None when the
    command printed no JSON (its exit code still stands)."""

    def __init__(self, cmd=None, extra_flags=None):
        self.cmd = cmd or command_path()
        self.extra_flags = list(extra_flags or [])

    def __call__(self, argv):
        full = [sys.executable, self.cmd, "--json"] \
            + self.extra_flags + list(argv)
        try:
            proc = subprocess.run(full, capture_output=True,
                                  text=True, timeout=120)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, "spawn-failed: %s" % exc
        obj = None
        if proc.stdout.strip():
            try:
                parsed = json.loads(proc.stdout)
                if isinstance(parsed, dict):
                    obj = parsed
            except ValueError:
                obj = None
        return obj, proc.returncode


# ---------------- the app ------------------------------------

def compare_versions(a, b):
    """Dotted-numeric compare (-1/0/1), None when either side
    is not a dotted-numeric version — the command's own rule
    (SOM-DOC-11016), mirrored so the face grades its own
    staleness by the same arithmetic the command grades the
    fleet by."""
    def parts(v):
        if not isinstance(v, str) or not v:
            return None
        out = []
        for piece in v.strip().lstrip("v").split("."):
            head = ""
            for ch in piece:
                if ch.isdigit():
                    head += ch
                else:
                    break
            if not head:
                return None
            out.append(int(head))
        return out
    pa, pb = parts(a), parts(b)
    if pa is None or pb is None:
        return None
    n = max(len(pa), len(pb))
    pa += [0] * (n - len(pa))
    pb += [0] * (n - len(pb))
    if pa < pb:
        return -1
    if pa > pb:
        return 1
    return 0


def row_package(row):
    """The row's package-route data (the fleet entry's
    `package` object, via the command's list), or {}."""
    pkg = (row or {}).get("package")
    return pkg if isinstance(pkg, dict) else {}


def package_executable(row):
    """True when the row's package route records an
    installer to run. A package row without one (the
    theme: design-only) states its truth and runs
    nothing."""
    return bool(row_package(row).get("script"))


def package_no_route_status(row):
    why = row_package(row).get("why") or row.get("note") \
        or "the fleet data records no package route for it"
    return "%s is package-route with no installer to " \
           "run — %s" % (row["id"], why)


class App:
    def __init__(self, runner=None, fleet_entries=None,
                 keybindings=None, invocations=None,
                 mediated=False):
        self.runner = runner or SubprocessRunner()
        self.fleet_entries = fleet_entries
        self.keybindings = keybindings
        self._invocations = invocations
        # mediated: install-class actions (install, update,
        # install all) spawn a detached terminal instead of
        # running in this process. Set for the interactive
        # face only; --dump and tests run in-process.
        self.mediated = mediated
        self.view = "fleet"
        self.rows = []            # fleet rows (see refresh)
        self.selected = 0
        self.grades = {}          # name -> grade dict
        self.fleet_data = None    # the list object's fleetData
        self.fleet_index = None   # its fleetIndex (the refresh
        # outcome the grading act rode in, v0.2.3)
        self.status = ""
        self.scroll = {"fleet": 0, "detail": 0, "log": 0,
                       "keys": 0}
        self.log_filter = ""
        self.log_scrolled = False   # False = following the tail
        self._log_tail_off = 0
        self.filter_editing = False
        self.edit_buffer = ""
        self.quit = False
        self.checked = False

    # ---- data ----

    def entries(self):
        if self.fleet_entries is None:
            cmd = getattr(self.runner, "cmd", None)
            self.fleet_entries = load_fleet_entries(cmd)
        return self.fleet_entries

    def entry_for(self, panel_id):
        for e in self.entries():
            if e.get("id") == panel_id:
                return e
        return None

    def maps(self):
        if self.keybindings is None:
            self.keybindings = load_keybindings()
        return self.keybindings

    def invocations(self):
        if self._invocations is None:
            self._invocations = read_invocations()
        return self._invocations

    def refresh(self):
        obj, code = self.runner(["list"])
        if obj:
            # The data's provenance rides the list object
            # (v0.2.3): fleetData names the copy the rows were
            # graded against, fleetIndex the refresh outcome
            # of the grading act that produced them. The
            # header states both (fleet_data_line).
            if isinstance(obj.get("fleetData"), dict):
                self.fleet_data = obj["fleetData"]
            if isinstance(obj.get("fleetIndex"), dict):
                self.fleet_index = obj["fleetIndex"]
        rows = []
        if obj and isinstance(obj.get("panels"), list):
            for p in obj["panels"]:
                entry = self.entry_for(p["id"]) or {}
                route = p.get("route") or (
                    "plugin" if p.get("panel", True)
                    else "package")
                rows.append({
                    "name": p["name"], "id": p["id"],
                    "fleetVersion": p.get("fleetVersion"),
                    "installedVersion": p.get("installedVersion"),
                    "repo": p.get("repo") or entry.get("repo"),
                    "repoState": entry.get("status"),
                    "note": entry.get("note"),
                    "panel": p.get("panel", True),
                    "self": bool(p.get("self")),
                    "route": route,
                    # the package route's data + record ride
                    # the row (the command's list computes
                    # them; the fleet entry is the fallback)
                    "package": p.get("package")
                               or entry.get("package"),
                    "routeRecord": p.get("routeRecord"),
                })
        # One probe path (v0.2.1): the rows are the command's
        # list rows, whole. An earlier build appended rows for
        # fleet entries the list had not returned, reading
        # their manifests itself — a second derivation of the
        # same truth, and the surfaces disagreed on the box
        # ("details says installed but menu doesn't"). The
        # fleet entries here now supply only data (repo,
        # status, note — merged above); install state,
        # installed version, and grade are the command's
        # probe result or they are not shown.
        self.rows = rows
        if self.selected >= len(rows):
            self.selected = max(0, len(rows) - 1)
        if obj is None:
            self.status = "list failed (exit %s) — fleet data " \
                          "unavailable" % code
        return obj is not None

    def check_row(self, row):
        """One panel's grade, from the command's check verb.
        Returns the grade dict stored on the row."""
        obj, code = self.runner(["check", row["name"]])
        grade = {"state": None, "current": None, "latest": None,
                 "verdict": None, "basis": None}
        if obj:
            if obj.get("exit") == "not-installed":
                grade["state"] = "not installed"
            else:
                grade["state"] = obj.get("state") or "unknown"
            check = obj.get("check")
            if isinstance(check, dict):
                grade["current"] = check.get("current")
                grade["latest"] = check.get("latest")
                grade["basis"] = check.get("basis")
            grade["basis"] = grade["basis"] or obj.get("basis")
            grade["verdict"] = obj.get("verdict")
            if obj.get("error"):
                grade["verdict"] = obj["error"]
        else:
            grade["state"] = "unknown"
            grade["verdict"] = "check failed (exit %s)" % code
        self.grades[row["name"]] = grade
        return grade

    def check_all(self):
        n, avail = 0, 0
        for row in self.rows:
            # every row grades (v0.2.4): panels by their
            # verbs, package rows from the route's own
            # record — the command's check grades both
            grade = self.check_row(row)
            n += 1
            if grade["state"] == "available":
                avail += 1
        self.checked = True
        self.status = "checked %d row%s — %d update%s " \
                      "available" % (
                          n, "" if n == 1 else "s",
                          avail, "" if avail == 1 else "s")
        # the checks themselves were invocations; the log grew
        self._invocations = None

    def grade_of(self, row):
        return self.grades.get(row["name"])

    def install_state(self, row):
        """installed / not installed / package — from the
        row's route (the shipped data's classification, via
        the command) and its installed version. The package
        label names the route class in the grid; whether a
        package row is installed is its route record (the
        command's list carries it as the installed
        version), and the detail view states it."""
        if row.get("route") == "package":
            return "package"
        return "installed" if row.get("installedVersion") \
            else "not installed"

    def self_stale_line(self):
        """The running copy's own staleness, stated on the
        face (v0.2.2): this TUI's version against the self
        row's fleet version (the index's truth) and its
        installed version (the plugin tree's truth). A stale
        face behind a current tree is the box trap — the
        tree's checks keep saying current while the old copy
        answers — so the gap is named where the operator
        looks first, with the act that closes it."""
        row = None
        for r in self.rows:
            if r.get("self"):
                row = r
                break
        if row is None:
            return None
        fleet = row.get("fleetVersion")
        if fleet and compare_versions(TUI_VERSION, fleet) \
                is not None and compare_versions(
                        TUI_VERSION, fleet) < 0:
            return "this CLI is %s — the fleet index serves " \
                   "%s: select the cli row and press u (or " \
                   "run: somacomarchy update --self)" % (
                       TUI_VERSION, fleet)
        inst = row.get("installedVersion")
        if inst and compare_versions(TUI_VERSION, inst) \
                is not None and compare_versions(
                        TUI_VERSION, inst) < 0:
            return "this CLI copy is %s — the installed " \
                   "plugin tree carries %s: somacomarchy " \
                   "update --self refreshes the installed " \
                   "copy" % (TUI_VERSION, inst)
        return None

    def fleet_data_line(self):
        """The fleet data's age, stated on the face (v0.2.3):
        the rows above were graded against a copy of the
        index, and the copy's age is part of the grade. A
        refresh that failed before this list ran leaves the
        stale banner here — grades may understate available
        updates — in gold, beside the self-staleness line;
        a copy older than the moment it was fetched states
        its age plainly. Nothing is claimed when no list
        has run yet or the data's age is unknown."""
        info = self.fleet_data or {}
        idx = self.fleet_index or {}
        age = info.get("ageSeconds")
        if age is None:
            age = idx.get("ageSeconds")
        kind = info.get("kind") or idx.get("kind") \
            or "snapshot"
        if idx.get("stale"):
            return "fleet data stale — grades may " \
                   "understate available updates (%s copy, " \
                   "age %s)" % (kind, format_age(age))
        if age:
            return "fleet data: %s copy, age %s" \
                   % (kind, format_age(age))
        return None

    def launch_detached(self, args):
        """Spawn one install-class action in a detached
        terminal (the fleet's pattern: xdg-terminal-exec, a
        bash that stays open on the verdict, start_new_
        session). The spawned line is the command itself in
        typed form — same receipts, same agent gate (the
        face's own --actor / --human-present flags ride
        along). SOMACOMARCHY_TUI_RUNNER overrides the
        launcher (tests). Returns (argv, None) on spawn,
        (None, reason) when no terminal could be launched —
        a stated failure, never a silent in-process
        fallback."""
        cmd = getattr(self.runner, "cmd", None) \
            or command_path()
        extra = getattr(self.runner, "extra_flags", []) or []
        line = shlex.join([cmd] + list(extra) + list(args))
        runner = os.environ.get("SOMACOMARCHY_TUI_RUNNER")
        if runner:
            argv = [runner, line]
        else:
            argv = ["xdg-terminal-exec", "--", "bash", "-lc",
                    line + "; echo; echo 'finished — you can "
                           "close this terminal.'; exec bash"]
        try:
            subprocess.Popen(argv, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             start_new_session=True)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, str(exc)
        return argv, None

    def _mediated_status(self, verb, name, args):
        """Run an install-class action the mediated way and
        state the outcome on the status line: the spawn
        (with the refresh instruction) or the failure (with
        the typed command that does the same act by hand).
        Returns True when the action was mediated."""
        argv, err = self.launch_detached(args)
        if argv is not None:
            self.status = "%s %s launched in a terminal " \
                          "(%s) — it receipts in the " \
                          "command's log; press r to refresh " \
                          "when it finishes" % (
                              verb, name,
                              os.path.basename(argv[0]))
        else:
            self.status = "%s %s could not launch a " \
                          "terminal (%s) — run it by hand: " \
                          "somacomarchy %s" % (
                              verb, name, err,
                              " ".join(args))
        self._invocations = None
        return True

    def install_row(self, row):
        """The per-row install action: the command's own
        install verb, or a plain statement of why there is
        nothing to run — a package-route row runs its own
        route through the verb (v0.2.4), an entry whose
        data records no installer states why, an installed
        row is stated, never re-added. Interactively the
        verb runs in a detached terminal (mediated); in
        --dump/tests it runs in-process."""
        if row is None:
            return
        state = self.install_state(row)
        if state == "package":
            if not package_executable(row):
                self.status = package_no_route_status(row)
                return
            if row.get("installedVersion"):
                self.status = "%s is already installed " \
                              "by its package route — not " \
                              "re-run (u refreshes it)" \
                              % row["id"]
                return
            # not installed: fall through — the command's
            # install verb runs the package route
        elif state == "installed":
            self.status = "%s is already installed — not " \
                          "re-added (u updates it)" \
                          % row["name"]
            return
        if self.mediated:
            self._mediated_status("install", row["name"],
                                  ["install", row["name"]])
            return
        obj, code = self.runner(["install", row["name"]])
        if obj and obj.get("exit") == "refused":
            self.status = "install %s refused: %s" % (
                row["name"], obj.get("verdict") or "the "
                "command's gate")
        elif code == 0:
            self.status = "installed %s%s" % (
                row["name"], " (self)" if row.get("self")
                else "")
        else:
            reason = (obj or {}).get("error") \
                or (obj or {}).get("verdict") \
                or "no reason given"
            self.status = "install %s failed (exit %s): %s" \
                          % (row["name"], code, reason)
        self._invocations = None
        self.refresh()

    def update_row(self, row):
        """The per-row update action (v0.2.2 — the TUI had
        none): the command's update verb for the row, the
        self-update sequence for the cli row. A package row
        re-runs its route through the verb (v0.2.4 — the
        route is its own update path, and it installs a
        row that has not run yet); an entry with no
        recorded installer states why; a missing plugin
        row points at i. Every outcome states its reason —
        refused, landed, or failed with the command's own
        verdict."""
        if row is None:
            return
        state = self.install_state(row)
        if state == "package":
            if not package_executable(row):
                self.status = package_no_route_status(row)
                return
            # fall through: the command's update verb
            # re-runs the package route
        elif state == "not installed":
            self.status = "%s is not installed — i " \
                          "installs it" % row["name"]
            return
        args = ["update", "--self"] if row.get("self") \
            else ["update", row["name"]]
        if self.mediated:
            self._mediated_status("update", row["name"],
                                  args)
            return
        obj, code = self.runner(args)
        if obj and obj.get("exit") == "refused":
            self.status = "update %s refused: %s" % (
                row["name"], obj.get("verdict") or "the "
                "command's gate")
        elif code == 0:
            verdict = (obj or {}).get("verdict") or ""
            verdict = verdict[len("verdict: "):] \
                if verdict.startswith("verdict: ") else verdict
            self.status = "updated %s%s" % (
                row["name"], " — %s" % verdict if verdict
                else "")
        else:
            reason = (obj or {}).get("error") \
                or (obj or {}).get("verdict") \
                or "no reason given"
            self.status = "update %s failed (exit %s): %s" \
                          % (row["name"], code, reason)
        self._invocations = None
        self.refresh()

    def install_all(self):
        """The sweep, through the command's `install all`:
        states are re-read afterwards — the box, via the
        command's list, is the truth about what landed. The
        status line tells the whole truth (v0.2.1): "complete"
        is claimed only when every plugin-route row is
        present AND current; rows the index has moved past
        are named as out of step, never folded into a
        completion claim. Interactively the sweep is
        mediated (a detached terminal) like every
        install-class act."""
        if self.mediated:
            self._mediated_status("install", "all",
                                  ["install", "all"])
            return
        _obj, code = self.runner(["install", "all"])
        self._invocations = None
        self.refresh()
        plugin_rows = [r for r in self.rows
                       if r.get("route") == "plugin"]
        missing = [r["name"] for r in plugin_rows
                   if not r.get("installedVersion")]
        outstep = [r["name"] for r in plugin_rows
                   if r.get("installedVersion")
                   and r.get("fleetVersion")
                   and r["installedVersion"]
                   != r["fleetVersion"]]
        # package rows are in the sweep's counts too
        # (v0.2.4): an executable-route row still without
        # its route record afterwards is named — its
        # package was not located, or its route failed;
        # the command's log carries the receipt. A
        # design-only row is not missing: nothing exists
        # to install.
        pkg_missing = [r["name"] for r in self.rows
                       if r.get("route") == "package"
                       and package_executable(r)
                       and not r.get("installedVersion")]
        pkg_clause = ""
        if pkg_missing:
            pkg_clause = "; package-route row(s) still " \
                         "not installed (%s) — the " \
                         "package was not located or its " \
                         "route failed" % ", ".join(
                             pkg_missing)
        if code != 0:
            self.status = "install all exited %s — rows " \
                          "refreshed, states are the truth" \
                          % code
        elif missing:
            self.status = "install all done — %d plugin-route" \
                          " row(s) still missing (%s)%s" % (
                              len(missing), ", ".join(missing),
                              pkg_clause)
        elif outstep:
            self.status = "install all done — every " \
                          "plugin-route row is present; %d " \
                          "out of step with the index (%s) — " \
                          "update them per-row (the command's " \
                          "update verb)%s" % (
                              len(outstep), ", ".join(outstep),
                              pkg_clause)
        elif pkg_missing:
            self.status = "install all done — every " \
                          "plugin-route row present and " \
                          "current%s" % pkg_clause
        else:
            self.status = "install all complete — every " \
                          "row present and current (plugin " \
                          "adds and package routes alike)"

    def selected_row(self):
        if not self.rows:
            return None
        return self.rows[self.selected]

    def tally(self):
        installed = sum(1 for r in self.rows
                        if r["installedVersion"])
        avail = sum(1 for r in self.rows
                    if (self.grade_of(r) or {}).get("state")
                    == "available")
        parts = ["%d fleet" % len(self.rows),
                 "%d installed" % installed]
        if self.checked:
            parts.append("%d update%s available"
                         % (avail, "" if avail == 1 else "s"))
        return " · ".join(parts)

    # ---- input ----

    def handle_key(self, key):
        if self.filter_editing:
            if key == "enter":
                self.log_filter = self.edit_buffer
                self.filter_editing = False
                self.scroll["log"] = 0
                self.log_scrolled = False  # follow the filtered tail
            elif key == "esc":
                self.filter_editing = False
            elif key == "backspace":
                self.edit_buffer = self.edit_buffer[:-1]
            elif len(key) == 1 and key.isprintable():
                self.edit_buffer += key
            return
        if key == "ctrl+/":
            self.view = "keys"
            return
        if key.startswith("alt+") and key[4:].isdigit():
            n = int(key[4:])
            if 1 <= n <= len(VIEWS):
                self.view = VIEWS[n - 1]
            return
        if key == "ctrl+u":
            if self.view == "detail":
                row = self.selected_row()
                if row and (row["panel"]
                            or row.get("route") == "package"):
                    grade = self.check_row(row)
                    self.checked = True
                    self.status = "check %s: %s" % (
                        row["name"], grade["state"])
                    self._invocations = None
            else:
                self.check_all()
            return
        if key == "r" and self.view in ("fleet", "detail"):
            if self.refresh():
                self.status = "fleet data refreshed"
            return
        if key == "i" and self.view in ("fleet", "detail"):
            self.install_row(self.selected_row())
            return
        if key == "u" and self.view in ("fleet", "detail"):
            self.update_row(self.selected_row())
            return
        if key == "I" and self.view in ("fleet", "detail"):
            self.install_all()
            return
        if self.view == "fleet":
            self._fleet_key(key)
        elif self.view == "detail":
            self._scroll_key(key, "detail")
            if key in ("q", "esc"):
                self.view = "fleet"
        elif self.view == "log":
            if key == "f":
                self.filter_editing = True
                self.edit_buffer = self.log_filter
            else:
                self._scroll_key(key, "log")
                if key in ("q", "esc"):
                    self.view = "fleet"
        elif self.view == "keys":
            self._scroll_key(key, "keys")
            if key in ("q", "esc"):
                self.view = "fleet"

    def _fleet_key(self, key):
        n = len(self.rows)
        if key in ("down", "j"):
            self.selected = min(n - 1, self.selected + 1)
        elif key in ("up", "k"):
            self.selected = max(0, self.selected - 1)
        elif key == "pagedown":
            self.selected = min(n - 1, self.selected + 10)
        elif key == "pageup":
            self.selected = max(0, self.selected - 10)
        elif key == "g":
            self.selected = 0
        elif key == "G":
            self.selected = max(0, n - 1)
        elif key == "enter":
            if self.rows:
                self.view = "detail"
                self.scroll["detail"] = 0
        elif key == "q":
            self.quit = True
        elif key == "esc":
            pass  # top level: Esc is a no-op by design (11058)

    def _scroll_key(self, key, view):
        if view == "log" and not self.log_scrolled:
            # first scroll key materializes the tail offset,
            # then the key applies on top of it
            self.scroll["log"] = self._log_tail_off
            self.log_scrolled = True
        cur = self.scroll[view]
        if key in ("down", "j"):
            self.scroll[view] = cur + 1
        elif key in ("up", "k"):
            self.scroll[view] = max(0, cur - 1)
        elif key == "pagedown":
            self.scroll[view] = cur + 10
        elif key == "pageup":
            self.scroll[view] = max(0, cur - 10)
        elif key == "g":
            self.scroll[view] = 0
        elif key == "G":
            self.scroll[view] = 1 << 30  # clamped at render


# ---------------- rendering (pure) ---------------------------
# A frame is a list of lines; a line is a list of (text, style)
# spans. plain() flattens a frame to text for --dump and the
# tests; the terminal layer maps styles to ANSI.

def span(text, style=PLAIN):
    return (text, style)


def plain(frame):
    return ["".join(t for t, _s in line) for line in frame]


def clip(text, width):
    if len(text) <= width:
        return text
    return text[:max(0, width - 1)] + "…"


def format_age(seconds):
    """The command's age format, mirrored (the TUI states
    the same ages the command prints)."""
    if seconds is None:
        return "unknown age"
    if seconds < 90:
        return "%ds" % seconds
    if seconds < 5400:
        return "%dm" % (seconds // 60)
    if seconds < 172800:
        return "%dh" % (seconds // 3600)
    return "%dd" % (seconds // 86400)


def wrap(text, width, indent=""):
    out = []
    line = indent
    for word in (text or "").split():
        if len(line) + len(word) + 1 > width and line.strip():
            out.append(line)
            line = indent + word
        else:
            line = line + (" " if line.strip() else "") + word
    if line.strip() or not out:
        out.append(line)
    return out


def header_lines(app, width):
    tabs = []
    for i, v in enumerate(VIEWS, 1):
        label = "%d %s" % (i, VIEW_TITLES[v])
        tabs.append(span(label, GOLD if v == app.view else DIM))
        tabs.append(span("  ", DIM))
    left = [span("SOMACOMARCHY ", BOLD)] + tabs
    tally = app.tally()
    used = sum(len(t) for t, _s in left)
    pad = max(1, width - used - len(tally))
    line = left + [span(" " * pad, DIM), span(tally, DIM)]
    rule = [span("─" * width, DIM)]
    lines = [line, rule]
    stale = app.self_stale_line()
    if stale:
        lines.append([span(clip(stale, width), GOLD)])
    data = app.fleet_data_line()
    if data:
        idx = app.fleet_index or {}
        lines.append([span(clip(data, width),
                           GOLD if idx.get("stale") else DIM)])
    return lines


def footer_lines(app, width):
    if app.filter_editing:
        return [[span("filter: ", DIM),
                 span(app.edit_buffer + "▌", PLAIN)],
                [span("Enter apply · Esc cancel", DIM)]]
    hints = {
        "fleet": "↑↓ move · Enter detail · Ctrl+U check all "
                 "· i install · u update · I install all · "
                 "Alt+1..4 views · Ctrl+/ keys · q quit",
        "detail": "Ctrl+U check this panel · i install · "
                  "u update · r refresh · q/Esc back · "
                  "Alt+1 fleet",
        "log": "f filter · ↑↓ scroll · q/Esc back",
        "keys": "↑↓ scroll · q/Esc back · Alt+1 fleet",
    }
    lines = []
    if app.status:
        lines.append([span(clip(app.status, width), PLAIN)])
    lines.append([span(clip(hints[app.view], width), DIM)])
    return lines


def window(lines, scroll, height):
    """The visible slice of a scrollable line list; clamps the
    scroll offset to the content. Returns (slice, clamped)."""
    if height <= 0:
        return [], 0
    max_scroll = max(0, len(lines) - height)
    off = min(scroll, max_scroll)
    return lines[off:off + height], off


def render_fleet(app, width, height):
    lines = []
    if not app.rows:
        lines.append([span("no fleet data — the command's list "
                           "returned nothing", DIM)])
        return lines
    hdr = "%-12s %-28s %-9s %-9s %-13s %-13s %s" % (
        "name", "id", "fleet", "installed", "grade", "install",
        "repo state")
    lines.append([span(clip(hdr, width), DIM)])
    for i, row in enumerate(app.rows):
        grade = app.grade_of(row)
        gtext = grade["state"] if grade else "—"
        gstyle = {"available": GOLD, "current": PLAIN,
                  "unknown": RED, "refused": RED}.get(gtext, DIM)
        selected = i == app.selected
        marker = "▸ " if selected else "  "
        name_text = row["name"] + (" [self]" if row.get("self")
                                   else "")
        pre = "%-12s %-28s %-9s %-9s " % (
            name_text, row["id"], row["fleetVersion"] or "-",
            row["installedVersion"] or "—")
        istate = app.install_state(row)
        rest = " %s" % (row["repoState"] or "")
        base = BOLD if selected else PLAIN
        line = [span(marker, GOLD if selected else PLAIN),
                span(pre, base),
                span("%-13s" % gtext, gstyle),
                span(" %-13s" % istate,
                     PLAIN if istate == "installed" else DIM),
                span(rest, base)]
        flat = "".join(t for t, _s in line)
        if len(flat) > width:
            line = [span(clip(flat, width), base)]
            if selected:
                line = [span("▸ ", GOLD),
                        span(clip(flat[2:], width - 2), base)]
        lines.append(line)
    view, _off = window(lines, app.selected - 2
                        if app.selected > 2 else 0, height)
    return view


def render_detail(app, width):
    row = app.selected_row()
    if not row:
        return [[span("no plugin selected", DIM)]]
    lines = []
    lines.append([span(row["id"], BOLD)])
    lines.append([span("name      %s" % row["name"])])
    if row.get("self"):
        lines.append([span(
            "self      the command's own plugin — "
            "`somacomarchy update cli` (or update --self) "
            "runs its check, apply, and installed-copy "
            "refresh", GOLD)])
    lines.append([span("fleet     %s" % (row["fleetVersion"]
                                         or "-"))])
    lines.append([span("installed %s" % (
        row["installedVersion"] or "— not installed"))])
    istate = app.install_state(row)
    if istate == "package":
        pkg = row_package(row)
        if pkg.get("script") and row["installedVersion"]:
            lines.append([span(
                "install   package route — installed; "
                "u re-runs %s (the route is its own "
                "update path)" % pkg["script"], DIM)])
        elif pkg.get("script"):
            lines.append([span(
                "install   package route — i runs its "
                "route (%s); u re-runs it" % pkg["script"],
                DIM)])
        else:
            lines.append([span(
                "install   package route — %s" % (
                    pkg.get("why") or row.get("note")
                    or "not a plugin add"), DIM)])
        rec = row.get("routeRecord")
        if rec:
            lines.append([span(
                "record    %s — the route's receipt "
                "(%s%s)" % (
                    rec.get("version") or "?",
                    rec.get("receipt") or "?",
                    ", installed %s" % rec["installedAt"]
                    if rec.get("installedAt") else ""), DIM)])
    elif istate == "installed":
        lines.append([span("install   installed — u "
                           "updates it (fleet %s)"
                           % (row["fleetVersion"] or "-"))])
    else:
        lines.append([span("install   not installed — i "
                           "installs it (omarchy plugin add)")])
    grade = app.grade_of(row)
    if grade:
        lines.append([span("grade     %s" % grade["state"],
                           GOLD if grade["state"] == "available"
                           else PLAIN)])
        if grade.get("current") or grade.get("latest"):
            lines.append([span("check     %s -> %s" % (
                grade.get("current") or "?",
                grade.get("latest") or "?"))])
        if grade.get("basis"):
            lines.append([span("basis     %s" % grade["basis"],
                               DIM)])
        if grade.get("verdict"):
            for wl in wrap("verdict   %s" % grade["verdict"],
                           width):
                lines.append([span(wl)])
    else:
        lines.append([span("grade     — (Ctrl+U checks)",
                           DIM)])
    if row.get("repo"):
        lines.append([span("repo      %s" % row["repo"])])
    if row.get("repoState"):
        lines.append([span("repo state %s" % row["repoState"])])
    present, entries, total = plugin_footprint(row["id"])
    if present:
        lines.append([span("footprint %s · %d top-level "
                           "entries · %s" % (
                               os.path.join(PLUGINS_DIR,
                                            row["id"]),
                               entries, human_bytes(total)))])
    else:
        lines.append([span("footprint not installed at %s"
                           % os.path.join(PLUGINS_DIR,
                                          row["id"]), DIM)])
    if row.get("note"):
        lines.append([span("")])
        for wl in wrap(row["note"], width, indent=""):
            lines.append([span(wl, DIM)])
    lines.append([span("")])
    lines.append([span("KEYS — %s (SOM-DOC-11058)" % row["id"],
                       BOLD)])
    kmap = app.maps().get(row["id"])
    if kmap:
        for e in kmap.get("keys", []):
            lines.append([span("  %-18s %s" % (
                e.get("key", ""), e.get("gloss", "")))])
            if e.get("context"):
                lines.append([span("  %-18s (%s)" % (
                    "", e["context"]), DIM)])
    else:
        lines.append([span("  this surface declares no keys "
                           "of its own", DIM)])
    return lines


def render_log(app, width):
    rows = app.invocations()
    if app.log_filter:
        needle = app.log_filter.lower()
        rows = [r for r in rows
                if needle in r.get("_raw", "").lower()]
    lines = []
    total = len(app.invocations())
    lines.append([span("invocations — %d of %d records%s"
                       % (len(rows), total,
                          " · filter %r" % app.log_filter
                          if app.log_filter else ""), DIM)])
    for r in rows:
        if "uuid" not in r:
            lines.append([span(clip(r.get("_raw", ""), width),
                               DIM)])
            continue
        text = "%s  %-14s %-12s %-10s %s" % (
            (r.get("ts") or "")[11:19] or (r.get("ts") or ""),
            r.get("actor") or "", r.get("action") or "",
            r.get("target") or "-",
            r.get("exit") if r.get("exit") is not None else "")
        if r.get("verdict"):
            text += "  %s" % r["verdict"]
        style = RED if r.get("exit") in ("refused",
                                         "not-installed") else PLAIN
        lines.append([span(clip(text, width), style)])
    if not rows:
        lines.append([span("no invocation records%s" % (
            " match the filter" if app.log_filter else ""),
            DIM)])
    return lines


def render_keys(app, width):
    lines = []
    lines.append([span("THIS TUI", BOLD)])
    for key, gloss in TUI_KEYS:
        lines.append([span("  %-18s %s" % (key, gloss))])
    maps = app.maps()
    if not maps:
        lines.append([span("")])
        lines.append([span("keybinding data not found at %s — "
                           "the maps ship with SOM-DOC-11058"
                           % keybindings_dir(), DIM)])
        return lines
    glob = maps.get("global")
    if glob:
        lines.append([span("")])
        lines.append([span("GLOBAL — the container's map "
                           "(SOM-DOC-11058)", BOLD)])
        for e in glob.get("keys", []):
            lines.append([span("  %-18s %s" % (
                e.get("key", ""), e.get("gloss", "")))])
    for surface in sorted(maps):
        if surface == "global":
            continue
        lines.append([span("")])
        lines.append([span(surface.upper(), BOLD)])
        for e in maps[surface].get("keys", []):
            text = "  %-18s %s" % (e.get("key", ""),
                                   e.get("gloss", ""))
            lines.append([span(clip(text, width))])
            if e.get("context"):
                lines.append([span("  %-18s (%s)" % (
                    "", e["context"]), DIM)])
    return lines


def render(app, width, height):
    head = header_lines(app, width)
    foot = footer_lines(app, width)
    body_h = max(1, height - len(head) - len(foot))
    if app.view == "fleet":
        body = render_fleet(app, width, body_h)
    elif app.view == "detail":
        all_lines = render_detail(app, width)
        body, app.scroll["detail"] = window(
            all_lines, app.scroll["detail"], body_h)
    elif app.view == "log":
        all_lines = render_log(app, width)
        app._log_tail_off = max(0, len(all_lines) - body_h)
        off = app.scroll["log"] if app.log_scrolled \
            else app._log_tail_off
        body, _ = window(all_lines, off, body_h)
    elif app.view == "keys":
        all_lines = render_keys(app, width)
        body, app.scroll["keys"] = window(
            all_lines, app.scroll["keys"], body_h)
    else:
        body = []
    frame = head + body
    while len(frame) < height - len(foot):
        frame.append([span("")])
    return frame + foot

# ---------------- terminal layer -----------------------------

def ansi_line(line, width):
    out = []
    used = 0
    for text, style in line:
        if used >= width:
            break
        text = text[:width - used]
        used += len(text)
        if style != PLAIN:
            out.append(ANSI[style] + text + RESET)
        else:
            out.append(text)
    return "".join(out)


def read_key(fd):
    """One symbolic key from a raw-mode fd, or None on EOF.
    Escape sequences are disambiguated with a short wait: a
    bare Esc arrives alone, Alt+<key> and CSI sequences arrive
    together."""
    import select
    b = os.read(fd, 1)
    if not b:
        return None
    if b == b"\x1b":
        ready, _, _ = select.select([fd], [], [], 0.05)
        if not ready:
            return "esc"
        b2 = os.read(fd, 1)
        if b2 == b"[":
            seq = b""
            while True:
                c = os.read(fd, 1)
                seq += c
                if c.isalpha() or c == b"~":
                    break
            table = {b"A": "up", b"B": "down", b"C": "right",
                     b"D": "left", b"H": "home", b"F": "end",
                     b"5~": "pageup", b"6~": "pagedown",
                     b"Z": "shift+tab"}
            return table.get(seq, "unknown")
        if b2 == b"\r" or b2 == b"\n":
            return "alt+enter"
        ch = b2.decode("utf-8", "replace")
        if ch.isdigit():
            return "alt+" + ch
        return "alt+" + ch
    if b == b"\x15":
        return "ctrl+u"
    if b == b"\x1f":
        return "ctrl+/"
    if b in (b"\r", b"\n"):
        return "enter"
    if b == b"\x7f":
        return "backspace"
    if b == b"\x09":
        return "tab"
    return b.decode("utf-8", "replace")


def run_interactive(app):
    import termios
    import tty
    fd = sys.stdin.fileno()
    if not sys.stdin.isatty():
        sys.stderr.write(
            "somacomarchy-tui: the TUI needs a terminal; "
            "use --dump <view> for a single frame\n")
        return 2
    old = termios.tcgetattr(fd)
    out = sys.stdout
    try:
        tty.setraw(fd)
        out.write("\x1b[?1049h\x1b[?25l")
        out.flush()
        while not app.quit:
            import shutil
            size = shutil.get_terminal_size((100, 30))
            frame = render(app, size.columns, size.lines)
            buf = ["\x1b[H"]
            for line in frame[:size.lines]:
                buf.append(ansi_line(line, size.columns))
                buf.append("\x1b[K\r\n")
            buf.append("\x1b[J")
            out.write("".join(buf))
            out.flush()
            key = read_key(fd)
            if key is None:
                break
            app.handle_key(key)
    finally:
        out.write("\x1b[?25h\x1b[?1049l")
        out.flush()
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    return 0


# ---------------- main ---------------------------------------

def parse_dump_args(argv):
    opts = {"view": None, "panel": None, "check": False,
            "width": 100, "height": 40, "filter": "",
            "install": None, "install_all": False,
            "update": None}
    args = list(argv)
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--dump" and i + 1 < len(args):
            opts["view"] = args[i + 1]
            i += 2
        elif a == "--panel" and i + 1 < len(args):
            opts["panel"] = args[i + 1]
            i += 2
        elif a == "--check":
            opts["check"] = True
            i += 1
        elif a == "--install" and i + 1 < len(args):
            opts["install"] = args[i + 1]
            i += 2
        elif a == "--update" and i + 1 < len(args):
            opts["update"] = args[i + 1]
            i += 2
        elif a == "--install-all":
            opts["install_all"] = True
            i += 1
        elif a == "--width" and i + 1 < len(args):
            opts["width"] = int(args[i + 1])
            i += 2
        elif a == "--height" and i + 1 < len(args):
            opts["height"] = int(args[i + 1])
            i += 2
        elif a == "--filter" and i + 1 < len(args):
            opts["filter"] = args[i + 1]
            i += 2
        else:
            i += 1
    return opts


def main(argv):
    args = list(argv[1:])
    if "--version" in args or (args and args[0] == "version"):
        print("somacomarchy-tui %s" % TUI_VERSION)
        return 0
    if args and args[0] in ("-h", "--help", "help"):
        print(__doc__.split("Env overrides")[0])
        return 0
    extra = []
    if "--human-present" in args:
        extra.append("--human-present")
        args.remove("--human-present")
    for a in list(args):
        if a == "--actor" :
            idx = args.index(a)
            if idx + 1 < len(args):
                extra += ["--actor", args[idx + 1]]
                del args[idx:idx + 2]
        elif a.startswith("--actor="):
            extra.append(a)
            args.remove(a)
    app = App(runner=SubprocessRunner(extra_flags=extra))
    if "--dump" in args:
        opts = parse_dump_args(args)
        if opts["view"] not in VIEWS:
            sys.stderr.write("usage: --dump <%s>\n"
                             % "|".join(VIEWS))
            return 2
        app.refresh()
        if opts["panel"]:
            for i, row in enumerate(app.rows):
                if row["name"] == opts["panel"] \
                        or row["id"] == opts["panel"]:
                    app.selected = i
                    break
        if opts["install"]:
            for row in app.rows:
                if row["name"] == opts["install"] \
                        or row["id"] == opts["install"]:
                    app.install_row(row)
                    break
        if opts["update"]:
            for row in app.rows:
                if row["name"] == opts["update"] \
                        or row["id"] == opts["update"]:
                    app.update_row(row)
                    break
        if opts["install_all"]:
            app.install_all()
        if opts["check"]:
            if opts["view"] == "detail":
                row = app.selected_row()
                if row and row["panel"]:
                    app.check_row(row)
                    app.checked = True
            else:
                app.check_all()
        app.view = opts["view"]
        if opts["filter"]:
            app.log_filter = opts["filter"]
        frame = render(app, opts["width"], opts["height"])
        for line in plain(frame):
            print(line)
        return 0
    app.mediated = True
    app.refresh()
    return run_interactive(app)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
