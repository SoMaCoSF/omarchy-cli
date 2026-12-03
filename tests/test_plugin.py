#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11055 | somacomarchy.cli | SoMaCoSF
"""Plugin tests for somacomarchy.cli (SOM-DOC-11055): the
manifest shape, the command payload (the 11051 file through
0.1.x; evolved in place at 0.2.0 — fleet-driven list and
self-update), cli-install into a fake HOME (the command and
the TUI payload land and run against stubs, the re-run is
idempotent, --remove restores), the probe and state verbs,
the Docs seat, and the update-check grades —
including the fixed authority rule (the fresh clone grades;
the fetch is advisory) with the stale-fetch fixture from the
founder's device case.

The 11051 command suite itself lives beside this file as
tests/run_tests.py, carried over with its paths adapted.

Run: python3 -m unittest discover -s tests -v
     (or: python3 tests/test_plugin.py)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
TREE = os.path.dirname(HERE)
BIN = os.path.join(TREE, "bin")
COMMAND = os.path.join(BIN, "somacomarchy")
INSTALLER = os.path.join(BIN, "cli-install")


def base_env(extra=None):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("GIT_")}
    if extra:
        env.update(extra)
    return env


def run(argv, env, stdin=""):
    proc = subprocess.run(argv, input=stdin, capture_output=True,
                          text=True, env=env)
    return proc.returncode, proc.stdout, proc.stderr


class TestManifestShape(unittest.TestCase):
    def test_manifest_parses_and_names_the_plugin(self):
        with open(os.path.join(TREE, "manifest.json")) as fh:
            manifest = json.load(fh)
        self.assertEqual(manifest["id"], "somacomarchy.cli")
        self.assertEqual(manifest["version"], "0.2.9")
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertTrue(manifest["keepLoaded"])
        self.assertIn("panel", manifest["kinds"])
        self.assertIn("service", manifest["kinds"])
        for entry in manifest["entryPoints"].values():
            self.assertTrue(os.path.isfile(os.path.join(TREE, entry)),
                            entry)

    def test_command_payload_provenance_and_version(self):
        # Through 0.1.x the command shipped byte-identical to
        # SOM-DOC-11051 (sha256 in the build record). At 0.2.0
        # the founder's catch ("there is no update for cli in
        # cli") evolved it in place: fleet-driven list, the
        # cli panel row, self-update. The 11051 header stays
        # as its provenance; the version answer is the
        # in-tree witness of the new state.
        with open(COMMAND, encoding="utf-8") as fh:
            head = fh.read(2000)
        self.assertIn("SOM-DOC-11051", head)
        rc, out, _ = run([sys.executable, COMMAND, "--version"],
                         base_env())
        self.assertEqual(rc, 0)
        self.assertEqual(out.strip(), "somacomarchy 0.2.9")
        # the installer's payload sits beside it, as it requires
        for name in ("fleet.json", "aliases.sh", "cli-install",
                     "clitui.py", "somacomarchy-tui",
                     os.path.join("keybindings", "global.json")):
            self.assertTrue(os.path.isfile(os.path.join(BIN, name)),
                            name)


class FakeHomeCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cli-panel-test-")
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        with open(os.path.join(self.home, ".bashrc"), "w") as fh:
            fh.write("# my bashrc\nexport EDITOR=vim\n")
        self.state = os.path.join(self.tmp, "panel-state")
        self.env = base_env({
            "HOME": self.home,
            "SOMACOMARCHY_INDEX_REPO_URL": os.path.join(
                self.tmp, "no-such-index-repo"),
            "CLI_PANEL_STATE_DIR": self.state,
            "XDG_STATE_HOME": os.path.join(self.home, ".local",
                                           "state"),
        })
        self.env.pop("SOMACOMARCHY_BIN_DIR", None)
        self.bindir = os.path.join(self.home, ".local", "bin")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def install(self, *args):
        return run(["bash", INSTALLER] + list(args), self.env)


class TestCliInstall(FakeHomeCase):
    def test_install_lands_and_the_command_runs(self):
        rc, out, err = self.install()
        self.assertEqual(rc, 0, out + err)
        landed = os.path.join(self.bindir, "somacomarchy")
        self.assertTrue(os.access(landed, os.X_OK))
        self.assertTrue(os.path.isfile(
            os.path.join(self.bindir, "fleet.json")))
        with open(os.path.join(self.home, ".bashrc")) as fh:
            rc_text = fh.read()
        self.assertIn("# >>> somacomarchy aliases", rc_text)
        self.assertIn("panel-chat='somacomarchy open conversation'",
                      rc_text)
        # the installed command runs `list` against stubs
        stubbin = os.path.join(self.tmp, "stubbin")
        os.makedirs(stubbin)
        for name in ("omarchy-shell", "omarchy"):
            path = os.path.join(stubbin, name)
            with open(path, "w") as fh:
                fh.write("#!/bin/sh\nexit 0\n")
            os.chmod(path, 0o755)
        env = dict(self.env)
        env["PATH"] = stubbin + ":" + env["PATH"]
        rc, out, err = run([landed, "list"], env)
        self.assertEqual(rc, 0, out + err)
        self.assertIn("conversation", out)
        self.assertIn("somacomarchy.removeyourdata", out)
        # the TUI payload lands beside the command (0.2.0) and
        # the installed launcher renders a frame
        tui_bin = os.path.join(self.bindir, "somacomarchy-tui")
        self.assertTrue(os.access(tui_bin, os.X_OK))
        self.assertTrue(os.path.isfile(
            os.path.join(self.bindir, "clitui.py")))
        self.assertTrue(os.path.isfile(os.path.join(
            self.bindir, "keybindings", "global.json")))
        rc, out, err = run([tui_bin, "--dump", "fleet"], env)
        self.assertEqual(rc, 0, out + err)
        self.assertIn("FLEET", out)
        self.assertIn("somacomarchy.cli", out)

    def test_idempotent_rerun_and_remove_restores(self):
        self.install()
        home = self.home
        bks1 = sorted(f for f in os.listdir(home) if ".bk-" in f)
        rc, out, err = self.install()
        self.assertEqual(rc, 0, out + err)
        self.assertIn("unchanged", out)
        bks2 = sorted(f for f in os.listdir(home) if ".bk-" in f)
        self.assertEqual(bks1, bks2)
        rc, out, err = self.install("--remove")
        self.assertEqual(rc, 0, out + err)
        with open(os.path.join(home, ".bashrc")) as fh:
            self.assertEqual(fh.read(),
                             "# my bashrc\nexport EDITOR=vim\n")
        self.assertFalse(os.path.exists(
            os.path.join(self.bindir, "somacomarchy")))
        self.assertFalse(os.path.exists(
            os.path.join(self.bindir, "somacomarchy-tui")))
        self.assertFalse(os.path.exists(
            os.path.join(self.bindir, "keybindings")))


class TestProbeAndState(FakeHomeCase):
    def probe(self):
        rc, out, err = run([os.path.join(BIN, "cli-probe")],
                           self.env)
        self.assertEqual(rc, 0, out + err)
        return json.loads(out)

    def test_absent_command_is_stated_plainly(self):
        status = self.probe()
        self.assertEqual(status["plugin"]["id"], "somacomarchy.cli")
        self.assertEqual(status["command"]["state"], "absent")
        self.assertIsNone(status["command"]["installedVersion"])
        self.assertEqual(status["command"]["treeVersion"], "0.2.9")
        self.assertEqual(status["settings"]["activeTab"], "status")

    def test_installed_command_reads_current(self):
        self.install()
        status = self.probe()
        self.assertEqual(status["command"]["state"], "current")
        self.assertEqual(status["command"]["installedVersion"],
                         "0.2.9")
        self.assertEqual(status["command"]["fleetData"], "present")
        self.assertEqual(status["command"]["aliases"], "present")

    def test_state_verb_round_trip_and_refusals(self):
        verb = os.path.join(BIN, "cli-state")
        rc, out, _ = run([verb, "set", "activeTab", "docs"],
                         self.env)
        self.assertEqual(rc, 0, out)
        rc, out, _ = run([verb, "get"], self.env)
        self.assertEqual(json.loads(out)["activeTab"], "docs")
        rc, out, _ = run([verb, "set", "activeTab", "nope"],
                         self.env)
        self.assertEqual(rc, 2)
        rc, out, _ = run([verb, "set", "nosuchkey", "x"], self.env)
        self.assertEqual(rc, 2)


class TestDocs(unittest.TestCase):
    def test_whitelist_lists_and_reads_the_shipped_docs(self):
        verb = os.path.join(BIN, "cli-docs")
        rc, out, _ = run([verb, "list"], base_env())
        self.assertEqual(rc, 0, out)
        names = [d["name"] for d in json.loads(out)["docs"]]
        self.assertEqual(names, ["README.md", "BUILD.md"])
        rc, out, _ = run([verb, "read", "README.md"], base_env())
        self.assertEqual(rc, 0)
        self.assertIn("somacomarchy.cli", out)
        rc, out, _ = run([verb, "read", "/etc/passwd"], base_env())
        self.assertEqual(rc, 2)


class TestUpdateCheck(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="cli-panel-update-")
        self.repo = os.path.join(self.tmp, "repo")
        self.state = os.path.join(self.tmp, "state")
        self.plugins = os.path.join(self.tmp, "plugins")
        os.makedirs(self.repo)
        os.makedirs(self.plugins)
        run(["git", "init", "--quiet", self.repo], base_env())
        run(["git", "-C", self.repo, "config", "user.email",
             "t@t"], base_env())
        run(["git", "-C", self.repo, "config", "user.name", "t"],
            base_env())

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def set_repo_version(self, version):
        with open(os.path.join(self.repo, "manifest.json"),
                  "w") as fh:
            json.dump({"id": "somacomarchy.cli",
                       "version": version}, fh)
        run(["git", "-C", self.repo, "add", "-A"], base_env())
        run(["git", "-C", self.repo, "commit", "--quiet", "-m",
             "v%s" % version], base_env())

    def raw_file(self, version):
        path = os.path.join(self.tmp, "raw-%s.json" % version)
        with open(path, "w") as fh:
            json.dump({"id": "somacomarchy.cli",
                       "version": version}, fh)
        return "file://" + path

    def check(self, repo=None, raw=None):
        env = base_env({
            "CLI_PANEL_STATE_DIR": self.state,
            "CLI_PANEL_PLUGINS_DIR": self.plugins,
            "CLI_PANEL_REPO_URL": repo or self.repo,
            "CLI_PANEL_UPDATE_RAW_URL":
                raw or ("file://" + os.path.join(
                    self.repo, "manifest.json")),
        })
        rc, out, err = run([os.path.join(BIN, "cli-update-check")],
                           env)
        self.assertEqual(rc, 0, out + err)
        return json.loads(out)

    def test_available_current_ahead_unknown(self):
        self.set_repo_version("0.3.0")
        self.assertEqual(self.check()["state"], "available")
        self.set_repo_version("0.2.9")
        self.assertEqual(self.check()["state"], "current")
        self.set_repo_version("0.0.9")
        out = self.check()
        self.assertEqual(out["state"], "ahead")
        self.assertFalse(out["plugin"]["updateAvailable"])
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw="file:///nonexistent/manifest.json")
        self.assertEqual(out["state"], "unknown")
        self.assertTrue(out["plugin"]["reason"])

    def test_stale_fetch_fresh_clone_grades_available(self):
        # The founder's device case (2026-12-02): the fetch
        # lags behind a fresh push; the clone fetched in the
        # same run reads the new release and grades.
        self.set_repo_version("0.3.0")
        out = self.check(raw=self.raw_file("0.1.0"))
        self.assertEqual(out["state"], "available")
        self.assertTrue(out["plugin"]["updateAvailable"])
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        self.assertEqual(
            out["components"][0]["upstream"]["source"], "clone")
        reason = out["plugin"]["reason"]
        self.assertIn("0.1.0", reason)
        self.assertIn("0.3.0", reason)
        self.assertIn("never a veto", reason)

    def test_inflated_fetch_cannot_outgrade_clone(self):
        self.set_repo_version("0.3.0")
        out = self.check(raw=self.raw_file("9.9.9"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        self.assertIn("9.9.9", out["plugin"]["reason"])

    def test_clone_failure_grades_from_fetch_failure_stated(self):
        out = self.check(repo=os.path.join(self.tmp, "nope"),
                         raw=self.raw_file("0.3.0"))
        self.assertEqual(out["state"], "available")
        self.assertEqual(out["plugin"]["latest"], "0.3.0")
        upstream = out["components"][0]["upstream"]
        self.assertEqual(upstream["source"], "manifest")
        self.assertEqual(upstream["graded"], "fallback")
        self.assertIn("clone", out["plugin"]["reason"])


class TestShippedFleetData(unittest.TestCase):
    """v0.1.1: bin/fleet.json is a refresh of the fleet index
    (SoMaCoSF/somacomarchy-plugins), not a hand-kept staging
    copy — it lists the CLI itself among the fleet. v0.2.1
    refreshes it again: 11 entries, the container among
    them (its absence from the TUI's fleet view on the
    founder's box was defect D3). v0.2.9 refreshes it
    again: 12 entries, the widgets board among them (its
    absence refused `install widgets` as unknown on a
    fresh box — the pins below are the sync moment's
    values and move when the snapshot is re-synced)."""

    def shipped(self):
        with open(os.path.join(BIN, "fleet.json")) as fh:
            return json.load(fh)

    def test_shipped_fleet_data_lists_the_cli_itself(self):
        fleet = self.shipped()
        self.assertEqual(len(fleet), 12)
        own = [e for e in fleet if e.get("id") == "somacomarchy.cli"]
        self.assertEqual(len(own), 1)
        self.assertEqual(own[0]["repo"],
                         "https://github.com/SoMaCoSF/omarchy-cli")
        self.assertEqual(
            own[0]["install"],
            "omarchy plugin add "
            "https://github.com/SoMaCoSF/omarchy-cli --enable")
        # refreshed rows, not the stale staging copy: the index
        # versions the 0.1.0 staging file was behind on, and
        # the container row the 0.2.0 snapshot lacked entirely
        versions = {e["id"]: e.get("version") for e in fleet}
        self.assertEqual(versions["somacomarchy.conversation"],
                         "0.4.8")
        self.assertEqual(versions["somacomarchy.preflight"],
                         "0.4.5")
        self.assertEqual(versions["somacomarchy.container"],
                         "0.5.3")
        self.assertEqual(versions["somacomarchy.widgets"],
                         "0.1.1")
        container = [e for e in fleet
                     if e.get("id") == "somacomarchy.container"]
        self.assertEqual(
            container[0]["install"],
            "omarchy plugin add "
            "https://github.com/SoMaCoSF/omarchy-container "
            "--enable")

    def test_the_command_loads_its_own_row_from_the_tree(self):
        import importlib.util
        from importlib.machinery import SourceFileLoader
        env = base_env()
        env.pop("SOMACOMARCHY_FLEET_JSON", None)
        with tempfile.TemporaryDirectory() as home:
            env["HOME"] = home
            env["SOMACOMARCHY_INDEX_REPO_URL"] = os.path.join(
                home, "no-such-index-repo")
            old = dict(os.environ)
            os.environ.pop("SOMACOMARCHY_FLEET_JSON", None)
            try:
                loader = SourceFileLoader("somacomarchy_cmd",
                                          COMMAND)
                spec = importlib.util.spec_from_loader(
                    loader.name, loader)
                mod = importlib.util.module_from_spec(spec)
                loader.exec_module(mod)
                fleet, src = mod.load_fleet()
            finally:
                os.environ.clear()
                os.environ.update(old)
            self.assertEqual(src, os.path.join(BIN, "fleet.json"))
            entry = mod.fleet_entry("somacomarchy.cli")
            self.assertIsNotNone(entry)
            self.assertEqual(entry["repo"],
                             "https://github.com/SoMaCoSF/omarchy-cli")
            # and `list` runs against that same shipped data
            rc, out, err = run([sys.executable, COMMAND, "list"],
                               env)
            self.assertEqual(rc, 0, out + err)
            self.assertIn("fleet data: %s"
                          % os.path.join(BIN, "fleet.json"), out)


if __name__ == "__main__":
    unittest.main()
