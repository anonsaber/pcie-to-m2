#!/usr/bin/env python3
"""Local headless verification runner for EasyEDA Pro (.eprj3) using lceda-pro + Xvfb.

Always cleans up its headless session (`session close --destroy`) and temporary
Xvfb display in a `finally` block so no renderer process leaks.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJ_EPRJ3 = ROOT / "PCIe_to_M2" / "PCIe_to_M2.eprj3"


class LcedaRunner:
    def __init__(self, display: str = ":97") -> None:
        self.display = display
        self.xvfb_proc: subprocess.Popen | None = None
        self.session_id: str | None = None
        self._prev_sigterm = None
        self._prev_sigint = None

    def _cleanup(self) -> None:
        if self.session_id:
            try:
                self._cli("session", "close", "--session", self.session_id, "--destroy", timeout=30)
            except Exception:
                pass
            self.session_id = None
        if self.xvfb_proc is not None:
            try:
                self._cli("stop", timeout=15)
            except Exception:
                pass
            self.xvfb_proc.terminate()
            try:
                self.xvfb_proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.xvfb_proc.kill()
            self.xvfb_proc = None

    def _handle_signal(self, signum: int, _frame: object) -> None:
        self._cleanup()
        raise SystemExit(128 + signum)

    def __enter__(self) -> "LcedaRunner":
        if shutil.which("lceda-pro") is None:
            raise RuntimeError("NOT_AVAILABLE: lceda-pro not found in PATH")
        self._prev_sigterm = signal.signal(signal.SIGTERM, self._handle_signal)
        self._prev_sigint = signal.signal(signal.SIGINT, self._handle_signal)
        if not os.environ.get("DISPLAY"):
            if shutil.which("Xvfb") is None:
                raise RuntimeError("NOT_AVAILABLE: no DISPLAY and Xvfb not installed")
            self.xvfb_proc = subprocess.Popen(
                ["Xvfb", self.display, "-screen", "0", "1920x1080x24"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(1.0)
        return self

    def __exit__(self, *_: object) -> None:
        self._cleanup()
        if self._prev_sigterm is not None:
            signal.signal(signal.SIGTERM, self._prev_sigterm)
        if self._prev_sigint is not None:
            signal.signal(signal.SIGINT, self._prev_sigint)

    def _env(self) -> dict[str, str]:
        env = os.environ.copy()
        if not env.get("DISPLAY"):
            env["DISPLAY"] = self.display
        return env

    def _cli(self, *args: str, timeout: int = 120) -> dict:
        proc = subprocess.run(
            ["lceda-pro", *args],
            env=self._env(),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        for line in proc.stdout.splitlines():
            line = line.strip()
            if line.startswith("{"):
                return json.loads(line)
        raise RuntimeError(f"lceda-pro {' '.join(args)} returned no JSON (rc={proc.returncode})")

    def open_headless(self, eprj3_path: Path) -> str:
        res = self._cli("open", "--headless", "true", "--path", str(eprj3_path), timeout=90)
        if not res.get("ok"):
            raise RuntimeError(f"open failed: {res}")
        self.session_id = res["value"]["sessionId"]
        return self.session_id

    def invoke(self, js_code: str, args: dict | None = None, timeout: int = 180) -> dict:
        assert self.session_id
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as tf:
            tf.write(js_code)
            tf_path = tf.name
        try:
            cmd = ["invoke", "--session", self.session_id, "--code-file", tf_path, "--timeout", str(timeout * 1000)]
            if args is not None:
                cmd.extend(["--args", json.dumps(args)])
            res = self._cli(*cmd, timeout=timeout + 15)
            if not res.get("ok"):
                raise RuntimeError(f"invoke failed: {res}")
            return res["value"]
        finally:
            Path(tf_path).unlink(missing_ok=True)


VERIFY_JS = r"""
await eda.dmt_Project.waitForReady();
let schs, pcbs;
for (let i = 0; i < 60; i++) {
  schs = await eda.dmt_Schematic.getAllSchematicsInfo();
  pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
  if (schs?.length && pcbs?.length) break;
  await new Promise(r => setTimeout(r, 500));
}
if (!schs?.length || !pcbs?.length) throw new Error('Timed out waiting for schematic/PCB info');

await eda.dmt_EditorControl.openDocument(schs[0].page[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(schs[0].page[0].uuid);
const consistent = await eda.sch_Document.waitForAllDocsConsistent();
if (consistent && consistent.ok === false) throw new Error('SCH docs not consistent: ' + JSON.stringify(consistent));
const schDrc = await eda.sch_Drc.check(true, false, true);
const schErrors = (schDrc || []).filter(x => x.type !== 'warn' && x.type !== 'info');
const schWarns = (schDrc || []).filter(x => x.type === 'warn');

await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
await eda.dmt_EditorControl.waitForDocumentReady(pcbs[0].uuid);
const pcbDrc = await eda.pcb_Drc.check(true, false, true);
const pcbGroups = (pcbDrc || []).map(g => ({
  group: g.name,
  subs: (g.list || []).map(s => ({ name: s.name, count: (s.list || []).length }))
}));
return {
  schErrors: schErrors.length,
  schWarns: schWarns.length,
  pcbGroups
};
"""


def main() -> int:
    if not PROJ_EPRJ3.exists():
        print(f"FAIL: missing {PROJ_EPRJ3}", file=sys.stderr)
        return 2
    try:
        with LcedaRunner() as runner:
            runner.open_headless(PROJ_EPRJ3)
            res = runner.invoke(VERIFY_JS, timeout=180)
    except RuntimeError as exc:
        print(f"SKIPPED / ERROR: {exc}", file=sys.stderr)
        return 2

    print(json.dumps(res, indent=2))
    # Fail on any SCH error or any PCB DRC error (including Netlist Error — never filter/suppress)
    if res["schErrors"] > 0:
        print(f"FAIL: {res['schErrors']} schematic DRC errors")
        return 1
    nonempty_groups = [
        g for g in res.get("pcbGroups", [])
        if any(s.get("count", 0) > 0 for s in g.get("subs", []))
    ]
    if nonempty_groups:
        print(f"FAIL: PCB DRC errors: {nonempty_groups}")
        return 1
    print("lceda_verify: PASS (0 SCH errors, 0 PCB DRC errors)")
    return 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.parse_args()
    raise SystemExit(main())
