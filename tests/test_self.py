#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Self-update tests (v0.2.0, the founder's catch): the CLI
is a fleet row like any other — `list` renders the shipped
fleet data with the CLI's own row marked self, and
`update cli` / `update --self` runs the full sequence
against stub verbs in a fake HOME: the 11016 check grades,
the apply runs, cli-install refreshes — in that order, with
one receipt, and the old-copy truth stated in the output.

Run: python3 tests/test_self.py   (exit 0 = all green)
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


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


def stub_check(state, cur="0.2.0", lat="0.3.0"):
    # cli-update-check's real shape (updatelib): state at top
    # level, versions nested under "plugin"
    return STUB + 'echo \'{"state": "%s", "plugin": ' \
                  '{"current": "%s", "latest": "%s"}}\'\n' \
        % (state, cur, lat)


class Env:
    def __init__(self, root, state="available"):
        self.home = os.path.join(root, "home")
        pdir = os.path.join(self.home, ".config", "omarchy",
                            "plugins", "somacomarchy.cli")
        write(os.path.join(pdir, "manifest.json"),
              json.dumps({"id": "somacomarchy.cli",
                          "version": "0.2.0"}), 0o644)
        write(os.path.join(pdir, "bin", "cli-update-check"),
              stub_check(state))
        write(os.path.join(pdir, "bin", "cli-update"), STUB)
        write(os.path.join(pdir, "bin", "cli-install"), STUB)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = dict(os.environ)
        self.env["HOME"] = self.home
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        self.env.pop("SOMACOMARCHY_FLEET_JSON", None)
        # Hermetic grading acts (v0.2.3): list / check /
        # update refresh the fleet index first; a nonexistent
        # local target fails fast and grading proceeds on the
        # shipped snapshot, as specified.
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = os.path.join(
            root, "no-such-index-repo")
        self.inv_log = os.path.join(
            self.home, ".local", "state", "omarchy",
            "somacomarchy-cli", "invocations.jsonl")

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def stub_lines(self):
        with open(self.log) as f:
            return [l.split()[0] for l in f if l.strip()]

    def invocations(self):
        if not os.path.exists(self.inv_log):
            return []
        with open(self.inv_log) as f:
            return [json.loads(l) for l in f if l.strip()]


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-self-test-")
    try:
        env = Env(root)

        # -- list: the self row, from the shipped fleet data --
        p = env.run(["list"])
        check("list marks the CLI's own row [self]",
              "[self]" in p.stdout
              and "somacomarchy.cli" in p.stdout, p.stdout)
        check("list still shows the doorless rows",
              "somacomarchy.imbue-seat" in p.stdout
              and "somacomarchy.imbue-theme" in p.stdout)
        p = env.run(["--json", "list"])
        obj = json.loads(p.stdout)
        by_id = {r["id"]: r for r in obj["panels"]}
        check("--json list: cli row self + panel, seat row "
              "not a panel",
              by_id["somacomarchy.cli"]["self"] is True
              and by_id["somacomarchy.cli"]["panel"] is True
              and by_id["somacomarchy.imbue-seat"]["panel"]
              is False
              and len(obj["panels"]) == 11, p.stdout[:300])

        # -- check cli: the generic path grades it too --
        p = env.run(["check", "cli"])
        check("check cli parses the nested plugin versions",
              "cli: available (0.2.0 -> 0.3.0)" in p.stdout,
              p.stdout)

        # -- update cli: check -> apply -> install, in order --
        open(env.log, "w").close()
        p = env.run(["update", "cli"])
        check("update cli exits 0", p.returncode == 0,
              p.stdout + p.stderr)
        check("self-update runs check, apply, install in "
              "order",
              env.stub_lines() == ["cli-update-check",
                                   "cli-update", "cli-install"],
              str(env.stub_lines()))
        check("the old-copy truth is stated in the output",
              "note: this process is the pre-update copy"
              in p.stdout
              and "the next invocation runs" in p.stdout,
              p.stdout)
        inv = env.invocations()
        last = [r for r in inv if r["action"] == "update"
                and r["target"] == "cli"]
        check("the self-update is receipted in the invocation "
              "log",
              last and last[-1]["exit"] == 0
              and "pre-update copy" in (last[-1]["verdict"]
                                        or ""),
              str(inv[-2:]))

        # -- update --self: the explicit spelling, same path --
        open(env.log, "w").close()
        p = env.run(["update", "--self"])
        check("update --self runs the same sequence",
              p.returncode == 0
              and env.stub_lines() == ["cli-update-check",
                                       "cli-update",
                                       "cli-install"],
              str(env.stub_lines()))

        # -- --json: one object, steps + note ride inside --
        open(env.log, "w").close()
        p = env.run(["--json", "update", "cli"])
        obj = json.loads(p.stdout)
        check("--json self-update: steps in order + note",
              [s["step"] for s in obj["steps"]]
              == ["check", "apply", "install"]
              and "pre-update copy" in obj["note"]
              and obj["exit"] == 0, p.stdout[:400])

        # -- agent refusal: gated once, nothing runs --
        open(env.log, "w").close()
        p = env.run(["--actor", "agent:conversation",
                     "update", "cli"])
        check("agent self-update refuses without "
              "--human-present",
              p.returncode == 3 and env.stub_lines() == [],
              "rc=%s lines=%s" % (p.returncode,
                                  env.stub_lines()))
        inv = env.invocations()
        check("the refusal is receipted",
              inv and inv[-1]["exit"] == "refused")

        # -- dry-run runs nothing --
        open(env.log, "w").close()
        p = env.run(["--dry-run", "update", "cli"])
        check("--dry-run self-update executes nothing",
              p.returncode == 0 and env.stub_lines() == [])

        # -- check says current: nothing to apply --
        root2 = os.path.join(root, "current")
        os.makedirs(root2)
        env2 = Env(root2, state="current")
        p = env2.run(["update", "cli"])
        check("current check applies nothing and exits 0",
              p.returncode == 0
              and env2.stub_lines() == ["cli-update-check"]
              and "nothing to apply" in p.stdout,
              p.stdout + str(env2.stub_lines()))

        # -- the v0.2.2 trap: current tree, stale binary --
        # The founder's box, 2026-12-03: the tree graded
        # current while ~/.local/bin still ran the previous
        # file, and "nothing to apply" left the stale binary
        # answering verbs it never learned. Fixture: the
        # installed tree carries a bin/somacomarchy whose
        # bytes DIFFER from the running command's, with the
        # check grading current -> the self-update must run
        # cli-install (and only it) and say why.
        root3 = os.path.join(root, "trap")
        os.makedirs(root3)
        env3 = Env(root3, state="current")
        pdir3 = os.path.join(env3.home, ".config", "omarchy",
                             "plugins", "somacomarchy.cli")
        with open(CLI, "rb") as f:
            running_bytes = f.read()
        write(os.path.join(pdir3, "bin", "somacomarchy"),
              running_bytes.decode("utf-8", "replace")
              + "\n# the previous release's file\n")
        open(env3.log, "w").close()
        p = env3.run(["update", "cli"])
        check("current tree + differing installed copy: "
              "cli-install runs, apply does not",
              p.returncode == 0
              and env3.stub_lines() == ["cli-update-check",
                                        "cli-install"]
              and "installed copy differed from the tree"
              in p.stdout,
              "rc=%s out=%s lines=%s" % (
                  p.returncode, p.stdout[-400:],
                  env3.stub_lines()))

        # -- current tree, matching copy: the plain verdict,
        #    with the match stated --
        root4 = os.path.join(root, "matched")
        os.makedirs(root4)
        env4 = Env(root4, state="current")
        pdir4 = os.path.join(env4.home, ".config", "omarchy",
                             "plugins", "somacomarchy.cli")
        write(os.path.join(pdir4, "bin", "somacomarchy"),
              running_bytes.decode("utf-8"))
        open(env4.log, "w").close()
        p = env4.run(["update", "cli"])
        check("current tree + matching copy: nothing runs, "
              "the match is stated",
              p.returncode == 0
              and env4.stub_lines() == ["cli-update-check"]
              and "nothing to apply" in p.stdout
              and "installed copy matches the tree"
              in p.stdout,
              p.stdout + str(env4.stub_lines()))

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
