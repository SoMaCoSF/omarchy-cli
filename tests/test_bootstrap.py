#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Bootstrap test (v0.2.1; re-proven at every release
since): the founder's box runs the 0.2.0 command. His
path to the current release is the self-update that
0.2.0 already carries — `somacomarchy update --self`. This
test proves that path: the 0.2.0 tree is taken from this
repo's own history, installed into a fake HOME the way
cli-install installs it, pointed at a stub remote carrying
the current tree, and its `update --self` must
land the new tree, refresh the installed command, and show
the fleet row the old snapshot lacked (the container).

Run: python3 tests/test_bootstrap.py  (exit 0 = all green)
"""

import io
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    if cond:
        PASS.append(name)
        print("ok   %s" % name)
    else:
        FAIL.append(name)
        print("FAIL %s  %s" % (name, detail))


def base_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")}
    if extra:
        env.update(extra)
    return env


def find_commit_with_version(version):
    """Newest commit in this repo whose manifest.json
    declares `version`."""
    log = subprocess.run(
        ["git", "-C", TREE, "log", "--format=%H"],
        capture_output=True, text=True, env=base_env())
    for commit in log.stdout.split():
        show = subprocess.run(
            ["git", "-C", TREE, "show",
             "%s:manifest.json" % commit],
            capture_output=True, text=True, env=base_env())
        if show.returncode != 0:
            continue
        try:
            if json.loads(show.stdout)["version"] == version:
                return commit
        except (ValueError, KeyError):
            continue
    return None


def extract_commit(commit, dest):
    arc = subprocess.run(
        ["git", "-C", TREE, "archive", commit],
        capture_output=True, env=base_env())
    assert arc.returncode == 0
    with tarfile.open(fileobj=io.BytesIO(arc.stdout)) as tf:
        tf.extractall(dest)


def git_init_commit(path):
    def git(*args):
        proc = subprocess.run(["git", "-C", path] + list(args),
                              capture_output=True, text=True,
                              env=base_env())
        assert proc.returncode == 0, proc.stderr
    subprocess.run(["git", "init", "--quiet", path],
                   capture_output=True, env=base_env())
    git("config", "user.email", "t@t")
    git("config", "user.name", "t")
    git("add", "-A")
    git("commit", "--quiet", "-m", "stub remote")


def write(path, content, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(content)
    os.chmod(path, mode)


def main():
    with open(os.path.join(TREE, "manifest.json")) as f:
        current_version = json.load(f)["version"]
    old_commit = find_commit_with_version("0.2.0")
    check("the 0.2.0 tree is recoverable from history",
          old_commit is not None)
    if old_commit is None:
        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1

    root = tempfile.mkdtemp(prefix="somacomarchy-bootstrap-")
    try:
        # the stub remote: the current tree, as a git repo
        remote = os.path.join(root, "remote")
        shutil.copytree(
            TREE, remote,
            ignore=shutil.ignore_patterns(
                ".git", "__pycache__", "*.bk", "*.bk-*"))
        git_init_commit(remote)

        # the box: the 0.2.0 tree, installed the way
        # cli-install installs it
        home = os.path.join(root, "home")
        plugins = os.path.join(home, ".config", "omarchy",
                               "plugins")
        installed = os.path.join(plugins, "somacomarchy.cli")
        extract_commit(old_commit, installed)
        bindir = os.path.join(home, ".local", "bin")
        os.makedirs(bindir, exist_ok=True)
        for name in ("somacomarchy", "fleet.json"):
            src = os.path.join(installed, "bin", name)
            shutil.copy2(src, os.path.join(bindir, name))
        os.chmod(os.path.join(bindir, "somacomarchy"), 0o755)

        stubbin = os.path.join(root, "stubbin")
        stub = ('#!/bin/sh\necho "$(basename "$0") $@" '
                '>> "$STUB_LOG"\n')
        write(os.path.join(stubbin, "omarchy"), stub)
        write(os.path.join(stubbin, "omarchy-shell"), stub)
        log = os.path.join(root, "stub.log")
        open(log, "w").close()

        state = os.path.join(home, ".local", "state",
                             "omarchy", "cli-panel")
        env = base_env()
        env.update({
            "HOME": home,
            "PATH": stubbin + ":" + env["PATH"],
            "STUB_LOG": log,
            "XDG_STATE_HOME": os.path.join(home, ".local",
                                           "state"),
            "CLI_PANEL_REPO_URL": remote,
            "CLI_PANEL_UPDATE_RAW_URL":
                "file://" + os.path.join(remote,
                                         "manifest.json"),
            "CLI_PANEL_STATE_DIR": state,
            # Hermetic grading acts (v0.2.3): the refreshed
            # command's list refreshes the fleet index first;
            # a nonexistent local target fails fast and the
            # list proceeds on the shipped snapshot.
            "SOMACOMARCHY_INDEX_REPO_URL": os.path.join(
                root, "no-such-index-repo"),
            "CLI_PANEL_PLUGINS_DIR": plugins,
        })
        old_cmd = os.path.join(bindir, "somacomarchy")
        p = subprocess.run([sys.executable, old_cmd,
                            "--version"], capture_output=True,
                           text=True, env=env)
        check("the installed command is the 0.2.0 one",
              p.stdout.strip() == "somacomarchy 0.2.0",
              p.stdout)

        p = subprocess.run([sys.executable, old_cmd,
                            "update", "--self"],
                           capture_output=True, text=True,
                           env=env)
        check("0.2.0's self-update carries the box to the "
              "current version",
              p.returncode == 0
              and "pre-update copy" in p.stdout,
              "rc=%s\n%s\n%s" % (p.returncode, p.stdout[-600:],
                                 p.stderr[-300:]))
        with open(os.path.join(installed, "manifest.json")) \
                as f:
            landed = json.load(f)["version"]
        check("the plugins tree now declares the current "
              "version",
              landed == current_version, landed)
        p = subprocess.run([old_cmd, "--version"],
                           capture_output=True, text=True,
                           env=env)
        check("the installed command answers the current "
              "version",
              p.stdout.strip()
              == "somacomarchy %s" % current_version,
              p.stdout + p.stderr)
        p = subprocess.run([old_cmd, "list"],
                           capture_output=True, text=True,
                           env=env)
        check("the refreshed command's list shows the "
              "container row the 0.2.0 snapshot lacked",
              "somacomarchy.container" in p.stdout, p.stdout)
        with open(log) as f:
            lines = [l.rstrip("\n") for l in f if l.strip()]
        check("the shell was told to rescan and enable",
              "omarchy-shell shell rescanPlugins" in lines
              and "omarchy plugin enable somacomarchy.cli"
              in lines, str(lines))

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
