#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli TUI | SoMaCoSF
"""TUI tests (v0.2.0): headless renders of bin/clitui.py
against a fake runner carrying fixture command JSON — the
fleet view lists every row, the detail view shows the
selected plugin's 11058 keymap, the keys view renders both
scopes, a check action invokes the (stubbed) verb and the
grade lands in the row, and the self row gets the fleet's
own treatment. Plus end-to-end --dump frames against the
carried suite's stub HOME (tests/run_tests.py fixtures),
where the check action runs the real command against stub
panel verbs.

Run: python3 tests/test_tui.py   (exit 0 = all green)
"""

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from importlib.machinery import SourceFileLoader

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
LAUNCHER = os.path.join(BIN, "somacomarchy-tui")

PASS = []
FAIL = []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("ok   %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s  %s" % (name, detail))


def load_module(name, path):
    loader = SourceFileLoader(name, path)
    spec = importlib.util.spec_from_loader(name, loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


tui = load_module("clitui", os.path.join(BIN, "clitui.py"))
rt = load_module("run_tests", os.path.join(HERE, "run_tests.py"))


LIST_OBJ = {"panels": [
    {"name": "conversation", "id": "somacomarchy.conversation",
     "fleetVersion": "0.4.1", "installedVersion": "0.4.1",
     "panel": True, "self": False, "route": "plugin"},
    {"name": "forma", "id": "somacomarchy.forma",
     "fleetVersion": "0.3.0", "installedVersion": "0.2.0",
     "panel": True, "self": False, "route": "plugin"},
    {"name": "cli", "id": "somacomarchy.cli",
     "fleetVersion": "0.2.0", "installedVersion": "0.2.0",
     "panel": True, "self": True, "route": "plugin"},
    {"name": "seat", "id": "somacomarchy.imbue-seat",
     "fleetVersion": "1.0.0", "installedVersion": None,
     "panel": False, "self": False, "route": "package"},
    {"name": "preflight", "id": "somacomarchy.preflight",
     "fleetVersion": "0.2.2", "installedVersion": None,
     "panel": True, "self": False, "route": "plugin"},
]}

FLEET_ENTRIES = [
    {"id": "somacomarchy.conversation",
     "repo": "https://github.com/SoMaCoSF/omarchy-conversation",
     "status": "built", "note": "the chat surface"},
    {"id": "somacomarchy.forma",
     "repo": "https://github.com/SoMaCoSF/omarchy-forma",
     "status": "built", "note": "the modeling engine panel"},
    {"id": "somacomarchy.cli",
     "repo": "https://github.com/SoMaCoSF/omarchy-cli",
     "status": "built", "note": "the carrier"},
    {"id": "somacomarchy.imbue-seat",
     "repo": None, "status": "built",
     "note": "package route, no plugin door"},
    {"id": "somacomarchy.preflight",
     "repo": "https://github.com/SoMaCoSF/omarchy-preflight",
     "status": "built", "note": "the box, graded"},
]

CHECKS = {
    "conversation": {"state": "current",
                     "check": {"current": "0.4.1",
                               "latest": "0.4.1"},
                     "exit": 0, "verdict": None},
    "forma": {"state": "available",
              "check": {"current": "0.2.0", "latest": "0.3.0"},
              "exit": 0,
              "verdict": "verdict: updated plugin available"},
    "cli": {"state": "current",
            "check": {"current": "0.2.0", "latest": "0.2.0"},
            "exit": 0, "verdict": None},
    "preflight": {"state": "current",
                  "check": {"current": "0.2.2",
                            "latest": "0.2.2"},
                  "exit": 0, "verdict": None},
    # the package row grades too (v0.2.4): from the route's
    # own record — here unknown, no package located
    "seat": {"state": "unknown",
             "check": {"current": "0.34.48", "latest": None,
                       "basis": "package route record"},
             "exit": "unknown",
             "error": "no package located to grade "
                      "against"},
}

def _rec(uuid, ts, actor, action, target, exit_, verdict):
    rec = {"uuid": uuid, "ts": ts, "actor": actor,
           "action": action, "target": target, "exit": exit_,
           "verdict": verdict}
    rec["_raw"] = json.dumps(rec)
    return rec


INVOCATIONS = [
    _rec("u1", "2026-12-02T21:00:01-0800", "human", "list",
         None, 0, None),
    _rec("u2", "2026-12-02T21:01:02-0800", "human", "check",
         "forma", 0, "verdict: fine"),
    _rec("u3", "2026-12-02T21:02:03-0800", "agent:conversation",
         "update", "forma", "refused", "refused: sensitive"),
]


class FakeRunner:
    def __init__(self):
        self.calls = []
        self.cmd = os.path.join(BIN, "somacomarchy")

    def __call__(self, argv):
        self.calls.append(list(argv))
        if argv[0] == "list":
            return LIST_OBJ, 0
        if argv[0] == "check":
            return CHECKS[argv[1]], 0
        if argv[0] == "install" and argv[1] == "all":
            return None, 0  # the sweep streams its receipts
        if argv[0] == "install":
            return {"action": "install", "exit": 0,
                    "verdict": None}, 0
        return None, 1


def make_app():
    return tui.App(runner=FakeRunner(),
                   fleet_entries=FLEET_ENTRIES,
                   invocations=list(INVOCATIONS))


def frame_text(app, width=100, height=30):
    return "\n".join(tui.plain(tui.render(app, width, height)))


def main():
    # -- fleet view lists all rows from the fixture --
    app = make_app()
    check("refresh loads the fixture rows", app.refresh()
          and len(app.rows) == 5)
    text = frame_text(app)
    check("fleet view lists every fixture row",
          all(s in text for s in
              ("conversation", "somacomarchy.conversation",
               "forma", "somacomarchy.forma", "cli",
               "somacomarchy.cli", "seat",
               "somacomarchy.imbue-seat", "preflight",
               "somacomarchy.preflight")), text[:400])
    check("header tally carries the command's counts",
          "5 fleet · 3 installed" in text, text[:200])
    cli_line = [l for l in text.split("\n")
                if "somacomarchy.cli" in l][0]
    check("the self row is tagged in the fleet view",
          "[self]" in cli_line, cli_line)

    # -- the check action: stubbed verb invoked, grade lands --
    app.check_all()
    called = [c for c in app.runner.calls if c[0] == "check"]
    check("check action invokes the verb per row — "
          "panels and package rows alike (v0.2.4: a "
          "package row grades from its route's record; "
          "before, doorless rows were never checked)",
          ["check", "forma"] in called
          and ["check", "cli"] in called
          and ["check", "seat"] in called,
          str(called))
    seat = [r for r in app.rows if r["name"] == "seat"][0]
    check("the package row's grade lands from its route "
          "record (unknown, reason stated)",
          app.grade_of(seat)["state"] == "unknown"
          and "no package located" in (
              app.grade_of(seat)["verdict"] or ""))
    forma = [r for r in app.rows if r["name"] == "forma"][0]
    check("the grade lands in the row",
          app.grade_of(forma)["state"] == "available"
          and app.grade_of(forma)["latest"] == "0.3.0")
    text = frame_text(app)
    forma_line = [l for l in text.split("\n")
                  if "somacomarchy.forma" in l][0]
    check("the fleet row shows the grade",
          "available" in forma_line, forma_line)
    check("the tally counts the update",
          "1 update available" in text, text[:200])

    # -- install states render per row, from route + data --
    def row_line(pid):
        lines = [l for l in frame_text(app).split("\n")
                 if pid in l]
        return lines[0] if lines else ""
    check("install state per row: installed / not installed "
          "/ package",
          "installed" in row_line("somacomarchy.forma")
          and "not installed" in row_line(
              "somacomarchy.preflight")
          and "package" in row_line("somacomarchy.imbue-seat"),
          row_line("somacomarchy.preflight"))

    # -- install actions: the verb runs only where it should --
    app = make_app()
    app.refresh()
    app.selected = 4  # preflight: plugin-route, not installed
    app.handle_key("i")
    check("i on a missing plugin row runs the command's "
          "install verb",
          ["install", "preflight"] in app.runner.calls
          and app.status.startswith("installed preflight"),
          str(app.runner.calls) + app.status)
    app.selected = 3  # seat: package-route, no route data
    before = list(app.runner.calls)
    app.handle_key("i")
    check("i on a package-route row with no recorded "
          "installer runs nothing and names why (an entry "
          "WITH route data runs it — the block below)",
          app.runner.calls == before
          and "package-route" in app.status
          and "no installer to run" in app.status,
          app.status)
    app.selected = 1  # forma: already installed
    app.handle_key("i")
    check("i on an installed row states it, never re-adds",
          app.runner.calls == before
          and "already installed" in app.status, app.status)
    app.handle_key("I")
    check("I runs the command's install-all sweep",
          ["install", "all"] in app.runner.calls,
          str(app.runner.calls))

    # -- detail: the selected plugin's own keymap --
    app.selected = 1  # forma
    app.view = "detail"
    text = frame_text(app, height=40)
    forma_map = tui.load_keybindings()["somacomarchy.forma"]
    first_gloss = forma_map["keys"][0]["gloss"]
    check("detail shows the plugin + its 11058 keymap",
          "somacomarchy.forma" in text
          and first_gloss in text
          and "KEYS — somacomarchy.forma" in text, text[:600])
    app.selected = 2  # cli, the self row
    text = frame_text(app, height=40)
    check("detail gives the self row its self-update line",
          "update --self" in text
          and "the command's own plugin" in text, text[:600])

    # -- keys view renders both scopes --
    app = make_app()
    app.refresh()
    app.view = "keys"
    text = frame_text(app, height=120)
    check("keys view renders the global map + panel maps",
          "Ctrl+/" in text and "GLOBAL" in text
          and "SOMACOMARCHY.FORMA" in text
          and "SOMACOMARCHY.PREFLIGHT" in text
          and "THIS TUI" in text, text[:300])

    # -- log view + filter --
    app.view = "log"
    text = frame_text(app)
    check("log view renders the invocation records",
          "3 of 3 records" in text and "check" in text
          and "refused" in text, text[:400])
    app.log_filter = "forma"
    text = frame_text(app)
    check("the log filter narrows the records",
          "2 of 3 records" in text, text[:300])

    # -- keyboard grammar --
    app = make_app()
    app.refresh()
    app.handle_key("alt+4")
    check("Alt+4 switches to the keys view",
          app.view == "keys")
    app.handle_key("esc")
    check("Esc backs out to the fleet view",
          app.view == "fleet")
    app.handle_key("ctrl+/")
    check("Ctrl+/ jumps to the keys view", app.view == "keys")
    app.handle_key("alt+1")
    app.handle_key("down")
    app.handle_key("enter")
    check("Enter opens the detail view", app.view == "detail"
          and app.selected == 1)
    app.handle_key("ctrl+u")
    check("Ctrl+U in detail checks the shown panel",
          ["check", "forma"] in app.runner.calls
          and app.grade_of(app.selected_row())["state"]
          == "available")
    app.handle_key("q")
    check("q backs out of detail", app.view == "fleet")
    app.handle_key("q")
    check("q on the fleet view quits", app.quit)

    # -- the update action (v0.2.2: the TUI had none) --
    LIST2 = {"panels": [
        {"name": "container", "id": "somacomarchy.container",
         "fleetVersion": "0.2.0", "installedVersion": "0.1.0",
         "panel": True, "self": False, "route": "plugin"},
        {"name": "cli", "id": "somacomarchy.cli",
         "fleetVersion": tui.TUI_VERSION,
         "installedVersion": tui.TUI_VERSION,
         "panel": True, "self": True, "route": "plugin"},
        {"name": "preflight", "id": "somacomarchy.preflight",
         "fleetVersion": "0.3.0", "installedVersion": None,
         "panel": True, "self": False, "route": "plugin"},
        {"name": "seat", "id": "somacomarchy.imbue-seat",
         "fleetVersion": "1.0.0", "installedVersion": None,
         "panel": False, "self": False, "route": "package"},
    ]}

    class UpdateRunner:
        def __init__(self, fail=False, refuse=False):
            self.calls = []
            self.cmd = os.path.join(BIN, "somacomarchy")
            self.fail = fail
            self.refuse = refuse

        def __call__(self, argv):
            self.calls.append(list(argv))
            if argv[0] == "list":
                return LIST2, 0
            if argv[0] == "update":
                if self.refuse:
                    return {"action": "update",
                            "exit": "refused",
                            "verdict": "refused: sensitive "
                                       "action requires "
                                       "human presence"}, 3
                if self.fail:
                    return {"action": "update", "exit": 1,
                            "error": "the repo clone failed "
                                     "(offline)"}, 1
                return {"action": "update", "exit": 0,
                        "verdict": "verdict: updated plugin "
                                   "0.1.0 -> 0.2.0"}, 0
            if argv[0] == "install":
                return {"action": "install", "exit": 0}, 0
            return None, 1

    def make_app2(runner=None, mediated=False):
        return tui.App(runner=runner or UpdateRunner(),
                       fleet_entries=FLEET_ENTRIES,
                       invocations=[], mediated=mediated)

    app = make_app2()
    app.refresh()
    app.selected = 0  # container, installed-stale
    app.handle_key("u")
    check("u on an installed-stale row runs the command's "
          "update verb",
          ["update", "container"] in app.runner.calls
          and app.status.startswith("updated container")
          and "0.1.0 -> 0.2.0" in app.status,
          str(app.runner.calls) + " | " + app.status)
    app.selected = 1  # the cli row
    app.handle_key("u")
    check("u on the cli row runs the self-update",
          ["update", "--self"] in app.runner.calls,
          str(app.runner.calls))
    app.selected = 2  # preflight, not installed
    before = list(app.runner.calls)
    app.handle_key("u")
    check("u on a missing row runs nothing and points at i",
          app.runner.calls == before
          and "not installed — i installs it" in app.status,
          app.status)
    app.selected = 3  # seat, package-route, no route data
    app.handle_key("u")
    check("u on a package-route row with no recorded "
          "installer runs nothing and names why",
          app.runner.calls == before
          and "package-route" in app.status
          and "no installer to run" in app.status,
          app.status)
    app.selected = 0  # container, installed
    app.handle_key("i")
    check("i on an installed row now points at u",
          "(u updates it)" in app.status, app.status)

    # -- package rows WITH route data run their route
    #    (v0.2.4: first-class — the founder's "need to hit
    #    the not plugin install things too") --
    LIST_PKG = {"panels": [
        {"name": "seat", "id": "somacomarchy.imbue-seat",
         "fleetVersion": "1.0.0", "installedVersion": None,
         "panel": False, "self": False, "route": "package",
         "package": {"script": "install-seat.sh"}},
        {"name": "seat-installed",
         "id": "somacomarchy.imbue-seat",
         "fleetVersion": "1.0.0",
         "installedVersion": "0.34.48",
         "panel": False, "self": False, "route": "package",
         "package": {"script": "install-seat.sh"},
         "routeRecord": {"version": "0.34.48",
                         "receipt": "/state/installed.json",
                         "installedAt": "2026-12-03"}},
        {"name": "theme", "id": "somacomarchy.imbue-theme",
         "fleetVersion": None, "installedVersion": None,
         "panel": False, "self": False, "route": "package",
         "package": {"script": None,
                     "why": "design-only fixture"}},
    ]}
    PKG_ENTRIES = [
        {"id": "somacomarchy.imbue-seat", "repo": None,
         "status": "built", "note": "the seat package",
         "package": {"script": "install-seat.sh"}},
        {"id": "somacomarchy.imbue-theme", "repo": None,
         "status": "design", "note": "the theme record",
         "package": {"script": None,
                     "why": "design-only fixture"}},
    ]

    class PkgRunner:
        def __init__(self):
            self.calls = []
            self.cmd = os.path.join(BIN, "somacomarchy")

        def __call__(self, argv):
            self.calls.append(list(argv))
            if argv[0] == "list":
                return LIST_PKG, 0
            if argv[0] in ("install", "update"):
                return {"action": argv[0], "exit": 0,
                        "verdict": None}, 0
            return None, 1

    app = tui.App(runner=PkgRunner(),
                  fleet_entries=PKG_ENTRIES, invocations=[])
    app.refresh()
    # rows are keyed by name here; the two seat rows share
    # an id, so select by index (0 missing, 1 installed,
    # 2 theme)
    app.selected = 0
    app.handle_key("i")
    check("i on a package row with route data runs the "
          "command's install verb (which runs the route)",
          ["install", "seat"] in app.runner.calls
          and app.status.startswith("installed seat"),
          str(app.runner.calls) + " | " + app.status)
    app.selected = 0
    app.handle_key("u")
    check("u on a package row with route data runs the "
          "command's update verb (the route re-runs)",
          ["update", "seat"] in app.runner.calls,
          str(app.runner.calls))
    app.selected = 1
    before = list(app.runner.calls)
    app.handle_key("i")
    check("i on an installed package row states it, "
          "never re-runs (u refreshes it)",
          app.runner.calls == before
          and "already installed by its package route"
          in app.status, app.status)
    app.selected = 2
    app.handle_key("i")
    app.handle_key("u")
    check("i/u on a design-only package row run nothing "
          "and name why",
          app.runner.calls == before
          and "no installer to run" in app.status
          and "design-only fixture" in app.status,
          app.status)
    app.selected = 1
    app.view = "detail"
    text = frame_text(app, height=40)
    check("detail states the package record from the "
          "route's receipt",
          "package route — installed" in text
          and "0.34.48" in text
          and "the route's receipt" in text, text[:600])

    app = make_app2(runner=UpdateRunner(fail=True))
    app.refresh()
    app.selected = 0
    app.handle_key("u")
    check("a failed update states the command's reason, "
          "never a bare exit code",
          "update container failed (exit 1)" in app.status
          and "the repo clone failed (offline)"
          in app.status, app.status)
    app = make_app2(runner=UpdateRunner(refuse=True))
    app.refresh()
    app.selected = 0
    app.handle_key("u")
    check("a refused update states the gate's reason",
          app.status.startswith("update container refused:")
          and "human presence" in app.status, app.status)

    # -- mediated actions: detached terminal, stated spawn --
    import stat as _stat
    med_root = tempfile.mkdtemp(prefix="somacomarchy-tui-med-")
    try:
        spawn_log = os.path.join(med_root, "spawn.log")
        stub = os.path.join(med_root, "runner-stub")
        with open(stub, "w") as f:
            f.write('#!/bin/sh\necho "$@" >> %s\n' % spawn_log)
        os.chmod(stub, 0o755)
        os.environ["SOMACOMARCHY_TUI_RUNNER"] = stub

        def spawned_text(needle=""):
            # the detached child writes on its own schedule;
            # wait briefly for the spawn to land
            import time as _time
            for _ in range(50):
                if os.path.exists(spawn_log):
                    with open(spawn_log) as f:
                        text = f.read()
                    if needle in text:
                        return text
                _time.sleep(0.1)
            return text if os.path.exists(spawn_log) else ""

        app = make_app2(mediated=True)
        app.refresh()
        app.selected = 0
        app.handle_key("u")
        spawned = spawned_text("update container")
        check("mediated u spawns the typed command in a "
              "detached terminal and runs nothing in-process",
              "update container" in spawned
              and not any(c[0] == "update"
                          for c in app.runner.calls)
              and "launched in a terminal" in app.status
              and "press r to refresh" in app.status,
              spawned + " | " + app.status)
        app.selected = 2  # preflight, missing
        app.handle_key("i")
        spawned = spawned_text("install preflight")
        check("mediated i spawns the install the same way",
              "install preflight" in spawned
              and "launched in a terminal" in app.status,
              spawned + " | " + app.status)
        os.environ["SOMACOMARCHY_TUI_RUNNER"] = os.path.join(
            med_root, "no-such-runner")
        app.selected = 0  # container, installed
        app.handle_key("u")
        check("a failed spawn states itself and names the "
              "typed command — no silent fallback",
              "could not launch a terminal" in app.status
              and "run it by hand: somacomarchy update "
                  "container" in app.status, app.status)
    finally:
        os.environ.pop("SOMACOMARCHY_TUI_RUNNER", None)
        shutil.rmtree(med_root, ignore_errors=True)

    # -- self-staleness on the face --
    app = make_app2()
    app.refresh()
    check("a current TUI states no staleness",
          app.self_stale_line() is None,
          str(app.self_stale_line()))
    LIST3 = {"panels": [
        {"name": "cli", "id": "somacomarchy.cli",
         "fleetVersion": "0.3.0",
         "installedVersion": tui.TUI_VERSION,
         "panel": True, "self": True, "route": "plugin"}]}

    class StaleRunner(UpdateRunner):
        def __call__(self, argv):
            if argv[0] == "list":
                return LIST3, 0
            return UpdateRunner.__call__(self, argv)

    app = make_app2(runner=StaleRunner())
    app.refresh()
    line = app.self_stale_line()
    check("behind the index, the header states it with the "
          "act that closes it",
          line is not None and "this CLI is %s"
          % tui.TUI_VERSION in line
          and "fleet index serves 0.3.0" in line
          and "update --self" in line, str(line))
    text = frame_text(app)
    check("the stale line renders in the header",
          "fleet index serves 0.3.0" in text, text[:300])
    LIST4 = {"panels": [
        {"name": "cli", "id": "somacomarchy.cli",
         "fleetVersion": tui.TUI_VERSION,
         "installedVersion": "0.3.0",
         "panel": True, "self": True, "route": "plugin"}]}

    class TreeStaleRunner(UpdateRunner):
        def __call__(self, argv):
            if argv[0] == "list":
                return LIST4, 0
            return UpdateRunner.__call__(self, argv)

    app = make_app2(runner=TreeStaleRunner())
    app.refresh()
    line = app.self_stale_line()
    check("behind the installed tree (the box trap), the "
          "header states that gap instead",
          line is not None
          and "plugin tree carries 0.3.0" in line
          and "update --self refreshes" in line, str(line))

    # -- end-to-end frames against the carried stub HOME --
    root = tempfile.mkdtemp(prefix="somacomarchy-tui-test-")
    try:
        env = rt.Env(root)
        denv = dict(env.env)
        denv.pop("SOMACOMARCHY_CMD", None)

        def dump(*args):
            return subprocess.run(
                [sys.executable, LAUNCHER, "--dump"] + list(args),
                capture_output=True, text=True, env=denv)

        p = dump("fleet")
        check("dump fleet renders the stub fleet whole",
              p.returncode == 0 and all(
                  s in p.stdout for s in
                  ("conversation", "tessera", "ryd", "forma",
                   "mem", "manager", "preflight", "cli",
                   "somacomarchy.imbue-seat",
                   "somacomarchy.imbue-theme", "[self]")),
              p.stdout[:300] + p.stderr[:200])
        p = dump("fleet", "--check")
        check("dump --check invokes the stubbed check verbs",
              any(l.startswith("forma-update-check")
                  for l in env.stub_lines()),
              str(env.stub_lines()))
        forma_line = [l for l in p.stdout.split("\n")
                      if "somacomarchy.forma" in l]
        check("dump --check: the grade lands in the row",
              forma_line and "available" in forma_line[0],
              p.stdout[:400])
        p = dump("keys", "--height", "120")
        check("dump keys renders both scopes end to end",
              "Ctrl+/" in p.stdout and "GLOBAL" in p.stdout
              and "SOMACOMARCHY.FORMA" in p.stdout,
              p.stdout[:200])
        p = dump("detail", "--panel", "forma")
        check("dump detail shows forma's own map",
              "KEYS — somacomarchy.forma" in p.stdout,
              p.stdout[:200])
        p = dump("log")
        check("dump log tails the command's invocation log",
              "records" in p.stdout and "list" in p.stdout,
              p.stdout[:300])
        p = dump("fleet", "--update", "forma")
        check("dump --update runs the shown panel's update "
              "verb end to end",
              any(l.startswith("forma-update")
                  for l in env.stub_lines())
              and "updated forma" in p.stdout,
              p.stdout[:300] + str(env.stub_lines()))
        p = dump("fleet", "--install-all")
        adds = [l for l in env.stub_lines()
                if l.startswith("omarchy plugin add")]
        check("dump --install-all adds only the missing "
              "plugin-route entries — the CLI itself and the "
              "container (in the index since v0.2.1's data "
              "refresh) and the widgets board (since "
              "v0.2.9's) — and no package-route row",
              adds == ["omarchy plugin add "
                       "https://github.com/SoMaCoSF/omarchy-cli "
                       "--enable",
                       "omarchy plugin add "
                       "https://github.com/SoMaCoSF/"
                       "omarchy-container --enable",
                       "omarchy plugin add "
                       "https://github.com/SoMaCoSF/"
                       "omarchy-widget-board --enable"],
              str(adds))
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
