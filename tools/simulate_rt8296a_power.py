#!/usr/bin/env python3
"""Run a documented average-model check of the RT8296A power stage.

This is intentionally not a transistor-level vendor model.  It uses the
datasheet's error-amplifier and COMP-to-current-sense gains with a one-cycle
inner-current-loop lag.  The goal is to expose margins and sensitivity, not to
replace bench validation.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

import numpy as np


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "simulation" / "rt8296a"

VIN = 12.0
VREF = 0.8
R_TOP = 75_000.0
R_BOTTOM = 24_000.0
BETA = R_BOTTOM / (R_TOP + R_BOTTOM)
VOUT_TARGET = VREF / BETA
FSW = 340_000.0
L = 10e-6
L_DCR = 0.068
GM_EA = 940e-6
G_CS = 5.4
R_COMP = 13_000.0
C_COMP = 3.3e-9
SOFT_START = 13.5e-3
CURRENT_LIMIT_MIN = 3.8
CURRENT_LIMIT_TYP = 5.1
INDUCTOR_SAT = 5.0
INNER_LOOP_TAU = 1.0 / FSW
RIPPLE_AT_12V = VOUT_TARGET / (FSW * L) * (1.0 - VOUT_TARGET / VIN)
# The datasheet limit is a peak switch-current limit.  The averaged model must
# reserve half the inductor ripple instead of allowing its average current to
# reach the full limit.
AVERAGE_CURRENT_LIMIT_MIN = CURRENT_LIMIT_MIN - RIPPLE_AT_12V / 2.0

CASES = {
    "local_caps_nameplate": {"c_out": 44e-6, "esr": 0.005, "plot_label": "44 uF local"},
    # No supplier DC-bias curve is available in the repository.  Fifty percent
    # of nameplate capacitance, while ignoring the two M.2-side 22 uF parts, is
    # therefore an explicit pessimistic sensitivity bound.
    "local_caps_50pct": {"c_out": 22e-6, "esr": 0.010, "plot_label": "22 uF local sensitivity"},
    # This lumped bound includes the two converter-side and two M.2-side 22 uF
    # capacitors.  Interconnect inductance is not represented, so it is marked
    # optimistic rather than treated as the nominal prediction.
    "all_caps_nameplate_optimistic": {
        "c_out": 88e-6,
        "esr": 0.003,
        "plot_label": "88 uF lumped optimistic",
    },
}


def derivative(state, t, c_out, esr, load_fn, soft_start):
    i_l, v_cap, q_comp = state
    i_load = load_fn(t, v_cap)
    i_cap = i_l - i_load
    v_out = v_cap + esr * i_cap
    ref = VREF * min(t / SOFT_START, 1.0) if soft_start else VREF
    error = ref - BETA * v_out
    i_comp = GM_EA * error
    v_comp = q_comp / C_COMP + R_COMP * i_comp
    i_command = min(max(G_CS * v_comp, 0.0), AVERAGE_CURRENT_LIMIT_MIN)
    di_l = (i_command - i_l) / INNER_LOOP_TAU
    dv_cap = i_cap / c_out
    dq_comp = i_comp
    return np.array((di_l, dv_cap, dq_comp), dtype=float)


def integrate(duration, dt, initial, c_out, esr, load_fn, soft_start=False):
    count = int(round(duration / dt)) + 1
    time = np.linspace(0.0, duration, count)
    state = np.empty((count, 3), dtype=float)
    state[0] = initial
    for index in range(count - 1):
        t = time[index]
        y = state[index]
        k1 = derivative(y, t, c_out, esr, load_fn, soft_start)
        k2 = derivative(y + 0.5 * dt * k1, t + 0.5 * dt, c_out, esr, load_fn, soft_start)
        k3 = derivative(y + 0.5 * dt * k2, t + 0.5 * dt, c_out, esr, load_fn, soft_start)
        k4 = derivative(y + dt * k3, t + dt, c_out, esr, load_fn, soft_start)
        state[index + 1] = y + dt * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
        state[index + 1, 2] = min(
            max(state[index + 1, 2], 0.0),
            C_COMP * AVERAGE_CURRENT_LIMIT_MIN / G_CS,
        )
    load = np.array([load_fn(t, v) for t, v in zip(time, state[:, 1])])
    v_out = state[:, 1] + esr * (state[:, 0] - load)
    return time, state[:, 0], v_out, load


def crossing_frequency(freq, magnitude):
    db = 20.0 * np.log10(np.maximum(magnitude, 1e-30))
    indices = np.where(np.diff(np.signbit(db)))[0]
    if not len(indices):
        return None
    i = indices[-1]
    fraction = -db[i] / (db[i + 1] - db[i])
    return float(10 ** (np.log10(freq[i]) + fraction * (np.log10(freq[i + 1]) - np.log10(freq[i]))))


def loop_response(c_out, esr, load_current=3.0):
    freq = np.logspace(1, 6, 2000)
    s = 2j * np.pi * freq
    load_r = VOUT_TARGET / load_current
    z_out = (load_r / (1.0 + s * load_r * c_out)) * (1.0 + s * esr * c_out)
    z_comp = R_COMP + 1.0 / (s * C_COMP)
    inner = G_CS / (1.0 + s * INNER_LOOP_TAU)
    loop = BETA * GM_EA * z_comp * inner * z_out
    fc = crossing_frequency(freq, np.abs(loop))
    phase_margin = None
    if fc is not None:
        phase = np.unwrap(np.angle(loop)) * 180.0 / np.pi
        phase_at_fc = float(np.interp(np.log10(fc), np.log10(freq), phase))
        phase_margin = 180.0 + phase_at_fc
    return freq, loop, fc, phase_margin


def write_csv(path, time, current, voltage, load):
    stride = max(1, len(time) // 2500)
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.writer(stream)
        writer.writerow(("time_s", "inductor_current_A", "output_voltage_V", "load_current_A"))
        for row in zip(time[::stride], current[::stride], voltage[::stride], load[::stride]):
            writer.writerow(f"{value:.9g}" for value in row)


def svg_plot(path, series, title, x_label, y_label, x_scale=1.0):
    width, height = 1040, 560
    left, right, top, bottom = 88, 28, 62, 72
    all_x = np.concatenate([item[1] for item in series]) * x_scale
    all_y = np.concatenate([item[2] for item in series])
    x_min, x_max = float(all_x.min()), float(all_x.max())
    y_min, y_max = float(all_y.min()), float(all_y.max())
    y_pad = max((y_max - y_min) * 0.12, 0.01)
    y_min -= y_pad
    y_max += y_pad

    def px(x):
        return left + (x - x_min) * (width - left - right) / (x_max - x_min)

    def py(y):
        return top + (y_max - y) * (height - top - bottom) / (y_max - y_min)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{left}" y="32" font-family="sans-serif" font-size="22" fill="#17202a">{title}</text>',
    ]
    for i in range(6):
        x = x_min + i * (x_max - x_min) / 5
        xp = px(x)
        parts.append(f'<line x1="{xp:.1f}" y1="{top}" x2="{xp:.1f}" y2="{height-bottom}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{xp:.1f}" y="{height-bottom+24}" text-anchor="middle" font-family="sans-serif" font-size="13" fill="#4b5563">{x:.3g}</text>')
    for i in range(6):
        y = y_min + i * (y_max - y_min) / 5
        yp = py(y)
        parts.append(f'<line x1="{left}" y1="{yp:.1f}" x2="{width-right}" y2="{yp:.1f}" stroke="#e5e7eb"/>')
        parts.append(f'<text x="{left-10}" y="{yp+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="13" fill="#4b5563">{y:.3g}</text>')
    colors = ("#1769aa", "#d1495b", "#1b998b", "#7a5195")
    for idx, (label, x_values, y_values) in enumerate(series):
        stride = max(1, len(x_values) // 1800)
        points = " ".join(
            f"{px(x*x_scale):.2f},{py(y):.2f}" for x, y in zip(x_values[::stride], y_values[::stride])
        )
        color = colors[idx % len(colors)]
        parts.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="2"/>')
        lx = left + idx * 245
        parts.append(f'<line x1="{lx}" y1="50" x2="{lx+28}" y2="50" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{lx+35}" y="54" font-family="sans-serif" font-size="13" fill="#17202a">{label}</text>')
    parts.extend(
        [
            f'<text x="{(left+width-right)/2:.1f}" y="{height-18}" text-anchor="middle" font-family="sans-serif" font-size="15" fill="#17202a">{x_label}</text>',
            f'<text x="20" y="{height/2:.1f}" transform="rotate(-90 20 {height/2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="15" fill="#17202a">{y_label}</text>',
            '</svg>',
        ]
    )
    path.write_text("\n".join(parts), encoding="utf-8")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    summary = {
        "model": "datasheet-parameter average current-mode model; not a Richtek SPICE model",
        "datasheet": "datasheets/richtek/RT8296A_DS8296A-07.pdf",
        "target_output_V": VOUT_TARGET,
        "switching_frequency_Hz_typ": FSW,
        "soft_start_s_typ": SOFT_START,
        "current_limit_A": {"minimum": CURRENT_LIMIT_MIN, "typical": CURRENT_LIMIT_TYP},
        "inductor": {},
        "input_capacitor": {},
        "cases": {},
    }

    ripple_12v = RIPPLE_AT_12V
    ripple_23v = VOUT_TARGET / (FSW * L) * (1.0 - VOUT_TARGET / 23.0)
    summary["inductor"] = {
        "value_H": L,
        "DCR_ohm": L_DCR,
        "ripple_pp_A_at_12V": ripple_12v,
        "ripple_pp_A_at_23V": ripple_23v,
        "peak_A_at_3A_23V": 3.0 + ripple_23v / 2.0,
        "margin_to_min_current_limit_A": CURRENT_LIMIT_MIN - (3.0 + ripple_23v / 2.0),
        "margin_to_inductor_saturation_A": INDUCTOR_SAT - (3.0 + ripple_23v / 2.0),
    }
    duty = VOUT_TARGET / VIN
    input_rms = 3.0 * math.sqrt(duty * (1.0 - duty))
    summary["input_capacitor"] = {
        "nameplate_total_F": 20e-6,
        "assumed_effective_total_F": 10e-6,
        "switching_RMS_A_at_3A": input_rms,
        "estimated_capacitive_ripple_pp_V_at_3A": 3.0 * duty * (1.0 - duty) / (FSW * 10e-6),
    }

    startup_plot = []
    step_plot = []
    for name, values in CASES.items():
        c_out, esr = values["c_out"], values["esr"]
        startup_load = lambda _t, voltage: max(voltage, 0.0) / 11.0
        t_start, i_start, v_start, load_start = integrate(
            25e-3, 0.1e-6, np.zeros(3), c_out, esr, startup_load, soft_start=True
        )
        initial_load = 0.3
        initial_q = C_COMP * initial_load / G_CS
        step_load = lambda t, _voltage: 0.3 if t < 1e-3 else 3.0
        t_step, i_step, v_step, load_step = integrate(
            4e-3,
            0.05e-6,
            np.array((initial_load, VOUT_TARGET, initial_q)),
            c_out,
            esr,
            step_load,
        )
        freq, loop, fc, phase_margin = loop_response(c_out, esr)
        after = t_step >= 1e-3
        settled = t_start >= 20e-3
        summary["cases"][name] = {
            "effective_output_capacitance_F": c_out,
            "assumed_ESR_ohm": esr,
            "startup_peak_V": float(v_start.max()),
            "startup_final_mean_V": float(v_start[settled].mean()),
            "load_step_min_V": float(v_step[after].min()),
            "load_step_max_V": float(v_step[after].max()),
            "load_step_peak_inductor_current_A": float(i_step[after].max()),
            "load_step_estimated_peak_switch_current_A": float(i_step[after].max() + ripple_12v / 2.0),
            "minimum_peak_current_limit_reached": bool(
                i_step[after].max() >= AVERAGE_CURRENT_LIMIT_MIN * 0.999
            ),
            "estimated_loop_crossover_Hz": fc,
            "estimated_phase_margin_deg": phase_margin,
        }
        write_csv(OUT / f"startup_{name}.csv", t_start, i_start, v_start, load_start)
        write_csv(OUT / f"load_step_{name}.csv", t_step, i_step, v_step, load_step)
        startup_plot.append((values["plot_label"], t_start, v_start))
        step_plot.append((values["plot_label"], t_step, v_step))

    svg_plot(OUT / "startup.svg", startup_plot, "RT8296A average-model startup", "Time (ms)", "Output voltage (V)", 1e3)
    svg_plot(OUT / "load_step.svg", step_plot, "RT8296A 0.3 A to 3.0 A load step", "Time (ms)", "Output voltage (V)", 1e3)
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    for name, result in summary["cases"].items():
        if not (2.7 < result["load_step_min_V"] < 3.3):
            raise SystemExit(f"{name}: implausible load-step minimum {result['load_step_min_V']:.3f} V")
        if not (30.0 < result["estimated_phase_margin_deg"] < 100.0):
            raise SystemExit(f"{name}: implausible phase margin")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
