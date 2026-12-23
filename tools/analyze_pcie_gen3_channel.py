#!/usr/bin/env python3
"""Generate bounded PCIe Gen3 channel calculations from the routed-board audit."""

from __future__ import annotations

import csv
import json
import math
import re
import subprocess
import sys
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PCB = ROOT / "PCIe_to_M2_readonly_baseline" / "pcb" / "PCIe_to_M2.epcb2"
LENGTH_AUDIT = ROOT / "tools" / "audit_high_speed_lengths.py"
OUT = ROOT / "simulation" / "pcie_gen3"
ROW = re.compile(
    r"\| (REFCLK|PET\d|PER\d) \| ([0-9.]+) \| ([0-9.]+) \| ([0-9.]+) \| (\d+) / (\d+) \|"
)


def load_lengths():
    result = subprocess.run(
        [sys.executable, str(LENGTH_AUDIT), str(PCB)],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    rows = []
    for line in result.stdout.splitlines():
        match = ROW.fullmatch(line)
        if match:
            name, p, n, skew, vp, vn = match.groups()
            rows.append(
                {
                    "pair": name,
                    "p_length_mm": float(p),
                    "n_length_mm": float(n),
                    "skew_mm": float(skew),
                    "p_vias": int(vp),
                    "n_vias": int(vn),
                }
            )
    if len(rows) != 9:
        raise SystemExit(f"Expected 9 differential pairs, found {len(rows)}")
    return rows


def make_svg(rows, path):
    width, height = 1040, 520
    left, right, top, bottom = 88, 24, 56, 70
    max_skew = max(row["skew_ps"] for row in rows) * 1.2
    bar_width = (width - left - right) / len(rows) * 0.58
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{left}" y="30" font-family="sans-serif" font-size="22" fill="#17202a">PCIe Gen3 routed intra-pair skew</text>',
    ]
    for i in range(6):
        value = max_skew * i / 5
        y = height - bottom - value / max_skew * (height - top - bottom)
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{width-right}" y2="{y:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="13" fill="#4b5563">{value:.2f}</text>')
    for index, row in enumerate(rows):
        x = left + (index + 0.5) * (width - left - right) / len(rows)
        h = row["skew_ps"] / max_skew * (height - top - bottom)
        y = height - bottom - h
        parts.append(f'<rect x="{x-bar_width/2:.1f}" y="{y:.1f}" width="{bar_width:.1f}" height="{h:.1f}" fill="#1769aa"/>')
        parts.append(f'<text x="{x:.1f}" y="{height-bottom+22}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="#17202a">{row["pair"]}</text>')
        parts.append(f'<text x="{x:.1f}" y="{max(y-7,top+12):.1f}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#17202a">{row["skew_ps"]:.2f}</text>')
    parts.extend(
        [
            f'<text x="20" y="{height/2:.1f}" transform="rotate(-90 20 {height/2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="15" fill="#17202a">Skew (ps)</text>',
            '</svg>',
        ]
    )
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = load_lengths()
    ui_ps = 1e12 / 8e9
    # Effective Dk is an explicit sensitivity assumption, not a laminate claim.
    effective_dk = 3.2
    delay_ps_per_mm = math.sqrt(effective_dk) / 299_792_458.0 * 1e9
    for row in rows:
        row["skew_ps"] = row["skew_mm"] * delay_ps_per_mm
        row["skew_UI_percent"] = row["skew_ps"] / ui_ps * 100.0
        row["mean_length_mm"] = (row["p_length_mm"] + row["n_length_mm"]) / 2.0
        row["estimated_flight_time_ps"] = row["mean_length_mm"] * delay_ps_per_mm

    # Order-tier semantics (2026-09-15): the project uses the FREE +/-20%
    # impedance-control tier (68..102 ohm is the delivered tolerance window).
    # The +/-10% window (76.5..93.5 ohm) is retained as comparison reference
    # (it was the paid +/-10% / ￥200 tier selected 2026-09-14, revoked 09-15).
    # Both value sets stay unchanged; only the "delivered vs reference" role
    # of the two tiers changed.
    impedance_20pct = np.linspace(68.0, 102.0, 681)
    reflection_20pct = np.abs((impedance_20pct - 85.0) / (impedance_20pct + 85.0))
    impedance_10pct = np.linspace(76.5, 93.5, 341)
    reflection_10pct = np.abs((impedance_10pct - 85.0) / (impedance_10pct + 85.0))
    summary = {
        "analysis": "bounded geometry and impedance sensitivity; not PCIe compliance simulation",
        "source": "PCIe_to_M2_readonly_baseline/pcb/PCIe_to_M2.epcb2 via tools/audit_high_speed_lengths.py",
        "pcie_gen3_UI_ps_at_8GTps": ui_ps,
        "assumed_effective_Dk": effective_dk,
        "estimated_delay_ps_per_mm": delay_ps_per_mm,
        "maximum_pair_skew_mm": max(row["skew_mm"] for row in rows),
        "maximum_pair_skew_ps": max(row["skew_ps"] for row in rows),
        "maximum_pair_skew_UI_percent": max(row["skew_UI_percent"] for row in rows),
        "longest_mean_copper_length_mm": max(row["mean_length_mm"] for row in rows),
        "maximum_vias_per_conductor": max(max(row["p_vias"], row["n_vias"]) for row in rows),
        "85ohm_plus_minus_20pct_window_ohm": [68.0, 102.0],
        "85ohm_plus_minus_20pct_reflection_coefficient_max": float(reflection_20pct.max()),
        "85ohm_plus_minus_20pct_return_loss_dB_min": float(-20.0 * np.log10(reflection_20pct.max())),
        "85ohm_plus_minus_10pct_window_ohm": [76.5, 93.5],
        "85ohm_plus_minus_10pct_reflection_coefficient_max": float(reflection_10pct.max()),
        "85ohm_plus_minus_10pct_return_loss_dB_min": float(-20.0 * np.log10(reflection_10pct.max())),
        "not_modeled": [
            "host and endpoint IBIS-AMI transmitter/receiver behavior",
            "J1 and J2 connector S-parameters",
            "via and antipad S-parameters",
            "laminate Dk/Df versus frequency and copper roughness",
            "complete-system insertion loss, crosstalk, eye mask and jitter",
        ],
        "pairs": rows,
    }
    with (OUT / "pair_metrics.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    with (OUT / "impedance_sensitivity.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("differential_impedance_ohm", "reflection_coefficient", "return_loss_dB", "tolerance_tier"))
        for z, gamma in zip(impedance_20pct, reflection_20pct):
            writer.writerow((f"{z:.3f}", f"{gamma:.9f}", f"{-20*math.log10(max(gamma,1e-15)):.6f}", "+/-20%"))
        for z, gamma in zip(impedance_10pct, reflection_10pct):
            writer.writerow((f"{z:.3f}", f"{gamma:.9f}", f"{-20*math.log10(max(gamma,1e-15)):.6f}", "+/-10%"))
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    make_svg(rows, OUT / "pair_skew.svg")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
