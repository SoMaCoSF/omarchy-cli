#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Fleet-fix tests (v0.2.1 — the founder's box session
2026-12-03, OMEN-02, CLI 0.2.0 installed):

  D1  check could not grade verb-less installs (forma's
      DETAIL verdict: "no forma-update-check bin in its
      tree"). Here: a verb-less forma-shaped install grades
      available from a fresh clone, basis stated; a failed
      clone grades unknown with the reason named; a verb
      that answers in the manager-probe rows shape grades
      from its own row.
  D2  update had the same hole, and install-all called
      stale rows done. Here: the generic apply updates the
      verb-less install (snapshot, replace, enable), ahead
      is refused, the agent gate holds, and install-all's
      completion line counts added / already current /
      present but stale with the update verb named.
  D3  the shipped fleet data was a stale snapshot and the
      surfaces disagreed. Here: the sweeps refresh the
      index from the super repo first (a fixture index with
      an entry the snapshot lacks governs the sweep; a
      failed refresh proceeds on the snapshot with its age
      stated), and menu / list / TUI fleet / TUI detail all
      render the same probe result for the same fixture
      fleet.

Everything runs against local git repos and a fake HOME —
no network, no real plugin, no real shell.

Run: python3 tests/test_fleetfix.py   (exit 0 = all green)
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
    env = base_env()
    proc = subprocess.run(["git", "-C", repo] + list(args),
                          capture_output=True, text=True, env=env)
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def make_repo(path, files):
    """A local git repo carrying `files` {relpath: content}."""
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
    """A fake HOME + stub shell commands + fixture repos."""

    def __init__(self, root, fleet=None, index_repo=None):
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
        if fleet is not None:
            self.fleet_path = os.path.join(root, "fleet.json")
            with open(self.fleet_path, "w") as f:
                json.dump(fleet, f)
            self.env["SOMACOMARCHY_FLEET_JSON"] = \
                self.fleet_path
        if index_repo is not None:
            self.env["SOMACOMARCHY_INDEX_REPO_URL"] = index_repo
        self.state = os.path.join(self.home, ".local", "state",
                                  "omarchy", "somacomarchy-cli")
        self.inv_log = os.path.join(self.state,
                                    "invocations.jsonl")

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

    def stub_lines(self):
        with open(self.log) as f:
            return [l.rstrip("\n") for l in f if l.strip()]

    def invocations(self):
        if not os.path.exists(self.inv_log):
            return []
        with open(self.inv_log) as f:
            return [json.loads(l) for l in f if l.strip()]

    def installed_version(self, pid):
        path = os.path.join(self.plugins, pid, "manifest.json")
        if not os.path.isfile(path):
            return None
        with open(path) as f:
            return json.load(f)["version"]


def main():
    root = tempfile.mkdtemp(prefix="somacomarchy-fleetfix-")
    try:
        # ---- fixture repos --------------------------------
        forma_repo = make_repo(os.path.join(root, "forma-repo"), {
            "manifest.json": manifest("somacomarchy.forma",
                                      "0.3.0"),
            "Panel.qml": "import QtQuick\nItem {}\n"})
        conv_repo = make_repo(os.path.join(root, "conv-repo"), {
            "manifest.json": manifest(
                "somacomarchy.conversation", "0.4.3"),
            "Panel.qml": "import QtQuick\nItem {}\n"})
        fleet = [
            entry("somacomarchy.forma", forma_repo, "0.3.0"),
            entry("somacomarchy.conversation", conv_repo,
                  "0.4.3"),
            entry("somacomarchy.preflight",
                  os.path.join(root, "preflight-repo"), "0.3.0"),
            entry("somacomarchy.manager",
                  os.path.join(root, "manager-repo"), "0.1.1"),
        ]

        # ================= D1: the clone-grade =============
        env = Env(os.path.join(root, "d1"), fleet=fleet)
        # forma 0.2.0-shaped: a manifest and a panel, NO bins
        env.install_plugin("somacomarchy.forma", "0.2.0")
        p = env.run(["check", "forma"])
        check("D1: a verb-less install grades available from "
              "the clone",
              p.returncode == 0
              and "forma: available (0.2.0 -> 0.3.0)"
              in p.stdout, p.stdout + p.stderr)
        check("D1: the verdict states its basis",
              "graded from clone; the installed copy predates "
              "the check verb" in p.stdout, p.stdout)
        p = env.run(["--json", "check", "forma"])
        obj = json.loads(p.stdout)
        check("D1: --json carries the state, the clone as "
              "source, and the basis",
              obj["state"] == "available"
              and obj["check"]["source"] == "clone"
              and obj["check"]["current"] == "0.2.0"
              and obj["check"]["latest"] == "0.3.0"
              and "predates the check verb" in obj["basis"],
              p.stdout[:400])
        # a failed clone: unknown, reason named
        broken = [dict(e) for e in fleet]
        broken[0] = entry("somacomarchy.forma",
                          os.path.join(root, "no-such-repo"),
                          "0.3.0")
        env_b = Env(os.path.join(root, "d1b"), fleet=broken)
        env_b.install_plugin("somacomarchy.forma", "0.2.0")
        p = env_b.run(["--json", "check", "forma"])
        obj = json.loads(p.stdout)
        check("D1: a failed clone grades unknown with the "
              "reason named",
              p.returncode == 1 and obj["state"] == "unknown"
              and "clone failed" in obj["error"], p.stdout[:400])
        # dry-run clones nothing
        p = env.run(["--dry-run", "check", "forma"])
        check("D1: --dry-run check runs nothing",
              p.returncode == 0 and "[dry-run]" in p.stdout,
              p.stdout)
        # the manager-probe rows shape grades from its own row
        rows = json.dumps({"fleet": [{
            "id": "somacomarchy.manager",
            "installedVersion": "0.1.0",
            "repoVersion": "0.1.1", "state": "older"}]})
        env.install_plugin(
            "somacomarchy.manager", "0.1.0",
            bins={"manager-probe":
                  "#!/bin/sh\necho '%s'\n" % rows})
        p = env.run(["check", "manager"])
        check("D1: a verb answering in fleet-rows shape "
              "grades from its own row",
              p.returncode == 0
              and "manager: available (0.1.0 -> 0.1.1)"
              in p.stdout, p.stdout + p.stderr)

        # ================= D2: the generic apply ===========
        env = Env(os.path.join(root, "d2"), fleet=fleet)
        env.install_plugin("somacomarchy.forma", "0.2.0")
        p = env.run(["update", "forma"])
        check("D2: the generic apply updates a verb-less "
              "install",
              p.returncode == 0
              and env.installed_version("somacomarchy.forma")
              == "0.3.0", p.stdout + p.stderr)
        check("D2: the verdict names the generic apply and "
              "its basis",
              "verdict: updated plugin 0.2.0 -> 0.3.0"
              in p.stdout and "generic apply" in p.stdout
              and "predates" in p.stdout, p.stdout)
        lines = env.stub_lines()
        check("D2: the enable sequence ran (rescanPlugins + "
              "plugin enable)",
              "omarchy-shell shell rescanPlugins" in lines
              and "omarchy plugin enable somacomarchy.forma"
              in lines, str(lines))
        backups = os.path.join(env.state, "backups",
                               "somacomarchy.forma")
        stamps = os.listdir(backups) if os.path.isdir(backups) \
            else []
        snap = None
        if stamps:
            with open(os.path.join(backups, stamps[0],
                                   "manifest.json")) as f:
                snap = json.load(f)["version"]
        check("D2: the pre-update tree was snapshotted "
              "outside the plugins dir",
              snap == "0.2.0", str(stamps))
        inv = [r for r in env.invocations()
               if r["action"] == "update"]
        check("D2: the generic apply is receipted",
              inv and inv[-1]["target"] == "forma"
              and inv[-1]["exit"] == 0, str(inv[-1:]))
        # ahead is refused, the tree untouched
        env_a = Env(os.path.join(root, "d2a"), fleet=fleet)
        env_a.install_plugin("somacomarchy.forma", "0.4.0")
        p = env_a.run(["update", "forma"])
        check("D2: ahead is refused and never overwritten",
              p.returncode == 0 and "ahead" in p.stdout
              and "never overwritten" in p.stdout
              and env_a.installed_version("somacomarchy.forma")
              == "0.4.0"
              and env_a.stub_lines() == [],
              p.stdout + str(env_a.stub_lines()))
        # the agent gate holds on the generic path too
        env_g = Env(os.path.join(root, "d2g"), fleet=fleet)
        env_g.install_plugin("somacomarchy.forma", "0.2.0")
        p = env_g.run(["--actor", "agent:conversation",
                       "update", "forma"])
        check("D2: the agent gate refuses the generic apply",
              p.returncode == 3
              and env_g.installed_version("somacomarchy.forma")
              == "0.2.0" and env_g.stub_lines() == [],
              "rc=%s" % p.returncode)

        # ================= D2b: install-all truth ==========
        fleet_b = [
            entry("test.alpha",
                  "https://example.invalid/alpha", "1.0.0"),
            entry("test.beta",
                  "https://example.invalid/beta", "1.0.0"),
            entry("somacomarchy.forma", forma_repo, "0.3.0"),
            entry("test.seat", None, "1.0.0"),
        ]
        env = Env(os.path.join(root, "d2b"), fleet=fleet_b)
        env.install_plugin("test.beta", "1.0.0")
        env.install_plugin("somacomarchy.forma", "0.2.0")
        p = env.run(["install", "all"])
        adds = [l for l in env.stub_lines()
                if "plugin add" in l]
        check("D2b: only the missing row is added",
              adds == ["omarchy plugin add "
                       "https://example.invalid/alpha --enable"],
              str(adds))
        check("D2b: the completion line counts added / "
              "already current / present but stale — and "
              "the package row (no route data in this "
              "fixture) in the v0.2.4 addendum, not as a "
              "skip count",
              "install all: 1 added, 1 already current, "
              "1 present but stale, 0 failed"
              in p.stdout
              and "package-route rows: 0 installed by "
              "their route, 0 grade-unknown, 0 package "
              "not located, 1 nothing to install by "
              "design" in p.stdout, p.stdout)
        check("D2b: the stale row names its update verb",
              "forma: present but stale (installed 0.2.0, "
              "fleet 0.3.0) — update it with: somacomarchy "
              "update forma" in p.stdout, p.stdout)
        check("D2b: no bare completion claim over stale rows",
              "install all complete" not in p.stdout,
              p.stdout)

        # ================= D3: the index refresh ===========
        delta_repo = make_repo(
            os.path.join(root, "delta-repo"), {
                "manifest.json": manifest("test.delta", "1.0.0"),
                "Panel.qml": "import QtQuick\nItem {}\n"})
        index_repo = make_repo(
            os.path.join(root, "index-repo"), {
                "fleet.json": json.dumps([
                    entry("somacomarchy.forma", forma_repo,
                          "0.3.0"),
                    entry("test.delta", delta_repo, "1.0.0"),
                    entry("test.seat", None, "1.0.0")])})
        env = Env(os.path.join(root, "d3"), fleet=None,
                  index_repo=index_repo)
        env.install_plugin("somacomarchy.forma", "0.2.0")
        p = env.run(["install", "all"])
        check("D3: the sweep refreshes the index first and "
              "says so",
              "fleet index: refreshed from" in p.stdout
              and index_repo in p.stdout, p.stdout)
        adds = [l for l in env.stub_lines()
                if "plugin add" in l]
        check("D3: an entry the shipped snapshot lacks "
              "governs the sweep once refreshed",
              adds == ["omarchy plugin add %s --enable"
                       % delta_repo], str(adds))
        p = env.run(["list"])
        check("D3: later surfaces read the refreshed copy "
              "and name it",
              "test.delta" in p.stdout
              and "refreshed index copy" in p.stdout,
              p.stdout)
        # a failed refresh proceeds on the snapshot, age stated
        env = Env(os.path.join(root, "d3f"), fleet=None,
                  index_repo=os.path.join(root, "no-index"))
        p = env.run(["install", "all"])
        check("D3: a failed refresh proceeds on the "
              "snapshot, with its age stated",
              "fleet index: refresh failed" in p.stdout
              and "proceeding on the snapshot copy (age "
              in p.stdout and "install all:" in p.stdout,
              p.stdout[:500])

        # ============ one probe, four surfaces =============
        env = Env(os.path.join(root, "agree"), fleet=fleet)
        env.install_plugin("somacomarchy.forma", "0.2.0")
        stub_check = ('#!/bin/sh\necho \'{"state": "current", '
                      '"current": "0.3.0", "latest": "0.3.0"}\'\n')
        env.install_plugin("somacomarchy.preflight", "0.3.0",
                           bins={"preflight-update-check":
                                 stub_check})
        # (1) list, text
        p = env.run(["list"])
        forma_line = [l for l in p.stdout.split("\n")
                      if "somacomarchy.forma" in l]
        conv_line = [l for l in p.stdout.split("\n")
                     if "somacomarchy.conversation" in l]
        check("agree: list (text) shows forma installed "
              "0.2.0 and conversation absent",
              forma_line and "0.2.0" in forma_line[0]
              and conv_line and "—" in conv_line[0],
              p.stdout)
        # (2) list, --json
        p = env.run(["--json", "list"])
        rows = {r["id"]: r
                for r in json.loads(p.stdout)["panels"]}
        check("agree: list (--json) carries the same probe "
              "result",
              rows["somacomarchy.forma"]["installedVersion"]
              == "0.2.0"
              and rows["somacomarchy.forma"]["fleetVersion"]
              == "0.3.0"
              and rows["somacomarchy.conversation"]
              ["installedVersion"] is None, p.stdout[:300])
        # (3) the numbered menu: Fleet > list, Updates >
        # check forma. (v0.2.6 supersession: the Updates
        # menu gained "update all (--all)" at position 2,
        # so check forma is item 6, not 5 — the numeric
        # path below moved with the menu it drives.)
        p = env.run([], stdin="3\n5\n2\n6\n0\n")
        check("agree: the menu renders the same list and "
              "the same grade",
              "somacomarchy.forma" in p.stdout
              and "forma: available (0.2.0 -> 0.3.0)"
              in p.stdout, p.stdout[-800:])
        # (4) the TUI, in-process against the same HOME
        import importlib.util
        from importlib.machinery import SourceFileLoader
        saved = dict(os.environ)
        os.environ.update(env.env)
        try:
            loader = SourceFileLoader(
                "clitui_agree", os.path.join(BIN, "clitui.py"))
            spec = importlib.util.spec_from_loader(
                loader.name, loader)
            tui = importlib.util.module_from_spec(spec)
            loader.exec_module(tui)
            app = tui.App(
                runner=tui.SubprocessRunner(cmd=CLI))
            assert app.refresh()
            by_id = {r["id"]: r for r in app.rows}
            grade = app.check_row(
                by_id["somacomarchy.forma"])
            app.selected = app.rows.index(
                by_id["somacomarchy.forma"])
            app.view = "detail"
            detail = "\n".join(tui.plain(
                tui.render_detail(app, 100)))
        finally:
            os.environ.clear()
            os.environ.update(saved)
        check("agree: the TUI fleet row is the command's "
              "probe result",
              by_id["somacomarchy.forma"]["installedVersion"]
              == "0.2.0"
              and by_id["somacomarchy.conversation"]
              ["installedVersion"] is None)
        check("agree: the TUI grade is the command's grade, "
              "basis included",
              grade["state"] == "available"
              and grade["current"] == "0.2.0"
              and grade["latest"] == "0.3.0"
              and "predates the check verb"
              in (grade["basis"] or ""), str(grade))
        check("agree: the TUI detail renders the same "
              "installed version and grade",
              "installed 0.2.0" in detail
              and "available" in detail
              and "graded from clone" in detail,
              detail[:600])

        print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
        return 1 if FAIL else 0
    finally:
        shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
