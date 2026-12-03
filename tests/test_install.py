#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Install tests (v0.2.0, the founder's second catch):
installs are driven by the shipped fleet data. A fixture
fleet (via SOMACOMARCHY_FLEET_JSON) with mixed states —
missing, installed, self, package-route — against a stub
`omarchy` on PATH and a fake HOME:

  * install all issues plugin adds only for the missing
    plugin-route entries, in index order, and receipts each;
  * installed entries are stated, never re-added;
  * package-route entries are processed by the sweep, not
    skipped (v0.2.4): this fixture's package entry carries
    no route data, so it is counted in the summary's
    addendum as nothing-to-install-by-design and named —
    and a single install aimed at it states that no
    installer is recorded. Executable package routes are
    fixture-proven in tests/test_package.py;
  * the CLI's own entry installs, labeled self;
  * the agent gate and the dry-run hold.

Run: python3 tests/test_install.py   (exit 0 = all green)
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


def entry(pid, repo):
    e = {"id": pid, "name": pid.split(".")[-1],
         "version": "1.0.0", "status": "built", "repo": repo,
         "note": ""}
    if repo:
        e["install"] = "omarchy plugin add %s --enable" % repo
    else:
        e["install"] = None
    return e


FLEET = [
    entry("test.alpha", "https://example.invalid/alpha"),
    entry("test.beta", "https://example.invalid/beta"),
    entry("somacomarchy.cli",
          "https://github.com/SoMaCoSF/omarchy-cli"),
    entry("test.seat", None),
    entry("test.gamma", "https://example.invalid/gamma"),
]


class Env:
    def __init__(self, root):
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        # beta is already installed; the rest are not
        write(os.path.join(
            self.home, ".config", "omarchy", "plugins",
            "test.beta", "manifest.json"),
            json.dumps({"id": "test.beta", "version": "1.0.0"}),
            0o644)
        self.fleet_path = os.path.join(root, "fleet.json")
        with open(self.fleet_path, "w") as f:
            json.dump(FLEET, f)
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"),
              '#!/bin/sh\necho "omarchy $@" >> "$STUB_LOG"\n')
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["SOMACOMARCHY_FLEET_JSON"] = self.fleet_path
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        self.inv_log = os.path.join(
            self.home, ".local", "state", "omarchy",
            "somacomarchy-cli", "invocations.jsonl")

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def adds(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]

    def invocations(self):
        if not os.path.exists(self.inv_log):
            return []
        with open(self.inv_log) as f:
            return [json.loads(l) for l in f if l.strip()]


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-install-")
    try:
        env = Env(root)

        # -- install all: only the missing plugin-route
        # entries, in index order, each receipted --
        p = env.run(["install", "all"])
        want = ["omarchy plugin add "
                "https://example.invalid/alpha --enable",
                "omarchy plugin add "
                "https://github.com/SoMaCoSF/omarchy-cli "
                "--enable",
                "omarchy plugin add "
                "https://example.invalid/gamma --enable"]
        check("install all adds only the missing plugin-route "
              "entries, in index order",
              p.returncode == 0 and env.adds() == want,
              "rc=%s adds=%s out=%s" % (p.returncode, env.adds(),
                                        p.stdout))
        check("installed entries are stated, never re-added",
              "beta: already current" in p.stdout
              and not any("beta" in a for a in env.adds()),
              p.stdout)
        check("package-route entries are processed and "
              "named, never offered a plugin add (v0.2.4: "
              "this fixture's carries no route data, so "
              "the sweep counts it as nothing to install "
              "by design)",
              "seat: package route — nothing to install "
              "by design" in p.stdout
              and not any("seat" in a for a in env.adds()),
              p.stdout)
        check("the sweep summarizes itself — the v0.2.1 "
              "truthful counts (added / already current / "
              "present but stale), with the v0.2.4 package "
              "addendum",
              "install all: 3 added, 1 already current, "
              "0 present but stale, 0 failed" in p.stdout
              and "package-route rows: 0 installed by "
              "their route, 0 grade-unknown, 0 package "
              "not located, 1 nothing to install by "
              "design" in p.stdout,
              p.stdout)
        inv = [r for r in env.invocations()
               if r["action"] == "install"]
        check("each add is receipted in the invocation log, "
              "and the sweep's own receipt closes it",
              [r["target"] for r in inv]
              == ["alpha", "cli", "gamma", "all"]
              and all(r["exit"] == 0 for r in inv)
              and "3 added" in (inv[-1]["verdict"] or ""),
              str(inv))

        # -- single install of a package-route entry with
        # no recorded route: stated, nothing runs (v0.2.4;
        # before, this was a blanket package-route refusal
        # — an entry WITH route data now runs its route,
        # proven in tests/test_package.py) --
        before = env.adds()
        p = env.run(["install", "test.seat"])
        check("install of a package-route entry with no "
              "recorded route states it and runs nothing",
              p.returncode == 1 and env.adds() == before
              and "package-route entry with no installer "
              "to run" in p.stdout, p.stdout)
        p = env.run(["install", "seat"])
        check("the suffix resolves to the same statement",
              p.returncode == 1 and env.adds() == before)

        # -- self-install: the CLI's own entry, labeled --
        p = env.run(["install", "cli"])
        check("install cli runs its carrier's plugin add",
              p.returncode == 0 and env.adds()[-1] == want[1],
              p.stdout + str(env.adds()))
        check("the self-install is labeled self",
              "[self]" in p.stdout, p.stdout)
        p = env.run(["install", "somacomarchy.cli"])
        check("the full id resolves to the same self-install",
              p.returncode == 0 and env.adds()[-1] == want[1])

        # -- a fleet-only entry installs by suffix --
        p = env.run(["install", "gamma"])
        check("a fleet-only entry installs by short name",
              p.returncode == 0 and env.adds()[-1] == want[2],
              p.stdout)

        # -- unknown target: usage error, nothing runs --
        before = env.adds()
        p = env.run(["install", "nosuchthing"])
        check("unknown install target exits 2, nothing runs",
              p.returncode == 2 and env.adds() == before)

        # -- the agent gate: one refusal, no adds --
        before = env.adds()
        p = env.run(["--actor", "agent:conversation",
                     "install", "all"])
        check("agent install-all refuses at the door",
              p.returncode == 3 and env.adds() == before,
              "rc=%s" % p.returncode)
        inv = env.invocations()
        check("the refusal is receipted",
              inv and inv[-1]["exit"] == "refused"
              and inv[-1]["target"] == "all")

        # -- dry-run: stated, nothing runs --
        before = env.adds()
        p = env.run(["--dry-run", "install", "all"])
        check("--dry-run install-all runs nothing",
              p.returncode == 0 and env.adds() == before
              and "[dry-run]" in p.stdout, p.stdout)

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
