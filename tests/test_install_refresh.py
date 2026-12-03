#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Install refresh tests (v0.2.9): a single `install
<panel>` refreshes the fleet index before resolving its
target. Through v0.2.8 install was the one fleet-data
act that never refreshed — it resolved names from
whatever load_fleet() happened to pick, so a target the
shipped snapshot predates (the widgets board was the
fleet's witness: added to the index after the snapshot
was cut) refused as "unknown install target" on any box
whose refreshed copy was stale or absent.

Here the target exists ONLY in a fixture index repo
(SOMACOMARCHY_INDEX_REPO_URL) — it is in no shipped
snapshot and no seed — against a fresh HOME with no
index copy at all. Without the refresh the name cannot
resolve; with it, the install issues its plugin add.

Run: python3 tests/test_install_refresh.py   (exit 0 =
green)
"""

import json
import os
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


def base_env():
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")}
    return env


def git(repo, *args):
    proc = subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True,
                          env=base_env())
    assert proc.returncode == 0, (args, proc.stderr)
    return proc.stdout.strip()


def make_repo(path, files):
    os.makedirs(path, exist_ok=True)
    subprocess.run(["git", "init", "--quiet", path],
                   capture_output=True, env=base_env())
    git(path, "config", "user.email", "t@t")
    git(path, "config", "user.name", "t")
    for rel, content in files.items():
        write(os.path.join(path, rel), content, 0o644)
    git(path, "add", "-A")
    git(path, "commit", "--quiet", "-m", "fixture")
    return path


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-instref-")
    home = os.path.join(root, "home")
    os.makedirs(home)
    stubbin = os.path.join(root, "stubbin")
    write(os.path.join(stubbin, "omarchy"),
          '#!/bin/sh\necho "omarchy $@" >> "$STUB_LOG"\n')
    log = os.path.join(root, "stub.log")
    open(log, "w").close()
    fleet = [{
        "id": "fixture.future", "name": "future",
        "version": "1.0.0", "status": "built",
        "repo": "https://example.invalid/future",
        "note": "",
        "install": "omarchy plugin add "
                   "https://example.invalid/future --enable",
    }]
    index_repo = make_repo(
        os.path.join(root, "index-repo"),
        {"fleet.json": json.dumps(fleet)})
    env = base_env()
    env["HOME"] = home
    env["PATH"] = stubbin + ":" + env["PATH"]
    env["STUB_LOG"] = log
    env["XDG_STATE_HOME"] = os.path.join(home, ".local",
                                         "state")
    env["SOMACOMARCHY_INDEX_REPO_URL"] = index_repo
    env.pop("SOMACOMARCHY_FLEET_JSON", None)

    def run(args):
        return subprocess.run(
            [sys.executable, CLI] + args,
            capture_output=True, text=True, env=env)

    p = run(["install", "future"])
    with open(log) as f:
        adds = [l.rstrip() for l in f if l.strip()]
    check("install resolves a target that exists only in "
          "the refreshed index",
          p.returncode == 0
          and adds == ["omarchy plugin add "
                       "https://example.invalid/future "
                       "--enable"],
          "rc=%s adds=%s out=%s" % (p.returncode, adds,
                                    p.stdout[-300:]))
    check("the refresh is stated on the act",
          "fleet index: refreshed from" in p.stdout,
          p.stdout[:300])
    p = run(["--json", "install", "future"])
    check("--json install of the same target also "
          "resolves", p.returncode == 0,
          "rc=%s" % p.returncode)
    p = run(["install", "nosuchthing"])
    check("a target in no index still refuses, named",
          p.returncode == 2
          and "unknown install target: nosuchthing"
          in p.stderr + p.stdout,
          "rc=%s out=%s" % (p.returncode,
                            (p.stderr + p.stdout)[:300]))

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
