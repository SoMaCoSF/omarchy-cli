#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Branch tests (v0.2.5 — the founder's RYD press, 2026-12-03):

The founder's TUI `u` on RYD failed at step check: "the
installed copy is a checkout of branch imbuement-first-class;
the clone grades branch master only — no grade claimed". Two
facts composed the wall: his installed RYD predated
bin/ryd-plugin-update (so the press took the generic apply —
the own-verb preference is an existence test, and there was
no verb), and the generic path's clone_grade graded the
DEFAULT branch and refused any other checkout.

Here, against local git fixtures and a fake HOME:

  A  a branch-tracking install grades AVAILABLE from a clone
     of its DECLARED branch (the declaration rides the fleet
     index entry; the installed manifest predates the field);
  B  the update the TUI invokes lands the declared branch
     through the generic apply (the tree it lands carries
     the plugin's own verb for next time);
  C  a checkout on an UNDECLARED branch still refuses —
     check grades unknown naming both branches, update
     fails at step check, the tree untouched (the protection
     the refusal always existed for);
  D  the declaration resolves from the plugin's own manifest
     first (no index branch field needed);
  E  a plugin whose installed tree carries its own update
     verb is updated BY that verb, never the generic apply;
  F  with no declaration anywhere, behavior is exactly the
     old one: a non-default checkout refuses against the
     default-branch clone.

Run: python3 tests/test_branch.py   (exit 0 = all green)
"""

import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
CLI = os.path.join(BIN, "somacomarchy")

PASS = []
FAIL = []

PID = "somacomarchy.removeyourdata"
BRANCH = "imbuement-first-class"


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("ok   %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s  %s" % (name, detail))


def write(path, content, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, mode)


def base_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")}
    if extra:
        env.update(extra)
    return env


def git(repo, *args):
    proc = subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True,
                          env=base_env())
    assert proc.returncode == 0, (args, proc.stderr)
    return proc.stdout.strip()


def manifest(pid, version, branch=None):
    man = {"id": pid, "version": version}
    if branch:
        man["branch"] = branch
    return json.dumps(man)


def entry(pid, repo, version, branch=None):
    e = {"id": pid, "name": pid.split(".")[-1],
         "version": version, "status": "built", "repo": repo,
         "note": "",
         "install": "omarchy plugin add %s --enable" % repo}
    if branch:
        e["branch"] = branch
    return e


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


class Env:
    def __init__(self, root, fleet):
        self.root = root
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        self.plugins = os.path.join(
            self.home, ".config", "omarchy", "plugins")
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"), STUB, 0o755)
        write(os.path.join(stubbin, "omarchy-shell"), STUB,
              0o755)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = base_env()
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        self.fleet_path = os.path.join(root, "fleet.json")
        with open(self.fleet_path, "w") as f:
            json.dump(fleet, f)
        self.env["SOMACOMARCHY_FLEET_JSON"] = self.fleet_path

    def install_checkout(self, pid, repo, branch, commit):
        dest = os.path.join(self.plugins, pid)
        subprocess.run(["git", "clone", "-q", repo, dest],
                       check=True, env=base_env(),
                       capture_output=True)
        git(dest, "checkout", "-q", branch)
        git(dest, "reset", "-q", "--hard", commit)
        return dest

    def install_plain(self, pid, version, branch=None, bins=None):
        pdir = os.path.join(self.plugins, pid)
        write(os.path.join(pdir, "manifest.json"),
              manifest(pid, version, branch), 0o644)
        write(os.path.join(pdir, "Panel.qml"),
              "import QtQuick\nItem {}\n", 0o644)
        for verb, body in (bins or {}).items():
            write(os.path.join(pdir, "bin", verb), body, 0o755)
        return pdir

    def run(self, args):
        return subprocess.run([sys.executable, CLI] + args,
                              capture_output=True, text=True,
                              env=self.env)

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]

    def installed_version(self, pid):
        path = os.path.join(self.plugins, pid, "manifest.json")
        if not os.path.isfile(path):
            return None
        with open(path) as f:
            return json.load(f)["version"]


def make_branch_repo(path):
    """master: A (0.4.0). imbuement-first-class: B (0.5.0, no
    branch field — the pre-fix installed state), then C
    (0.6.0, declaring the branch). rogue: forked at B."""
    os.makedirs(path, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "master", path],
                   check=True, env=base_env(), capture_output=True)
    git(path, "config", "user.email", "t@t")
    git(path, "config", "user.name", "t")

    def commit(version, branch_field=None):
        write(os.path.join(path, "manifest.json"),
              manifest(PID, version, branch_field), 0o644)
        write(os.path.join(path, "Panel.qml"),
              "import QtQuick\nItem {}\n", 0o644)
        git(path, "add", "-A")
        git(path, "commit", "-q", "-m", "v%s" % version)
        return git(path, "rev-parse", "HEAD")

    hashes = {}
    hashes["a"] = commit("0.4.0")
    git(path, "checkout", "-q", "-b", BRANCH)
    hashes["b"] = commit("0.5.0")
    hashes["c"] = commit("0.6.0", branch_field=BRANCH)
    git(path, "checkout", "-q", "-b", "rogue", hashes["b"])
    git(path, "checkout", "-q", "master")
    return hashes


def make_master_repo(path, pid, version):
    os.makedirs(path, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", "master", path],
                   check=True, env=base_env(), capture_output=True)
    git(path, "config", "user.email", "t@t")
    git(path, "config", "user.name", "t")
    write(os.path.join(path, "manifest.json"),
          manifest(pid, version), 0o644)
    write(os.path.join(path, "Panel.qml"),
          "import QtQuick\nItem {}\n", 0o644)
    git(path, "add", "-A")
    git(path, "commit", "-q", "-m", "v%s" % version)
    return path


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-branch-")
    repo = os.path.join(root, "ryd-repo")
    hashes = make_branch_repo(repo)

    # ============ A: check grades the declared branch ======
    fleet = [entry(PID, repo, "0.6.0", branch=BRANCH)]
    env = Env(os.path.join(root, "a"), fleet)
    env.install_checkout(PID, repo, BRANCH, hashes["b"])
    p = env.run(["check", "ryd"])
    check("A: a branch-tracking install grades available "
          "from the declared branch's clone",
          p.returncode == 0
          and "ryd: available (0.5.0 -> 0.6.0)" in p.stdout,
          p.stdout + p.stderr)
    p = env.run(["--json", "check", "ryd"])
    obj = json.loads(p.stdout)
    check("A: --json names the branch graded",
          obj["check"]["branch"] == BRANCH
          and obj["check"]["source"] == "clone", p.stdout[:400])

    # ============ B: the update lands the branch ===========
    env = Env(os.path.join(root, "b"), fleet)
    env.install_checkout(PID, repo, BRANCH, hashes["b"])
    p = env.run(["update", "ryd"])
    check("B: the generic apply updates along the declared "
          "branch (the TUI's update path)",
          p.returncode == 0
          and env.installed_version(PID) == "0.6.0",
          p.stdout + p.stderr)
    check("B: the landed tree is the branch's (it declares "
          "the branch, and carries the line's manifest)",
          json.loads(open(os.path.join(
              env.plugins, PID, "manifest.json")).read()).get(
                  "branch") == BRANCH, "")
    check("B: the enable sequence ran",
          "omarchy-shell shell rescanPlugins" in env.stub_lines()
          and ("omarchy plugin enable %s" % PID)
          in env.stub_lines(), str(env.stub_lines()))

    # ============ C: an undeclared checkout refuses ========
    env = Env(os.path.join(root, "c"), fleet)
    env.install_checkout(PID, repo, "rogue", hashes["b"])
    p = env.run(["--json", "check", "ryd"])
    obj = json.loads(p.stdout)
    check("C: check grades unknown, naming the checkout's "
          "branch and the declared one",
          p.returncode == 1 and obj["state"] == "unknown"
          and "rogue" in obj["error"]
          and BRANCH in obj["error"], p.stdout[:400])
    p = env.run(["update", "ryd"])
    check("C: update fails at step check and the tree is "
          "untouched",
          p.returncode == 1
          and "failed at step check" in p.stdout
          and env.installed_version(PID) == "0.5.0",
          p.stdout + p.stderr)

    # ============ D: the manifest declares it first ========
    fleet_d = [entry(PID, repo, "0.6.0")]
    env = Env(os.path.join(root, "d"), fleet_d)
    env.install_plain(PID, "0.5.0", branch=BRANCH)
    p = env.run(["check", "ryd"])
    check("D: resolution reads the plugin's own manifest "
          "before the index (no index branch field)",
          p.returncode == 0
          and "ryd: available (0.5.0 -> 0.6.0)" in p.stdout,
          p.stdout + p.stderr)

    # ============ E: the own verb is preferred =============
    forma_repo = make_master_repo(
        os.path.join(root, "forma-repo"),
        "somacomarchy.forma", "0.3.0")
    fleet_e = [entry("somacomarchy.forma", forma_repo, "0.3.0")]
    env = Env(os.path.join(root, "e"), fleet_e)
    stub = ('#!/bin/sh\n'
            'd="$(cd "$(dirname "$0")/.." && pwd)"\n'
            'echo ran >> "$d/verb-ran.txt"\n'
            'echo "verdict: updated by the panel\'s own verb"\n')
    env.install_plain("somacomarchy.forma", "0.2.0",
                      bins={"forma-update": stub})
    p = env.run(["update", "forma"])
    marker = os.path.join(env.plugins, "somacomarchy.forma",
                          "verb-ran.txt")
    check("E: a plugin carrying its own update verb is "
          "updated by it, never the generic apply",
          p.returncode == 0 and os.path.isfile(marker)
          and env.installed_version("somacomarchy.forma")
          == "0.2.0", p.stdout + p.stderr)

    # ============ F: no declaration, old behavior ==========
    env = Env(os.path.join(root, "f"), fleet_e)
    dest = os.path.join(env.plugins, "somacomarchy.forma")
    subprocess.run(["git", "clone", "-q", forma_repo, dest],
                   check=True, env=base_env(), capture_output=True)
    git(dest, "checkout", "-q", "-b", "side")
    p = env.run(["--json", "check", "forma"])
    obj = json.loads(p.stdout)
    check("F: with no branch declared anywhere, a non-default "
          "checkout refuses against the default-branch clone, "
          "exactly as before",
          p.returncode == 1 and obj["state"] == "unknown"
          and "the clone grades branch master only"
          in obj["error"], p.stdout[:400])

    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
