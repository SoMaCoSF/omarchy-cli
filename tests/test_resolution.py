#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Resolution regression (v0.2.2): name resolution is
single-sourced from the fleet data.

The defect, twice over: 0.2.0's hand-kept panel table had
never learned the container, so `somacomarchy update
container` answered "unknown panel: container" + a usage
dump on the founder's box while `list` already showed the
row; 0.2.1 hand-added the container to the table, and any
index entry the table had not learned was refused the same
way — list showed it, install installed it, check / update
/ open refused it under both its short name and its full
id (fixture-proven in the v0.2.2 diagnosis, BUILD.md).

The contract this suite pins: for EVERY entry in the
shipped fleet.json, `check <name>` and `update <name>`
RESOLVE — by short name and by full id. Resolution, not
execution: against a HOME where nothing is installed, a
resolved plugin name answers the typed not-installed
refusal (exit 1, the install verb named); a package-route
entry answers with its route named; only a name that is
no fleet entry at all earns "unknown panel" (exit 2).
And a fleet entry the overlay table never learned (the
fixture's newpanel) resolves with its conventional verbs,
grades in the check-all sweep, and updates under
--dry-run without executing anything.

Run: python3 tests/test_resolution.py   (exit 0 = green)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
CLI = os.path.join(BIN, "somacomarchy")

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


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


def stub_check(state, cur, lat):
    return STUB + 'echo \'{"state": "%s", "current": "%s", ' \
                  '"latest": "%s"}\'\n' % (state, cur, lat)


class Env:
    """A stub HOME; `trees` maps plugin id -> (version,
    {verb: body}) for the plugins installed in it."""

    def __init__(self, root, trees=None, fleet_json=None):
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        for pid, (ver, bins) in (trees or {}).items():
            pdir = os.path.join(self.home, ".config", "omarchy",
                                "plugins", pid)
            write(os.path.join(pdir, "manifest.json"),
                  json.dumps({"id": pid, "version": ver}),
                  0o644)
            for verb, body in bins.items():
                write(os.path.join(pdir, "bin", verb), body)
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"), STUB)
        write(os.path.join(stubbin, "omarchy-shell"), STUB)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        # hermetic sweeps: the refresh fails fast and the
        # shipped snapshot governs, as specified
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = os.path.join(
            root, "no-such-index-repo")
        if fleet_json:
            self.env["SOMACOMARCHY_FLEET_JSON"] = fleet_json
        else:
            self.env.pop("SOMACOMARCHY_FLEET_JSON", None)

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]


def resolved(p):
    """A name resolved when the answer is a typed refusal or
    a run — never the usage error (exit 2 / 'unknown
    panel')."""
    return p.returncode != 2 \
        and "unknown panel" not in p.stderr \
        and "unknown panel" not in p.stdout


def main():
    with open(os.path.join(BIN, "fleet.json")) as f:
        shipped = json.load(f)
    root = tempfile.mkdtemp(prefix="somacomarchy-res-test-")
    try:
        # -- every shipped entry resolves, both name forms,
        #    nothing installed (pure resolution) --
        env = Env(root)
        bad = []
        for e in shipped:
            pid = e["id"]
            short = pid.split(".")[-1]
            plugin_route = bool(e.get("install"))
            for name in (short, pid):
                for verb in ("check", "update"):
                    p = env.run([verb, name])
                    if not resolved(p):
                        bad.append("%s %s -> rc=%d err=%r"
                                   % (verb, name, p.returncode,
                                      p.stderr[:60]))
                        continue
                    if plugin_route:
                        if "not installed" not in p.stdout:
                            bad.append("%s %s resolved but "
                                       "did not answer "
                                       "not-installed: %r"
                                       % (verb, name,
                                          p.stdout[:60]))
                    else:
                        if p.returncode != 1 or not (
                                "package" in p.stdout
                                or "design-only" in p.stdout
                                or "no panel door"
                                in p.stdout
                                or "route" in p.stdout):
                            bad.append("%s %s (package) -> "
                                       "rc=%d out=%r"
                                       % (verb, name,
                                          p.returncode,
                                          p.stdout[:60]))
        check("every shipped fleet entry resolves for check "
              "and update, by short name and full id "
              "(%d entries)" % len(shipped),
              not bad, "; ".join(bad[:4]))

        # open resolves the same way for plugin entries
        bad = []
        for e in shipped:
            if not e.get("install"):
                continue
            pid = e["id"]
            for name in (pid.split(".")[-1], pid):
                p = env.run(["open", name])
                if not resolved(p):
                    bad.append("open %s -> rc=%d"
                               % (name, p.returncode))
        check("every plugin-route entry resolves for open, "
              "both name forms", not bad, "; ".join(bad[:4]))

        # the overlay nicknames and the doorless short
        # names resolve too — every name a surface prints
        # for an entry is a name the verbs accept
        bad = []
        for name in ("ryd", "mem", "seat", "theme",
                     "removeyourdata", "imbuuid-mem",
                     "imbue-seat", "imbue-theme"):
            for verb in ("check", "update", "open"):
                p = env.run([verb, name])
                if not resolved(p):
                    bad.append("%s %s -> rc=%d"
                               % (verb, name, p.returncode))
        check("nicknames, id tails, and doorless short "
              "names all resolve (ryd/mem/seat/theme + "
              "tails)", not bad, "; ".join(bad[:4]))

        # a name that is no fleet entry still refuses as
        # unknown — resolution did not become permissive
        for verb in ("check", "update", "open"):
            p = env.run([verb, "frobnicate"])
            check("%s frobnicate is still unknown panel "
                  "(exit 2)" % verb,
                  p.returncode == 2
                  and "unknown panel" in p.stderr,
                  "rc=%d err=%r" % (p.returncode,
                                     p.stderr[:60]))

        # -- a fleet entry the overlay never learned --
        plus = list(shipped) + [{
            "id": "somacomarchy.newpanel", "name": "Newpanel",
            "install": "omarchy plugin add "
                       "https://github.com/SoMaCoSF/"
                       "omarchy-newpanel --enable",
            "repo": "https://github.com/SoMaCoSF/"
                    "omarchy-newpanel",
            "status": "built", "version": "0.2.0"}]
        fjson = os.path.join(root, "fleet-plus.json")
        with open(fjson, "w") as f:
            json.dump(plus, f)
        trees = {
            "somacomarchy.newpanel": ("0.1.0", {
                "newpanel-update-check": stub_check(
                    "available", "0.1.0", "0.2.0"),
                "newpanel-update": STUB + 'echo "verdict: '
                    'updated plugin 0.1.0 -> 0.2.0"\n'}),
            "somacomarchy.container": ("0.1.0", {
                "container-update-check": stub_check(
                    "available", "0.1.0", "0.2.0"),
                "container-update": STUB + 'echo "verdict: '
                    'updated plugin 0.1.0 -> 0.2.0"\n'}),
        }
        env2 = Env(os.path.join(root, "two"), trees=trees,
                   fleet_json=fjson)
        p = env2.run(["check", "newpanel"])
        check("fleet-only entry: check grades from its "
              "conventional verb",
              p.returncode == 0
              and "newpanel: available (0.1.0 -> 0.2.0)"
              in p.stdout, p.stdout + p.stderr)
        p = env2.run(["check", "somacomarchy.newpanel"])
        check("fleet-only entry: check by full id grades "
              "the same",
              p.returncode == 0
              and "newpanel: available" in p.stdout,
              p.stdout + p.stderr)
        before = env2.stub_lines()
        p = env2.run(["--dry-run", "update", "newpanel"])
        check("fleet-only entry: update --dry-run resolves "
              "to its conventional verb and executes "
              "nothing",
              p.returncode == 0
              and "newpanel-update" in p.stdout
              and env2.stub_lines() == before,
              p.stdout + p.stderr + str(env2.stub_lines()))
        p = env2.run(["--dry-run", "open", "newpanel"])
        check("fleet-only entry: open resolves (generic "
              "toggle door)",
              p.returncode == 0
              and "somacomarchy.newpanel" in p.stdout,
              p.stdout + p.stderr)
        p = env2.run(["check", "all"])
        check("the check-all sweep grades the fleet-only "
              "entry too",
              "newpanel: available" in p.stdout
              and "container: available" in p.stdout,
              p.stdout)
        p = env2.run(["list"])
        check("list marks the fleet-only row a panel (it "
              "resolves now)",
              "newpanel" in p.stdout, p.stdout[:200])
        p = env2.run(["--json", "list"])
        obj = json.loads(p.stdout)
        row = [r for r in obj["panels"]
               if r["id"] == "somacomarchy.newpanel"]
        check("--json list: the fleet-only row carries "
              "panel=true",
              row and row[0]["panel"] is True, p.stdout[:300])

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
