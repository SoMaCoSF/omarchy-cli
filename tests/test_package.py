#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Package-route tests (v0.2.4 — the founder's third catch,
2026-12-03: "need to hit the not plugin install things
too"): package-route fleet entries are first-class
installs. Before v0.2.4 the verbs refused them with their
route named, check/update answered the doorless note, the
TUI's i/u executed nothing, and install-all counted them
as scenery.

The fixture is a STUB package route — a directory whose
install script writes a marker and the route's receipt
from its own artifact record — located through the fleet
entry's own route data (a locate env var, then the
staging dir). The real seat package is NEVER executed
here (it drops a ~480 MB debug binary; its box run is the
operator's press): the shipped-data cases at the end are
read-only grades and a not-located refusal in an empty
HOME, which is all they can be.

Cases:
  * install with no package located: stated failure naming
    every place looked, nothing runs;
  * install located: the route runs, the receipt lands;
    a second install states already-installed, never
    re-runs;
  * check grades from the route's record (current), and
    grades available when the package's record moves;
  * install-all counts the stale package row as stale and
    the design-only row in its addendum — unified counts;
  * update re-runs the route and the grade follows;
  * check with the package gone: unknown with the reason,
    never current;
  * the staging dir locates the package with no env var;
  * a design-only entry (script: null) states its truth
    on install / update / check and runs nothing;
  * the agent gate and the dry-run hold on the route;
  * the shipped seat/theme entries: check grades
    not-installed in an empty HOME, install refuses as
    package-not-located, and no imbue binary appears.

Run: python3 tests/test_package.py   (exit 0 = all green)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
CLI = os.path.join(TREE, "bin", "somacomarchy")

PASS = []
FAIL = []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("ok   %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s  %s" % (name, detail))


def write(path, content, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, mode)


PKG_SCRIPT = """#!/usr/bin/env python3
import json, os, sys
pkg = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(pkg, "artifact", "RECORD.json")) as fh:
    rec = json.load(fh)
state = os.environ["XDG_STATE_HOME"]
out = os.path.join(state, "omarchy", "pkgseat")
os.makedirs(out, exist_ok=True)
with open(os.path.join(out, "installed.json"), "w") as fh:
    json.dump({"tool_version": rec["tool_version"],
               "installed_at": "2026-12-03T00:00:00Z",
               "args": sys.argv[1:]}, fh)
with open(os.path.join(os.path.expanduser("~"),
                       ".pkgseat-marker"), "w") as fh:
    fh.write("installed %s\\n" % rec["tool_version"])
with open(os.environ["STUB_LOG"], "a") as fh:
    fh.write("install-pkg%s\\n" % (
        " " + " ".join(sys.argv[1:]) if sys.argv[1:]
        else ""))
"""


def pkg_entry(pid, package):
    return {"id": pid, "name": pid.split(".")[-1],
            "version": "1.0.0", "status": "built",
            "repo": None, "install": None, "note": "",
            "package": package}


FLEET = [
    {"id": "test.alpha", "name": "alpha", "version": "1.0.0",
     "status": "built", "repo": "https://example.invalid/alpha",
     "install": "omarchy plugin add "
                "https://example.invalid/alpha --enable",
     "note": ""},
    pkg_entry("test.pkgseat", {
        "script": "install-pkg.sh",
        "args": [],
        "sweep_args": ["--sweep"],
        "locate_env": "TEST_PKGSEAT_DIR",
        "receipt": "${XDG_STATE_HOME}/omarchy/pkgseat/"
                   "installed.json",
        "receipt_field": "tool_version",
        "record_file": "artifact/RECORD.json",
        "record_field": "tool_version"}),
    pkg_entry("test.pkgdesign", {
        "script": None,
        "why": "design-only fixture: nothing to install "
               "yet"}),
]


class Env:
    def __init__(self, root, shipped=False):
        self.root = root
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        self.state = os.path.join(self.home, ".local",
                                  "state")
        self.receipt = os.path.join(
            self.state, "omarchy", "pkgseat",
            "installed.json")
        self.marker = os.path.join(self.home,
                                   ".pkgseat-marker")
        # the fixture package: script + artifact record
        self.pkgdir = os.path.join(root, "pkgdir")
        write(os.path.join(self.pkgdir, "install-pkg.sh"),
              PKG_SCRIPT)
        self.record = os.path.join(self.pkgdir, "artifact",
                                   "RECORD.json")
        write(self.record,
              json.dumps({"tool_version": "2.0.0"}), 0o644)
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"),
              '#!/bin/sh\necho "omarchy $@" >> "$STUB_LOG"\n')
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = self.state
        # hermetic index refresh: a nonexistent local path
        # fails fast and the snapshot/fixture governs
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = os.path.join(
            root, "no-such-index-repo")
        self.env.pop("TEST_PKGSEAT_DIR", None)
        if shipped:
            self.env.pop("SOMACOMARCHY_FLEET_JSON", None)
        else:
            fleet_path = os.path.join(root, "fleet.json")
            with open(fleet_path, "w") as f:
                json.dump(FLEET, f)
            self.env["SOMACOMARCHY_FLEET_JSON"] = fleet_path
        self.inv_log = os.path.join(
            self.state, "omarchy", "somacomarchy-cli",
            "invocations.jsonl")

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def run_json(self, args):
        p = self.run(["--json"] + args)
        try:
            return p, json.loads(p.stdout)
        except ValueError:
            return p, None

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]

    def pkg_runs(self):
        """The fixture route's own runs, out of the shared
        stub log (the omarchy stub writes there too)."""
        return [l for l in self.stub_lines()
                if l.startswith("install-pkg")]

    def receipt_data(self):
        if not os.path.exists(self.receipt):
            return None
        with open(self.receipt) as f:
            return json.load(f)


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-pkg-")
    try:
        env = Env(root)

        # -- not located: stated, nothing runs --
        p, obj = env.run_json(["install", "pkgseat"])
        check("install with no package located fails "
              "stated (exit package-not-located), naming "
              "the places looked",
              p.returncode == 1
              and obj and obj.get("exit")
              == "package-not-located"
              and "TEST_PKGSEAT_DIR" in (obj.get("error")
                                         or "")
              and env.stub_lines() == []
              and env.receipt_data() is None,
              p.stdout[:300] + p.stderr[:200])

        # -- the agent gate and the dry-run hold (located,
        #    not yet installed) --
        env.env["TEST_PKGSEAT_DIR"] = env.pkgdir
        p = env.run(["--actor", "agent:conversation",
                     "install", "pkgseat"])
        check("agent install of a package route refuses "
              "without --human-present; nothing runs",
              p.returncode == 3 and env.stub_lines() == []
              and env.receipt_data() is None,
              "rc=%s" % p.returncode)
        p = env.run(["--dry-run", "install", "pkgseat"])
        check("--dry-run install states the route and "
              "runs nothing",
              p.returncode == 0 and "[dry-run]" in p.stdout
              and env.stub_lines() == []
              and env.receipt_data() is None, p.stdout[:200])

        # -- install runs the route end to end --
        p = env.run(["install", "pkgseat"])
        rec = env.receipt_data()
        check("install runs the located package route: "
              "script ran, marker + receipt landed",
              p.returncode == 0
              and env.pkg_runs() == ["install-pkg"]
              and rec and rec["tool_version"] == "2.0.0"
              and os.path.exists(env.marker),
              "rc=%s out=%s" % (p.returncode, p.stdout[:300]))
        check("the install states the route's receipt",
              "the route's receipt" in p.stdout
              and "record 2.0.0" in p.stdout, p.stdout)

        # -- second install: stated, never re-run --
        p = env.run(["install", "pkgseat"])
        check("an installed package entry is stated, "
              "never re-run (update is the refresh act)",
              p.returncode == 0
              and "already installed by its package route"
              in p.stdout
              and env.pkg_runs() == ["install-pkg"],
              p.stdout[:300])

        # -- check grades from the route's record --
        p, obj = env.run_json(["check", "pkgseat"])
        check("check grades current from the route's "
              "record (receipt vs the package's record)",
              p.returncode == 0 and obj
              and obj.get("state") == "current"
              and obj.get("check", {}).get("source")
              == "package-record"
              and obj.get("check", {}).get("current")
              == "2.0.0", p.stdout[:300])

        # -- the package's record moves: available --
        write(env.record,
              json.dumps({"tool_version": "2.1.0"}), 0o644)
        p = env.run(["check", "pkgseat"])
        check("check grades available when the package's "
              "record is newer (2.0.0 -> 2.1.0)",
              p.returncode == 0
              and "pkgseat: available (2.0.0 -> 2.1.0)"
              in p.stdout, p.stdout[:300])

        # -- install-all: unified counts, stale named,
        #    design-only in the addendum --
        p = env.run(["install", "all"])
        check("install-all counts the package row as "
              "present but stale and names its update",
              "pkgseat: present but stale (record 2.0.0, "
              "package record 2.1.0) — update it with: "
              "somacomarchy update pkgseat" in p.stdout,
              p.stdout)
        check("install-all's counts are unified (the "
              "plugin add + the stale package row) and "
              "the addendum names the design-only row",
              "install all: 1 added, 0 already current, "
              "1 present but stale, 0 failed" in p.stdout
              and "package-route rows: 0 installed by "
              "their route, 0 grade-unknown, 0 package "
              "not located, 1 nothing to install by "
              "design" in p.stdout, p.stdout)
        check("the design-only row is processed and "
              "named in the sweep, never offered a route",
              "pkgdesign: package route — nothing to "
              "install by design (design-only fixture: "
              "nothing to install yet)" in p.stdout,
              p.stdout)
        check("the sweep did not re-run the stale "
              "package route (stated, like a plugin row)",
              env.pkg_runs() == ["install-pkg"],
              str(env.pkg_runs()))

        # -- update re-runs the route; the grade follows --
        p = env.run(["update", "pkgseat"])
        rec = env.receipt_data()
        check("update re-runs the package route and the "
              "receipt moves to the package's record",
              p.returncode == 0
              and env.pkg_runs() == ["install-pkg",
                                       "install-pkg"]
              and rec and rec["tool_version"] == "2.1.0",
              "rc=%s out=%s" % (p.returncode, p.stdout[:300]))
        p = env.run(["check", "pkgseat"])
        check("check grades current after the update",
              "pkgseat: current (2.1.0 -> 2.1.0)"
              in p.stdout, p.stdout[:200])

        # -- check-all grades the package row too --
        p = env.run(["check", "all"])
        check("check all includes the package row's "
              "grade (and the design row's absence)",
              "pkgseat: current (2.1.0 -> 2.1.0)"
              in p.stdout
              and "pkgdesign: not installed" in p.stdout,
              p.stdout[:400])

        # -- the package vanishes: unknown, never current --
        del env.env["TEST_PKGSEAT_DIR"]
        p, obj = env.run_json(["check", "pkgseat"])
        check("check with no package located grades "
              "unknown with the reason — never current",
              p.returncode == 1 and obj
              and obj.get("state") == "unknown"
              and "no package located" in (obj.get("error")
                                           or ""),
              p.stdout[:300])
        p = env.run(["update", "pkgseat"])
        check("update with no package located fails "
              "stated, nothing runs",
              p.returncode == 1
              and "was not located" in p.stdout
              and len(env.pkg_runs()) == 2, p.stdout[:300])

        # -- the staging dir locates it, no env var --
        write(env.record,
              json.dumps({"tool_version": "2.2.0"}), 0o644)
        stage = os.path.join(env.state, "omarchy",
                             "somacomarchy-cli", "packages",
                             "pkgseat")
        shutil.copytree(env.pkgdir, stage)
        p = env.run(["update", "pkgseat"])
        rec = env.receipt_data()
        check("the staged package is located and its "
              "route runs (receipt 2.2.0)",
              p.returncode == 0 and rec
              and rec["tool_version"] == "2.2.0",
              "rc=%s out=%s" % (p.returncode,
                                p.stdout[:300]))

        # -- design-only: stated on every verb --
        for verb in ("install", "update"):
            p = env.run([verb, "pkgdesign"])
            check("%s on a design-only entry states the "
                  "truth and runs nothing" % verb,
                  p.returncode == 1
                  and "no installer to run" in p.stdout
                  and "design-only fixture" in p.stdout,
                  p.stdout[:200])
        p = env.run(["check", "pkgdesign"])
        check("check on a design-only entry answers not "
              "installed, with the design reason",
              p.returncode == 1
              and "pkgdesign: not installed" in p.stdout
              and "design-only fixture" in p.stdout,
              p.stdout[:200])

        # -- the shipped entries: graded, never executed --
        env2 = Env(os.path.join(root, "shipped"),
                   shipped=True)
        p = env2.run(["check", "seat"])
        check("shipped seat: check grades not installed "
              "in an empty HOME (the route's receipt is "
              "absent)",
              p.returncode == 1
              and "seat: not installed" in p.stdout
              and "package route" in p.stdout,
              p.stdout[:300])
        p, obj = env2.run_json(["install", "seat"])
        check("shipped seat: install refuses as "
              "package-not-located — the real package is "
              "never conjured or executed",
              p.returncode == 1 and obj
              and obj.get("exit") == "package-not-located"
              and not os.path.exists(os.path.join(
                  env2.home, ".local", "bin", "imbue")),
              p.stdout[:300])
        p = env2.run(["check", "theme"])
        check("shipped theme: check answers not "
              "installed with the design-only reason",
              p.returncode == 1
              and "theme: not installed" in p.stdout
              and "design-only" in p.stdout, p.stdout[:300])

        print("\n%d passed, %d failed" % (len(PASS),
                                         len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
