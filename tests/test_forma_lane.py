#!/usr/bin/env python3
# Ghost Catalog: SOM-DOC-11051 | somacomarchy.cli | SoMaCoSF
"""Forma lane tests (v0.2.8 — the founder's sixth catch,
2026-12-03 ~03:32 PT: "the cli needs to launch
somacomarchy forma --blender or --geometry").

Against a stub forma tree (its four verbs log argv to
$STUB_LOG and print canned contract envelopes) in a fake
HOME:

  geometry, cold state   engine + bridge missing -> the act
                         runs forma-install, then
                         forma-kernel-install, then
                         forma-run eval --kernel, in that
                         order, and prints both lanes +
                         the agreement verdict
  geometry, warm state   both products present -> no
                         install verb runs
  geometry, no argument  the newest run's script is the
                         fallback (forma-run is handed
                         --script-file with it)
  geometry, no script    nothing anywhere -> refused,
                         naming it, exit 1
  geometry --json        exactly one object; the kernel
                         block rides in it
  blender, script        forma-blender runs; forma's
                         receipt line, the ASSEMBLED line,
                         and the PNG path print
  blender, no argument   the newest run's GLB assembles
  blender, --out         the stated path reaches the verb
                         and the printed PNG line
  blender missing        PATH without blender -> refusal
                         naming exactly that, BEFORE any
                         install chain (the engine is
                         missing too, and no install runs)
  agent gate             an agent actor without
                         --human-present refuses (exit 3);
                         with it, the lane runs
  dry-run                the plan prints; no verb runs
  bare `forma`           usage, exit 2
  full id                somacomarchy.forma --geometry
                         resolves through the same table

Run: python3 tests/test_forma_lane.py   (exit 0 = green)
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


STUB_HEAD = """#!/usr/bin/env python3
import json, os, sys
LOG = os.environ.get("STUB_LOG")
if LOG:
    with open(LOG, "a") as fh:
        fh.write(os.path.basename(sys.argv[0]) + " " +
                 " ".join(sys.argv[1:]) + "\\n")
STATE = os.environ["FORMA_STATE_DIR"]
"""

FORMA_INSTALL = STUB_HEAD + """
os.makedirs(os.path.join(STATE, "bin"), exist_ok=True)
p = os.path.join(STATE, "bin", "forma")
with open(p, "w") as fh:
    fh.write("#!/bin/sh\\n")
os.chmod(p, 0o755)
print(json.dumps({"ok": True, "pin": "ead121e73d28bb0b7f",
                  "version": "forma 0.4.0"}))
"""

KERNEL_INSTALL = STUB_HEAD + """
os.makedirs(os.path.join(STATE, "bin"), exist_ok=True)
p = os.path.join(STATE, "bin", "forma-og-bridge")
with open(p, "w") as fh:
    fh.write("#!/bin/sh\\n")
os.chmod(p, 0o755)
print(json.dumps({"ok": True, "pin": "61c05b12790a534dbb",
                  "crateVersion": "3.0.1"}))
"""

FORMA_RUN = STUB_HEAD + """
args = sys.argv[1:]
script_text = ""
if "--script" in args:
    script_text = args[args.index("--script") + 1]
if "--script-file" in args:
    with open(args[args.index("--script-file") + 1]) as fh:
        script_text = fh.read()
runs = os.path.join(STATE, "runs")
os.makedirs(runs, exist_ok=True)
stamp = "20260101-000000-%d" % os.getpid()
script_path = os.path.join(runs, stamp + "-eval.forma")
with open(script_path, "w") as fh:
    fh.write(script_text)
glb = os.path.join(runs, stamp + ".glb")
with open(glb, "wb") as fh:
    fh.write(b"FAKE-GLB\\n")
env = {"ok": True, "subcommand": "eval", "exit": 0, "ms": 17,
       "script": script_path, "stdout": "{}", "stderr": "",
       "outputs": [{"kind": "glb", "path": glb, "bytes": 9}]}
if "--kernel" in args:
    env["kernel"] = {
        "status": "compared",
        "forma": {"volume": 1.0, "watertight": True,
                  "verts": 8, "faces": 6},
        "kernel_lane": {"volume": 1.0, "valid": True,
                        "closed": True, "verts": 8, "faces": 6,
                        "pin": "61c05b12790a534dbb3c7a8a94fd4f9d98ffac07"},
        "delta": {"volume": 0.0, "bbox_max_abs": 0.0},
        "verdict": "PASS"}
receipt = os.path.join(runs, stamp + ".receipt.json")
with open(receipt, "w") as fh:
    json.dump(env, fh)
env["receipt"] = receipt
print(json.dumps(env))
"""

FORMA_BLENDER = STUB_HEAD + """
args = sys.argv[1:]
runs = os.path.join(STATE, "runs")
os.makedirs(runs, exist_ok=True)
glb = None
if "--script" in args or "--script-file" in args:
    stamp = "20260102-000000-%d" % os.getpid()
    glb = os.path.join(runs, stamp + ".glb")
    with open(glb, "wb") as fh:
        fh.write(b"FAKE-GLB\\n")
    with open(os.path.join(runs, stamp + ".receipt.json"),
              "w") as fh:
        json.dump({"ok": True}, fh)
elif "--glb" in args:
    glb = args[args.index("--glb") + 1]
else:
    names = [n for n in os.listdir(runs)
             if n.endswith(".glb")
             and not n.endswith(".kernel.glb")]
    if names:
        glb = max((os.path.join(runs, n) for n in names),
                  key=lambda p: os.path.getmtime(p))
if glb is None:
    print(json.dumps({"ok": False, "error":
                      "no GLB to assemble"}))
    sys.exit(0)
out = None
if "--out" in args:
    out = args[args.index("--out") + 1]
if out is None:
    out = glb[:-4] + ".png"
with open(out, "wb") as fh:
    fh.write(b"FAKE-PNG\\n")
stamp = os.path.basename(glb)[:-4]
receipt = os.path.join(runs, stamp + ".receipt.json")
print(json.dumps({
    "ok": True, "glb": glb, "png": out,
    "assembled": "ASSEMBLED glb=%s meshes=1 verts=8 faces=6 png=%s"
                 % (glb, out),
    "meshes": 1, "verts": 8, "faces": 6,
    "formaReceipt": receipt if os.path.isfile(receipt) else None,
    "forma": {"volume": 1.0, "watertight": True,
              "verts": 8, "faces": 6}}))
"""

BOX = "part = box(2, 1, 0.5)"


class World:
    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.home = os.path.join(root, "home")
        self.toolbin = os.path.join(root, "toolbin")
        plugins = os.path.join(self.home, ".config", "omarchy",
                               "plugins")
        self.forma_tree = os.path.join(plugins, "somacomarchy.forma")
        self.state_home = os.path.join(self.home, "state")
        self.forma_state = os.path.join(self.state_home,
                                        "omarchy", "forma")
        self.stub_log = os.path.join(root, "stub.log")
        write(os.path.join(self.forma_tree, "manifest.json"),
              json.dumps({"id": "somacomarchy.forma",
                          "name": "Forma", "version": "0.4.1"}),
              mode=0o644)
        for verb, body in (("forma-install", FORMA_INSTALL),
                           ("forma-kernel-install", KERNEL_INSTALL),
                           ("forma-run", FORMA_RUN),
                           ("forma-blender", FORMA_BLENDER)):
            write(os.path.join(self.forma_tree, "bin", verb), body)
        write(os.path.join(self.toolbin, "blender"),
              "#!/bin/sh\nexit 0\n")
        self.env = {
            "HOME": self.home,
            "XDG_STATE_HOME": self.state_home,
            "FORMA_STATE_DIR": self.forma_state,
            "STUB_LOG": self.stub_log,
            "PATH": self.toolbin + os.pathsep + "/usr/bin:/bin",
        }

    def run(self, *args, env_extra=None, path=None):
        env = dict(self.env)
        if path is not None:
            env["PATH"] = path
        if env_extra:
            env.update(env_extra)
        return subprocess.run([sys.executable, CLI] + list(args),
                              capture_output=True, text=True,
                              env=env, timeout=120)

    def log(self):
        if not os.path.isfile(self.stub_log):
            return ""
        with open(self.stub_log) as fh:
            return fh.read()

    def product(self, name):
        p = os.path.join(self.forma_state, "bin", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        write(p, "#!/bin/sh\n")

    def plant_script(self, name="20260101-000000-1.forma",
                     text=BOX + "\n"):
        p = os.path.join(self.forma_state, "runs", name)
        write(p, text, mode=0o644)
        return p

    def plant_glb(self, name="20260101-000000-1.glb"):
        p = os.path.join(self.forma_state, "runs", name)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as fh:
            fh.write(b"FAKE-GLB\n")
        return p

    def cleanup(self):
        self.tmp.cleanup()


def test_geometry_cold_installs_in_order():
    w = World()
    try:
        proc = w.run("forma", "--geometry", BOX)
        out = proc.stdout
        check("geometry cold: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        log = w.log()
        order = [log.find("forma-install"), log.find("forma-kernel-install"),
                 log.find("forma-run")]
        check("geometry cold: install, bridge, run — in order",
              -1 < order[0] < order[1] < order[2], log)
        check("geometry cold: the installs are stated, not silent",
              "is not installed — running forma-install" in out, out)
        check("geometry cold: both lanes + agreement print",
              "forma lane:" in out and "geometry lane:" in out
              and "agreement:" in out and "PASS" in out, out)
        check("geometry cold: the run receipt is named",
              "receipt:" in out, out)
    finally:
        w.cleanup()


def test_geometry_warm_no_installs():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        proc = w.run("forma", "--geometry", BOX)
        check("geometry warm: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        log = w.log()
        check("geometry warm: no install verb ran",
              "forma-install" not in log
              and "forma-kernel-install" not in log, log)
        check("geometry warm: forma-run ran with --kernel",
              "forma-run eval --kernel" in log, log)
    finally:
        w.cleanup()


def test_geometry_fallback_newest_script():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        planted = w.plant_script()
        proc = w.run("forma", "--geometry")
        check("geometry fallback: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        check("geometry fallback: newest run's script handed over",
              ("--script-file " + planted) in w.log(), w.log())
        check("geometry fallback: the source is stated",
              "newest run's script" in proc.stdout, proc.stdout)
    finally:
        w.cleanup()


def test_geometry_no_script_anywhere():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        proc = w.run("forma", "--geometry")
        check("geometry no script: exit 1", proc.returncode == 1,
              proc.stdout)
        check("geometry no script: named",
              "no script given" in proc.stdout, proc.stdout)
        check("geometry no script: forma-run never ran",
              "forma-run" not in w.log(), w.log())
    finally:
        w.cleanup()


def test_geometry_json():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        proc = w.run("--json", "forma", "--geometry", BOX)
        obj = json.loads(proc.stdout)
        check("geometry --json: one object, action forma",
              obj.get("action") == "forma", proc.stdout)
        check("geometry --json: kernel block rides",
              (obj.get("geometry") or {}).get("verdict") == "PASS",
              proc.stdout)
        check("geometry --json: exit field 0", obj.get("exit") == 0,
              proc.stdout)
    finally:
        w.cleanup()


def test_blender_script_end_to_end():
    w = World()
    try:
        w.product("forma")
        proc = w.run("forma", "--blender", BOX)
        out = proc.stdout
        check("blender script: exit 0", proc.returncode == 0,
              out + proc.stderr)
        check("blender script: forma receipt line prints",
              "forma receipt:" in out and "volume 1" in out, out)
        check("blender script: ASSEMBLED line prints",
              "blender: ASSEMBLED" in out, out)
        check("blender script: PNG path prints",
              "png:" in out and ".png" in out, out)
        check("blender script: forma-blender verb ran",
              "forma-blender" in w.log(), w.log())
    finally:
        w.cleanup()


def test_blender_newest_glb():
    w = World()
    try:
        w.plant_glb()
        proc = w.run("forma", "--blender")
        check("blender newest: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        check("blender newest: ASSEMBLED prints",
              "ASSEMBLED" in proc.stdout, proc.stdout)
        check("blender newest: no fresh eval was forced",
              "--script" not in w.log(), w.log())
    finally:
        w.cleanup()


def test_blender_out_flag():
    w = World()
    try:
        w.product("forma")
        chosen = os.path.join(w.tmp.name, "chosen.png")
        proc = w.run("forma", "--blender", BOX, "--out", chosen)
        check("blender --out: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        check("blender --out: the path reaches the verb",
              ("--out " + chosen) in w.log(), w.log())
        check("blender --out: the printed PNG is the chosen path",
              ("png: " + chosen) in proc.stdout, proc.stdout)
    finally:
        w.cleanup()


def test_blender_missing_refuses_first():
    w = World()
    try:
        # No blender on PATH and no engine installed: the
        # refusal names Blender and no install chain runs.
        proc = w.run("forma", "--blender", BOX,
                     path="/usr/bin:/bin")
        check("blender missing: exit 1", proc.returncode == 1,
              proc.stdout + proc.stderr)
        check("blender missing: named exactly",
              "blender not found on PATH" in proc.stdout,
              proc.stdout)
        check("blender missing: no install ran before the refusal",
              w.log() == "", w.log())
    finally:
        w.cleanup()


def test_agent_gate():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        proc = w.run("--actor", "agent:test", "forma",
                     "--geometry", BOX)
        check("agent gate: refused exit 3", proc.returncode == 3,
              proc.stdout + proc.stderr)
        check("agent gate: refusal stated",
              "REFUSED" in proc.stdout, proc.stdout)
        proc = w.run("--actor", "agent:test", "--human-present",
                     "forma", "--geometry", BOX)
        check("agent gate: human presence runs it",
              proc.returncode == 0, proc.stdout + proc.stderr)
    finally:
        w.cleanup()


def test_dry_run():
    w = World()
    try:
        proc = w.run("--dry-run", "forma", "--geometry", BOX)
        check("dry-run: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        check("dry-run: plan printed", "[dry-run]" in proc.stdout,
              proc.stdout)
        check("dry-run: no verb ran", w.log() == "", w.log())
    finally:
        w.cleanup()


def test_bare_forma_is_usage():
    w = World()
    try:
        proc = w.run("forma")
        check("bare forma: exit 2", proc.returncode == 2,
              proc.stdout + proc.stderr)
        check("bare forma: the two lanes are the usage",
              "--geometry" in proc.stderr
              and "--blender" in proc.stderr, proc.stderr)
    finally:
        w.cleanup()


def test_full_id_resolves():
    w = World()
    try:
        w.product("forma")
        w.product("forma-og-bridge")
        proc = w.run("somacomarchy.forma", "--geometry", BOX)
        check("full id: exit 0", proc.returncode == 0,
              proc.stdout + proc.stderr)
        check("full id: the lane ran", "PASS" in proc.stdout,
              proc.stdout)
    finally:
        w.cleanup()


def main():
    tests = [v for k, v in sorted(globals().items())
             if k.startswith("test_")]
    for t in tests:
        t()
    print("\n%d passed, %d failed" % (len(PASS), len(FAIL)))
    if FAIL:
        print("failed: %s" % ", ".join(FAIL))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
