#!/usr/bin/env python3
"""Local headless verification runner for EasyEDA Pro (.eprj3) using lceda-pro + Xvfb.

Always cleans up its headless session (`session close --destroy`) and temporary
Xvfb display in a `finally` block so no renderer process leaks.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit_gerber_drills import audit_gerber_zip_bytes

ROOT = Path(__file__).resolve().parents[1]
NATIVE_EPRJ3 = ROOT / "PCIe_to_M2_native" / "PCIe M2 Native Redraw Experiment.eprj3"
LEGACY_EPRJ3 = ROOT / "unsupport-legacy" / "PCIe_to_M2_readonly_baseline" / "PCIe_to_M2.eprj3"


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
        self.cli = shutil.which("lceda-pro")
        if self.cli is None and sys.platform == "darwin":
            app_cli = Path("/Applications/嘉立创EDA(专业版).app/Contents/MacOS/LCEDA-Pro")
            if app_cli.is_file() and os.access(app_cli, os.X_OK):
                self.cli = str(app_cli)
        if self.cli is None:
            raise RuntimeError("NOT_AVAILABLE: lceda-pro not found in PATH")
        self._prev_sigterm = signal.signal(signal.SIGTERM, self._handle_signal)
        self._prev_sigint = signal.signal(signal.SIGINT, self._handle_signal)
        if sys.platform != "darwin" and not os.environ.get("DISPLAY"):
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
        if sys.platform != "darwin" and not env.get("DISPLAY"):
            env["DISPLAY"] = self.display
        return env

    def _cli(self, *args: str, timeout: int = 120) -> dict:
        proc = subprocess.run(
            [self.cli, *args],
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
// The CLI session can exist before the project message bus is initialized.
// waitForReady returns false immediately while that bus is unavailable.
let state;
for (let i = 0; i < 60; i++) {
  state = await eda.dmt_Project.getReadyState();
  if (state === 'ready') break;
  if (state === 'failed') throw new Error('Project loading failed');
  await new Promise(r => setTimeout(r, 1000));
}
if (state !== 'ready' || !(await eda.dmt_Project.waitForReady()))
  throw new Error('Project did not become ready: ' + state);
let schs, pcbs;
for (let i = 0; i < 60; i++) {
  schs = await eda.dmt_Schematic.getAllSchematicsInfo();
  pcbs = await eda.dmt_Pcb.getAllPcbsInfo();
  if (schs?.length && pcbs?.length) break;
  await new Promise(r => setTimeout(r, 500));
}
if (!schs?.length || !pcbs?.length) throw new Error('Timed out waiting for schematic/PCB info');

const schTab = await eda.dmt_EditorControl.openDocument(schs[0].page[0].uuid);
if (!schTab || !(await eda.dmt_EditorControl.waitForDocumentReady(schTab)))
  throw new Error('Schematic document did not become ready');
const consistent = await eda.sch_Document.waitForAllDocsConsistent();
if (!consistent || consistent.ok !== true) throw new Error('SCH docs not consistent: ' + JSON.stringify(consistent));
const schDrc = await eda.sch_Drc.check(true, false, true);
if (!Array.isArray(schDrc)) throw new Error('Invalid schematic DRC result');
const schErrors = schDrc.filter(x => x.type !== 'warn' && x.type !== 'info');
const schWarns = schDrc.filter(x => x.type === 'warn');

const pcbTab = await eda.dmt_EditorControl.openDocument(pcbs[0].uuid);
if (!pcbTab || !(await eda.dmt_EditorControl.waitForDocumentReady(pcbTab)))
  throw new Error('PCB document did not become ready');
const pcbDrc = await eda.pcb_Drc.checkDetailed({includeGroups: true});
if (!pcbDrc || !Array.isArray(pcbDrc.violations) || typeof pcbDrc.failedItems !== 'number')
  throw new Error('Invalid PCB DRC result');

let gerberBase64 = null;
let gerberFileName = null;
const EXPORT_GERBER = __EXPORT_GERBER__;
if (EXPORT_GERBER) {
  const gerberFile = await eda.pcb_ManufactureData.getGerberFile(
    'PCIe_to_M2_native_Gerber',
    false,
    'mm',
    { integerNumber: 4, decimalNumber: 5 },
    undefined, undefined, __GERBER_OBJECTS__
  );
  if (!gerberFile) throw new Error('eda.pcb_ManufactureData.getGerberFile returned empty');
  const ab = await gerberFile.arrayBuffer();
  const bytes = new Uint8Array(ab);
  let binary = '';
  const chunk = 0x8000;
  for (let i = 0; i < bytes.length; i += chunk) {
    binary += String.fromCharCode.apply(null, bytes.subarray(i, i + chunk));
  }
  gerberBase64 = btoa(binary);
  gerberFileName = gerberFile.name || 'PCIe_to_M2_native_Gerber.zip';
}
return {
  schErrors: schErrors.length,
  schWarns: schWarns.length,
  schViolations: schDrc,
  pcbDrc,
  gerberFileName,
  gerberBase64
};
"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--legacy",
        action="store_true",
        help="Verify unmaintained legacy baseline (unsupport-legacy/) instead of default PCIe_to_M2_native/",
    )
    parser.add_argument(
        "--check-drills",
        action="store_true",
        help="Export Gerber/Excellon ZIP via lceda-pro and audit J2 NPTH locating holes + H3/H4/H5",
    )
    parser.add_argument(
        "--minimal-silk",
        action="store_true",
        help="Export the native board marks without library silkscreen outlines (requires --export-gerber)",
    )
    parser.add_argument(
        "--export-gerber",
        type=Path,
        help="Optional output path to save the exported Gerber ZIP",
    )
    args = parser.parse_args(argv)

    proj_eprj3 = LEGACY_EPRJ3 if args.legacy else NATIVE_EPRJ3
    if not proj_eprj3.exists():
        print(f"FAIL: missing {proj_eprj3}", file=sys.stderr)
        return 2

    need_gerber = bool(args.check_drills or args.export_gerber)
    if args.minimal_silk and (args.legacy or not args.export_gerber):
        parser.error("--minimal-silk requires a native --export-gerber path")
    # Keep every EasyEDA Pro 4.1.128 object category except ComponentSilkscreen.
    # Board-level POLY marks remain in the Line category.
    objects = [
        "Pad", "Via", "Track", "Text", "Image", "Dimension", "BoardOutline",
        "BoardCutout", "CopperFilled", "SolidRegion", "FPCStiffener", "Line",
        "PlaneZone", "ComponentProperty", "TearDrop",
    ]
    js_code = VERIFY_JS.replace("__EXPORT_GERBER__", "true" if need_gerber else "false")
    js_code = js_code.replace("__GERBER_OBJECTS__", json.dumps(objects) if args.minimal_silk else "undefined")
    try:
        with LcedaRunner() as runner:
            runner.open_headless(proj_eprj3)
            res = runner.invoke(
                js_code,
                timeout=180,
            )
    except RuntimeError as exc:
        print(f"SKIPPED / ERROR: {exc}", file=sys.stderr)
        return 2

    gerber_b64 = res.pop("gerberBase64", None)
    gerber_name = res.pop("gerberFileName", None)
    print(json.dumps(res, indent=2))

    # Fail on any SCH error or any PCB DRC error (including Netlist Error — never filter/suppress)
    if res["schErrors"] > 0:
        print(f"FAIL: {res['schErrors']} schematic DRC errors")
        return 1
    pcb = res["pcbDrc"]
    if pcb.get("state") != "passed" or pcb.get("failedItems") != 0 or pcb.get("totalCount") != 0:
        print(f"FAIL: PCB DRC did not pass completely: {pcb}")
        return 1
    if res["schWarns"]:
        print(f"NOT_PASS: {res['schWarns']} schematic DRC warnings require review; PCB DRC complete with 0 violations")
        return 1

    if need_gerber:
        if not gerber_b64:
            print("FAIL: Gerber export requested but no Gerber data returned", file=sys.stderr)
            return 1
        gerber_bytes = base64.b64decode(gerber_b64)
        if args.export_gerber is not None:
            args.export_gerber.parent.mkdir(parents=True, exist_ok=True)
            args.export_gerber.write_bytes(gerber_bytes)
            print(f"Saved exported Gerber ZIP ({len(gerber_bytes)} bytes) to {args.export_gerber}")
        if args.check_drills:
            ok, drill_lines = audit_gerber_zip_bytes(
                gerber_bytes,
                label=str(args.export_gerber or gerber_name or "lceda-pro export"),
            )
            print("\n" + "\n".join(drill_lines))
            if not ok:
                return 1

    print(
        "lceda_verify: PASS (0 SCH violations, PCB DRC complete with 0 violations"
        + (", Gerber/Excellon drills PASS" if args.check_drills else "")
        + ")"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
