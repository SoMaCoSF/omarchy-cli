#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Fleet-refresh tests (v0.2.3 — the founder's box session
2026-12-03 ~01:24 PT, OMEN-02, CLI 0.2.2 installed):

The TUI's fleet table graded the fleet against STALE data:
conversation fleet 0.4.3 where the index served 0.4.6,
preflight 0.3.0 where it served 0.4.1, container 0.2.0
where it served 0.5.1 — so updates that existed were never
offered. Diagnosis (BUILD.md v0.2.3): only the sweeps
(check all, install all) refreshed the fleet index; list —
the TUI's only data source — a single check, and a single
update graded against whatever load_fleet() picked, and on
the box that was the shipped snapshot, whose copy time
(cli-install) outranked the index copy's fetch stamp.

Here:
  R1  a fixture index advances between runs: the first
      list grades v1; the second list — no manual step —
      grades v2; a single check and the update it offers
      follow the refreshed index.
  R2  the remote unreachable: list and a single check
      proceed on the local copy ONLY with the stale banner
      printed (fleet data stale — grades may understate
      available updates, age stated), and --json carries
      stale: true; never a silent clean pass.
  R3  the TUI, in-process: refresh() picks the index
      advance up on the next refresh, and the header
      carries the fleet data's age — the stale banner when
      the refresh behind it failed.

Everything runs against local git repos and a fake HOME —
no network, no real plugin, no real shell.

Run: python3 tests/test_fleetrefresh.py   (exit 0 = green)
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
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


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


def commit_files(repo, files, message="advance"):
    for rel, content in files.items():
        write(os.path.join(repo, rel), content, 0o644)
    git(repo, "add", "-A")
    git(repo, "commit", "--quiet", "-m", message)


def manifest(pid, version):
    return json.dumps({"id": pid, "version": version})


def entry(pid, repo, version):
    e = {"id": pid, "name": pid.split(".")[-1],
         "version": version, "status": "built", "repo": repo,
         "note": ""}
    e["install"] = ("omarchy plugin add %s --enable" % repo
                    if repo else None)
    return e


STUB = '#!/bin/sh\necho "$(basename "$0") $@" >> "$STUB_LOG"\n'


class Env:
    """A fake HOME + stub shell commands + an index remote."""

    def __init__(self, root, index_repo):
        self.root = root
        self.home = os.path.join(root, "home")
        os.makedirs(self.home)
        self.plugins = os.path.join(
            self.home, ".config", "omarchy", "plugins")
        stubbin = os.path.join(root, "stubbin")
        write(os.path.join(stubbin, "omarchy"), STUB)
        write(os.path.join(stubbin, "omarchy-shell"), STUB)
        self.log = os.path.join(root, "stub.log")
        open(self.log, "w").close()
        self.env = base_env()
        self.env["HOME"] = self.home
        self.env["PATH"] = stubbin + ":" + self.env["PATH"]
        self.env["STUB_LOG"] = self.log
        self.env["XDG_STATE_HOME"] = os.path.join(
            self.home, ".local", "state")
        self.env.pop("SOMACOMARCHY_FLEET_JSON", None)
        self.env["SOMACOMARCHY_INDEX_REPO_URL"] = index_repo

    def install_plugin(self, pid, version, bins=None):
        pdir = os.path.join(self.plugins, pid)
        write(os.path.join(pdir, "manifest.json"),
              manifest(pid, version), 0o644)
        write(os.path.join(pdir, "Panel.qml"),
              "import QtQuick\nItem {}\n", 0o644)
        for verb, body in (bins or {}).items():
            write(os.path.join(pdir, "bin", verb), body)
        return pdir

    def run(self, args, stdin=""):
        return subprocess.run([sys.executable, CLI] + args,
                              input=stdin, capture_output=True,
                              text=True, env=self.env)

    def installed_version(self, pid):
        path = os.path.join(self.plugins, pid, "manifest.json")
        if not os.path.isfile(path):
            return None
        with open(path) as f:
            return json.load(f)["version"]


def tui_app(env):
    """An App whose runner invokes the real command under
    env's HOME (the subprocess inherits this process's env,
    so set it for the call)."""
    import importlib.util
    from importlib.machinery import SourceFileLoader
    saved = dict(os.environ)
    os.environ.update(env.env)
    try:
        loader = SourceFileLoader(
            "clitui_refresh", os.path.join(BIN, "clitui.py"))
        spec = importlib.util.spec_from_loader(loader.name,
                                               loader)
        mod = importlib.util.module_from_spec(spec)
        loader.exec_module(mod)
        app = mod.App(runner=mod.SubprocessRunner(cmd=CLI))
        return mod, app
    finally:
        os.environ.clear()
        os.environ.update(saved)


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-refresh-")
    try:
        # ============ R1: the index advances ==============
        forma_repo = make_repo(
            os.path.join(root, "forma-repo"), {
                "manifest.json": manifest(
                    "somacomarchy.forma", "0.3.0"),
                "Panel.qml": "import QtQuick\nItem {}\n"})
        index_repo = make_repo(
            os.path.join(root, "index-repo"), {
                "fleet.json": json.dumps([
                    entry("somacomarchy.forma", forma_repo,
                          "0.3.0")])})
        env = Env(os.path.join(root, "r1"), index_repo)
        env.install_plugin("somacomarchy.forma", "0.2.0")

        p = env.run(["list"])
        check("R1: the first list grades the index's v1",
              "somacomarchy.forma" in p.stdout
              and "0.3.0" in p.stdout
              and "refreshed index copy" in p.stdout,
              p.stdout)
        p = env.run(["--json", "list"])
        obj = json.loads(p.stdout)
        rows = {r["id"]: r for r in obj["panels"]}
        check("R1: list --json names the refresh it graded "
              "against",
              obj.get("fleetIndex", {}).get("refreshed")
              is True
              and obj.get("fleetData", {}).get("kind")
              == "refreshed"
              and rows["somacomarchy.forma"]["fleetVersion"]
              == "0.3.0", p.stdout[:400])

        # the index advances — a new commit, nothing else
        commit_files(forma_repo, {
            "manifest.json": manifest("somacomarchy.forma",
                                      "0.4.0")})
        commit_files(index_repo, {
            "fleet.json": json.dumps([
                entry("somacomarchy.forma", forma_repo,
                      "0.4.0")])})

        p = env.run(["list"])
        check("R1: the second list grades v2 with no manual "
              "step",
              "0.4.0" in p.stdout, p.stdout)
        p = env.run(["check", "forma"])
        check("R1: a single check refreshes too, and grades "
              "against the advance",
              "fleet index: refreshed from" in p.stdout
              and "forma: available (0.2.0 -> 0.4.0)"
              in p.stdout, p.stdout)
        p = env.run(["update", "forma"])
        check("R1: the update the stale table never offered "
              "now lands",
              p.returncode == 0
              and env.installed_version("somacomarchy.forma")
              == "0.4.0",
              p.stdout + p.stderr)

        # ====== R2: the remote is unreachable =============
        # A box that refreshed once (the state dir holds the
        # index clone + its fetch stamp, 2h old) whose remote
        # then vanishes: the pull fails, the local copy
        # survives, and every grade must carry the banner.
        index2 = make_repo(
            os.path.join(root, "index2-repo"), {
                "fleet.json": json.dumps([
                    entry("somacomarchy.forma", forma_repo,
                          "0.3.0")])})
        env = Env(os.path.join(root, "r2"), index2)
        # forma carries a check verb here, so its grade is
        # the verb's — deterministic, no clone of the fleet
        # entry's repo involved in what R2 asserts.
        stub_check = ('#!/bin/sh\necho \'{"state": '
                      '"available", "current": "0.2.0", '
                      '"latest": "0.3.0"}\'\n')
        env.install_plugin("somacomarchy.forma", "0.2.0",
                           bins={"forma-update-check":
                                 stub_check})
        state = os.path.join(env.home, ".local", "state",
                             "omarchy", "somacomarchy-cli")
        subprocess.run(["git", "clone", "--quiet", index2,
                        os.path.join(state, "index")],
                       capture_output=True, env=base_env(),
                       check=True)
        import time as _time
        with open(os.path.join(state, "index-meta.json"),
                  "w") as f:
            json.dump({"fetchedAt": int(_time.time()) - 7200,
                       "head": "fixture", "url": index2}, f)
        shutil.rmtree(index2)  # the remote vanishes
        p = env.run(["list"])
        check("R2: an unreachable index prints the stale "
              "banner over the table, age stated",
              "fleet data stale — grades may understate "
              "available updates" in p.stdout
              and "age " in p.stdout, p.stdout[:600])
        forma_line = [l for l in p.stdout.split("\n")
                      if "somacomarchy.forma" in l]
        # The expected version is whichever local copy the
        # footer names: the fixture index copy (0.3.0) or
        # the shipped snapshot (its own forma version —
        # the two are graded by load_fleet's freshest-wins
        # rule, and the snapshot's contents move when it
        # is re-synced, v0.2.9's refresh included).
        snap = json.load(open(os.path.join(
            TREE, "bin", "fleet.json")))
        snap_forma = next(
            e.get("version") for e in snap
            if e["id"] == "somacomarchy.forma")
        expected = ("0.3.0" if "refreshed index copy"
                    in p.stdout else snap_forma)
        check("R2: the grades that follow are a local "
              "copy's, named as such in the footer",
              forma_line and expected in forma_line[0]
              and ("refreshed index copy" in p.stdout
                   or "shipped snapshot" in p.stdout),
              p.stdout)
        p = env.run(["check", "forma"])
        check("R2: a single check proceeds under the banner "
              "— graded, never a silent clean pass",
              "fleet data stale — grades may understate "
              "available updates" in p.stdout
              and "forma: available (0.2.0 -> 0.3.0)"
              in p.stdout, p.stdout)
        p = env.run(["--json", "check", "forma"])
        obj = json.loads(p.stdout)
        check("R2: --json carries the staleness on the "
              "verdict object",
              obj.get("fleetIndex", {}).get("stale") is True
              and "understate" in obj["fleetIndex"]
              .get("staleNote", ""), p.stdout[:400])

        # ============ R3: the TUI follows =================
        index3 = make_repo(
            os.path.join(root, "index3-repo"), {
                "fleet.json": json.dumps([
                    entry("somacomarchy.forma", forma_repo,
                          "0.3.0")])})
        env = Env(os.path.join(root, "r3"), index3)
        env.install_plugin("somacomarchy.forma", "0.2.0")
        tui, app = tui_app(env)
        saved = dict(os.environ)
        os.environ.update(env.env)
        try:
            assert app.refresh()
            by_id = {r["id"]: r for r in app.rows}
            check("R3: the TUI's first refresh grades the "
                  "index's v1",
                  by_id["somacomarchy.forma"]["fleetVersion"]
                  == "0.3.0", str(by_id))
            commit_files(index3, {
                "fleet.json": json.dumps([
                    entry("somacomarchy.forma", forma_repo,
                          "0.4.0")])})
            assert app.refresh()
            by_id = {r["id"]: r for r in app.rows}
            check("R3: the TUI's next refresh grades v2 — "
                  "the box defect, closed",
                  by_id["somacomarchy.forma"]["fleetVersion"]
                  == "0.4.0", str(by_id))
        finally:
            os.environ.clear()
            os.environ.update(saved)

        env = Env(os.path.join(root, "r3s"),
                  os.path.join(root, "no-such-index"))
        env.install_plugin("somacomarchy.forma", "0.2.0")
        tui, app = tui_app(env)
        saved = dict(os.environ)
        os.environ.update(env.env)
        try:
            assert app.refresh()
            header = "\n".join(tui.plain(
                tui.header_lines(app, 120)))
            check("R3: a failed refresh leaves the stale "
                  "banner in the TUI header, age stated",
                  "fleet data stale — grades may "
                  "understate available updates" in header
                  and "age " in header, header)
        finally:
            os.environ.clear()
            os.environ.update(saved)

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
