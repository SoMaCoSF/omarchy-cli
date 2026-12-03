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
    check("check action invokes the verb per panel (and "
          "never for a doorless row)",
          ["check", "forma"] in called
          and ["check", "cli"] in called
          and not any(c[1] == "seat" for c in called),
          str(called))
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
    app.selected = 3  # seat: package-route
    before = list(app.runner.calls)
    app.handle_key("i")
    check("i on a package-route row runs nothing and names "
          "the route",
          app.runner.calls == before
          and "package-route" in app.status, app.status)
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
        p = dump("fleet", "--install-all")
        adds = [l for l in env.stub_lines()
                if l.startswith("omarchy plugin add")]
        check("dump --install-all adds only the missing "
              "plugin-route entries — the CLI itself and the "
              "container (in the index since v0.2.1's data "
              "refresh) — and no package-route row",
              adds == ["omarchy plugin add "
                       "https://github.com/SoMaCoSF/omarchy-cli "
                       "--enable",
                       "omarchy plugin add "
                       "https://github.com/SoMaCoSF/"
                       "omarchy-container --enable"], str(adds))
    finally:
        shutil.rmtree(root, ignore_errors=True)

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
