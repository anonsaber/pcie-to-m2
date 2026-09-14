#!/usr/bin/env python3
"""Export-readiness check: schematic/PCB footprint reference parity + library resolution.

Pure-Python (stdlib only) text parser -- no KiCad Python or kicad-cli required.
Detects the failure mode where a schematic symbol's Footprint property points at a
KiCad stock library (resolvable locally, but not in the EasyEDA Pro import env),
causing that footprint to be dropped on export/convert (the J1 incident, whose
import report identified the affected object by Channel ID $1I2).

J1 footprint semantics (Production:PCIe_x8_mech_x4_active_edge_candidate):
  - x8-length mechanical edge notch (mechanical shape is x8);
  - x4 active: front 4 positions carry copper (electrical contacts, PCIe x4);
  - x4 dummy: rear 4 positions have NO copper/no metal (pure mechanical
    alignment so the card fits an x8 slot; audited by audit_j1_dummy_no_copper.py);
  - the stock KiCad Connector_PCBEdge:BUS_PCIexpress_x4 is only the SOURCE of the
    pads (per its description), NOT an equivalent substitute.
So J1 is flagged with a critical note: replacing/losing it on export is a
mechanical-level error, not just a missing attribute.
"""

import argparse
import re
import sys
from pathlib import Path

# Project-local libraries registered in fp-lib-table resolve to real files we ship.
# Anything else (stock KiCad libs like Connector_PCBEdge:, Resistor_SMD:, etc.) is an
# export risk: resolvable on this machine but typically NOT in the EasyEDA Pro env.
NON_PROJECT_RISK_NOTE = "stock KiCad / non-project library"

# Critical custom footprints: losing/replacing them on export is a MECHANICAL error,
# not just a missing attribute. J1 is an x8-length edge-notch shape with x4 active
# copper contacts (front) + x4 dummy positions with NO copper (rear, pure mechanical
# alignment so the card fits an x8 slot). The active x4 pad geometry is copied from
# KiCad Connector_PCBEdge:BUS_PCIexpress_x4 (allowed), but NEITHER the stock x4
# (loses the x8 mechanical outline) NOR the stock x8 (BUS_PCIexpress_x8: dummy area
# would gain copper) is an equivalent substitute.
CRITICAL_EXPORT_NOTES = {
    "J1": "J1 = x8-mech 自定义封装；x4 active 焊盘几何源自标准 x4（允许）；"
          "dummy 区必须无铜无金属；禁止整体替换为纯标准 x4（丢 x8 机械外形）"
          "或纯标准 x8（dummy 区会生铜）",
}

# Pragmatic-safe stock libraries: colleague's real .epro import confirmed these
# stock KiCad library references convert successfully into EasyEDA Pro (the
# converter has built-in mappings for common R/C/LED footprints). Referencing them
# is therefore a WARNING, not a FAIL. Any other (cold/rare, non-project) stock
# library -- e.g. Connector_PCBEdge: -- stays a hard FAIL: it is the same class
# of failure as the recorded J1 import incident (resolvable locally, dropped on
# EasyEDA Pro import).  $1I2 is an import-local Channel ID, not a component name.
PRAGMATIC_SAFE_LIBS = {
    "Resistor_SMD",
    "Capacitor_SMD",
    "LED_SMD",
}

# References placed on the PCB purely for mechanical reasons (mounting /
# standoff / NPTH holes) that intentionally have NO schematic symbol. Listed
# here so "on PCB but NOT in schematic" only FAILs for *unexpected* extras --
# these known ones are downgraded to a WARNING. Anything not in this set still
# fails, so a genuinely stray PCB footprint stays visible.
KNOWN_MECHANICAL_PCB_ONLY = {
    "H3",  # Custom:M2_2260_standoff_GND_H3  (M2 standoff, PCB-only)
    "H4",  # Custom:M3_NPTH_3.4mm            (M3 NPTH,   PCB-only)
    "H5",  # Custom:M3_NPTH_3.4mm            (M3 NPTH,   PCB-only)
    "H6",  # Custom:J2_Locating_Hole_1p10mm  (J2 peg,    PCB-only)
    "H7",  # Custom:J2_Locating_Hole_1p60mm  (J2 peg,    PCB-only)
}


def read(path):
    return Path(path).read_text(encoding="utf-8")


def top_level_blocks(text, keyword):
    """Yield full parenthesised top-level blocks starting with `(<keyword>`.

    Walks the whole file, tracking paren depth, so nested lib_symbols content is
    naturally kept separate: we only return blocks whose `(<keyword>` begins at
    top level. For the schematic we call this after stripping lib_symbols, so only
    *placed* component instances (which start with `(symbol (lib_id ...)`) remain.
    """
    i = 0
    n = len(text)
    token = "(" + keyword
    while True:
        start = text.find(token, i)
        if start < 0:
            return
        # make sure token boundary: next char is whitespace or '('
        after = start + len(token)
        if after < n and (text[after].isspace() or text[after] == "("):
            depth = 0
            j = start
            in_str = False
            while j < n:
                c = text[j]
                if in_str:
                    if c == "\\" and j + 1 < n and text[j + 1] == '"':
                        j += 2
                        continue
                    if c == '"':
                        in_str = False
                else:
                    if c == '"':
                        in_str = True
                    elif c == "(":
                        depth += 1
                    elif c == ")":
                        depth -= 1
                        if depth == 0:
                            break
                j += 1
            yield text[start : j + 1]
            i = j + 1
        else:
            i = after


def strip_lib_symbols(text):
    """Remove the entire (lib_symbols ...) block so only placed instances remain."""
    i = text.find("(lib_symbols")
    if i < 0:
        return text
    depth = 0
    j = i
    in_str = False
    while j < len(text):
        c = text[j]
        if in_str:
            if c == "\\" and j + 1 < len(text) and text[j + 1] == '"':
                j += 2
                continue
            if c == '"':
                in_str = False
        else:
            if c == '"':
                in_str = True
            elif c == "(":
                depth += 1
            elif c == ")":
                depth -= 1
                if depth == 0:
                    break
        j += 1
    return text[:i] + text[j + 1 :]


def get_prop(block, name):
    m = re.search(r'\(property\s+"' + re.escape(name) + r'"\s+"([^"]*)"', block)
    return m.group(1).strip() if m else ""


def parse_schematic(path):
    """Return {reference: footprint_ref} for placed component instances only."""
    text = strip_lib_symbols(read(path))
    comps = {}
    for block in top_level_blocks(text, "symbol"):
        if "(lib_id" not in block:
            continue  # not a placed instance (defensive)
        ref = get_prop(block, "Reference")
        if not ref:
            continue
        comps[ref] = get_prop(block, "Footprint")
    return comps


def parse_pcb(path):
    """Return {reference: footprint_ref} for all footprints on the board."""
    text = read(path)
    comps = {}
    for block in top_level_blocks(text, "footprint"):
        m = re.search(r'\(footprint\s+"([^"]+)"', block)
        ref = get_prop(block, "Reference")
        if ref and m:
            comps[ref] = m.group(1).strip()
    return comps


def parse_fp_lib_table(path):
    """Return {lib_nickname: uri} from fp-lib-table."""
    text = read(path)
    libs = {}
    for m in re.finditer(r'\(lib\s+\(name\s+"([^"]+)"\).*?\(uri\s+"([^"]+)"\)', text):
        libs[m.group(1)] = m.group(2)
    return libs


def resolve_lib_uri(uri, project_root):
    """Expand ${KIPRJMOD} and resolve to an absolute path."""
    expanded = uri.replace("${KIPRJMOD}", str(project_root)).replace(
        "$KIPRJMOD", str(project_root)
    )
    return Path(expanded).expanduser()


def main():
    ap = argparse.ArgumentParser(
        description="Export-readiness check: schematic/PCB footprint parity + "
        "project library resolution (stdlib only, read-only)."
    )
    ap.add_argument("schematic", nargs="?", type=Path,
                    default=Path("PCIe_to_M2.kicad_sch"))
    ap.add_argument("pcb", nargs="?", type=Path,
                    default=Path("PCIe_to_M2.kicad_pcb"))
    ap.add_argument("--fp-lib-table", type=Path, default=Path("fp-lib-table"))
    ap.add_argument("--project-root", type=Path, default=Path("."))
    args = ap.parse_args()

    sch = parse_schematic(args.schematic)
    pcb = parse_pcb(args.pcb)
    libs = parse_fp_lib_table(args.fp_lib_table)
    root = args.project_root.resolve()

    missing_fp_sch = []      # schematic symbol with empty Footprint
    missing_in_pcb = []      # reference in schematic but not on PCB
    mismatch = []            # footprint ref differs schematic vs PCB
    pcb_extra = []           # unexpected ref on PCB but not in schematic (FAIL)
    pcb_extra_known = []     # known mechanical PCB-only refs (WARNING only)
    unregistered = []        # library nickname not in fp-lib-table
    missing_mod = []         # registered lib but .kicad_mod file absent
    risk_stock = []          # points at stock/non-project library (FAIL)
    warn_stock = []          # pragmatic-safe stock library (WARNING only)

    for ref in sorted(sch):
        sfp = sch[ref]
        if not sfp:
            missing_fp_sch.append(ref)
            continue
        # parity vs PCB
        if ref in pcb:
            if pcb[ref] != sfp:
                mismatch.append((ref, sfp, pcb[ref]))
        else:
            missing_in_pcb.append(ref)
        # library resolution + risk classification
        if ":" not in sfp:
            risk_stock.append((ref, sfp, "no library prefix"))
            continue
        libname, modname = sfp.split(":", 1)
        if libname in libs:
            uri = resolve_lib_uri(libs[libname], root)
            modfile = uri / (modname + ".kicad_mod")
            if not uri.is_dir():
                unregistered.append((ref, sfp, f"lib dir not found: {uri}"))
            elif not modfile.is_file():
                missing_mod.append((ref, sfp, f"{modfile}"))
        else:
            # not in fp-lib-table => stock/non-project library.
            if libname in PRAGMATIC_SAFE_LIBS:
                # real .epro import confirmed these convert OK (built-in mapping).
                warn_stock.append((ref, sfp, f"'{libname}' = pragmatic-safe stock lib"))
            else:
                # Cold/rare stock lib (e.g. Connector_PCBEdge): the recorded J1
                # failure class (resolvable locally, dropped on EasyEDA Pro import).
                risk_stock.append((ref, sfp, f"'{libname}' = {NON_PROJECT_RISK_NOTE}"))

    for ref in sorted(pcb):
        if ref not in sch:
            if ref in KNOWN_MECHANICAL_PCB_ONLY:
                pcb_extra_known.append(ref)
                footprint = pcb[ref]
                if ":" not in footprint:
                    risk_stock.append((ref, footprint, "no library prefix"))
                    continue
                libname, modname = footprint.split(":", 1)
                if libname not in libs:
                    risk_stock.append(
                        (ref, footprint, f"'{libname}' = {NON_PROJECT_RISK_NOTE}")
                    )
                    continue
                uri = resolve_lib_uri(libs[libname], root)
                modfile = uri / (modname + ".kicad_mod")
                if not uri.is_dir():
                    unregistered.append((ref, footprint, f"lib dir not found: {uri}"))
                elif not modfile.is_file():
                    missing_mod.append((ref, footprint, f"{modfile}"))
            else:
                pcb_extra.append(ref)

    # ---- report ----
    print("export-ready check (schematic <-> PCB footprint parity + library resolution)")
    print(f"  schematic components: {len(sch)}")
    print(f"  PCB footprints:       {len(pcb)}")
    print(f"  registered libs (fp-lib-table): {', '.join(sorted(libs)) or '(none)'}")

    fail = False
    def section(title, items, fmt, is_fail=True):
        nonlocal fail
        if items:
            fail = fail or is_fail
            print(f"  [{title}] {len(items)}")
            for it in items:
                print("    " + fmt(it))

    section("MISSING schematic Footprint", missing_fp_sch, lambda r: f"{r}")
    section("in schematic but NOT on PCB", missing_in_pcb, lambda r: f"{r}")
    section("on PCB but NOT in schematic", pcb_extra, lambda r: f"{r}")
    section("on PCB, no schematic symbol [known mechanical]",
            pcb_extra_known,
            lambda r: f"{r}: '{pcb[r]}'  (known mechanical, intentionally PCB-only)",
            is_fail=False)
    section("FOOTPRINT MISMATCH (sch vs pcb)", mismatch,
            lambda t: (f"{t[0]}: sch='{t[1]}'  pcb='{t[2]}'"
                       + (f"  *** {CRITICAL_EXPORT_NOTES[t[0]]}" if t[0] in CRITICAL_EXPORT_NOTES else "")))
    section("UNREGISTERED / missing lib dir", unregistered,
            lambda t: f"{t[0]}: '{t[1]}'  ({t[2]})")
    section("registered lib but .kicad_mod missing", missing_mod,
            lambda t: f"{t[0]}: '{t[1]}'  (want {t[2]})")
    # Stock-library risk: the recorded J1 failure class (must be visible, forces FAIL).
    section("EXPORT RISK [FAIL]: cold/non-project stock library", risk_stock,
            lambda t: (f"{t[0]}: '{t[1]}'  ({t[2]})"
                       + (f"  *** {CRITICAL_EXPORT_NOTES[t[0]]}" if t[0] in CRITICAL_EXPORT_NOTES else "")))
    # pragmatic-safe stock libs: real .epro import confirmed OK -> WARNING only (no FAIL).
    section("EXPORT RISK [WARNING]: pragmatic-safe stock library", warn_stock,
            lambda t: f"{t[0]}: '{t[1]}'  ({t[2]})", is_fail=False)

    print("-" * 70)
    if fail:
        print("export-ready: FAIL -- resolve items above before exporting to EasyEDA Pro")
        return 1
    print("export-ready: PASS -- footprints match; residual stock-lib refs are pragmatic-safe")
    return 0


if __name__ == "__main__":
    sys.exit(main())
