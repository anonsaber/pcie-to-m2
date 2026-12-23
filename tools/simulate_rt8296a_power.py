#!/usr/bin/env python3
"""Run a documented average-model check of the RT8296A power stage.

This is intentionally not a transistor-level vendor model.  It uses the
datasheet's error-amplifier and COMP-to-current-sense gains with a one-cycle
inner-current-loop lag.  The goal is to expose margins and sensitivity, not to
replace bench validation.
"""

from __future__ import annotations

import cmath
import csv
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "simulation" / "rt8296a"

VIN = 12.0
VREF = 0.8
R_TOP = 75_000.0
R_BOTTOM = 24_000.0
BETA = R_BOTTOM / (R_TOP + R_BOTTOM)
VOUT_TARGET = VREF / BETA
FSW = 340_000.0
L = 6.8e-6
L_TOLERANCE = 0.20
L_DCR_TYP = 0.038
L_DCR_MAX = 0.044
GM_EA = 940e-6
G_CS = 5.4
R_COMP = 13_000.0
C_COMP = 3.3e-9
SOFT_START = 13.5e-3
CURRENT_LIMIT_MIN = 3.8
CURRENT_LIMIT_TYP = 5.1
INDUCTOR_SAT_TYP = 7.0
INDUCTOR_IRMS_TYP = 5.0
FSW_MIN = 300_000.0
FSW_MAX = 380_000.0
VIN_PCIE_MIN = 11.04
VIN_PCIE_MAX = 12.96
VIN_DS_MAX = 23.0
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
    return di_l, dv_cap, dq_comp


def integrate(duration, dt, initial, c_out, esr, load_fn, soft_start=False):
    count = int(round(duration / dt)) + 1
    time = [i * duration / (count - 1) for i in range(count)]
    i_arr = [0.0] * count
    v_cap_arr = [0.0] * count
    q_max = C_COMP * AVERAGE_CURRENT_LIMIT_MIN / G_CS
    y0, y1, y2 = float(initial[0]), float(initial[1]), float(initial[2])
    i_arr[0] = y0
    v_cap_arr[0] = y1
    for index in range(count - 1):
        t = time[index]
        k1_0, k1_1, k1_2 = derivative((y0, y1, y2), t, c_out, esr, load_fn, soft_start)
        k2_0, k2_1, k2_2 = derivative(
            (y0 + 0.5 * dt * k1_0, y1 + 0.5 * dt * k1_1, y2 + 0.5 * dt * k1_2),
            t + 0.5 * dt,
            c_out,
            esr,
            load_fn,
            soft_start,
        )
        k3_0, k3_1, k3_2 = derivative(
            (y0 + 0.5 * dt * k2_0, y1 + 0.5 * dt * k2_1, y2 + 0.5 * dt * k2_2),
            t + 0.5 * dt,
            c_out,
            esr,
            load_fn,
            soft_start,
        )
        k4_0, k4_1, k4_2 = derivative(
            (y0 + dt * k3_0, y1 + dt * k3_1, y2 + dt * k3_2),
            t + dt,
            c_out,
            esr,
            load_fn,
            soft_start,
        )
        y0 += dt * (k1_0 + 2.0 * k2_0 + 2.0 * k3_0 + k4_0) / 6.0
        y1 += dt * (k1_1 + 2.0 * k2_1 + 2.0 * k3_1 + k4_1) / 6.0
        y2 += dt * (k1_2 + 2.0 * k2_2 + 2.0 * k3_2 + k4_2) / 6.0
        if y2 < 0.0:
            y2 = 0.0
        elif y2 > q_max:
            y2 = q_max
        i_arr[index + 1] = y0
        v_cap_arr[index + 1] = y1
    load = [load_fn(t, v) for t, v in zip(time, v_cap_arr)]
    v_out = [vc + esr * (il - ld) for vc, il, ld in zip(v_cap_arr, i_arr, load)]
    return time, i_arr, v_out, load


def crossing_frequency(freq, magnitude):
    db = [20.0 * math.log10(max(m, 1e-30)) for m in magnitude]
    cross_idx = None
    for i in range(len(db) - 1):
        if (db[i] >= 0.0 and db[i + 1] < 0.0) or (db[i] < 0.0 and db[i + 1] >= 0.0):
            cross_idx = i
    if cross_idx is None:
        return None
    i = cross_idx
    fraction = -db[i] / (db[i + 1] - db[i])
    return float(10.0 ** (math.log10(freq[i]) + fraction * (math.log10(freq[i + 1]) - math.log10(freq[i]))))


def loop_response(c_out, esr, load_current=3.0):
    n = 2000
    freq = [10.0 ** (1.0 + 5.0 * i / (n - 1)) for i in range(n)]
    load_r = VOUT_TARGET / load_current
    loop = []
    for f in freq:
        s = 2j * math.pi * f
        z_out = (load_r / (1.0 + s * load_r * c_out)) * (1.0 + s * esr * c_out)
        z_comp = R_COMP + 1.0 / (s * C_COMP)
        inner = G_CS / (1.0 + s * INNER_LOOP_TAU)
        loop.append(BETA * GM_EA * z_comp * inner * z_out)
    fc = crossing_frequency(freq, [abs(x) for x in loop])
    phase_margin = None
    if fc is not None:
        raw_angles = [cmath.phase(x) for x in loop]
        unwrapped = [raw_angles[0]]
        for a in raw_angles[1:]:
            diff = a - unwrapped[-1]
            while diff > math.pi:
                diff -= 2.0 * math.pi
            while diff < -math.pi:
                diff += 2.0 * math.pi
            unwrapped.append(unwrapped[-1] + diff)
        phase_deg = [u * 180.0 / math.pi for u in unwrapped]
        log_fc = math.log10(fc)
        log_f = [math.log10(f) for f in freq]
        phase_at_fc = phase_deg[-1]
        for i in range(len(log_f) - 1):
            if log_f[i] <= log_fc <= log_f[i + 1]:
                frac = (log_fc - log_f[i]) / (log_f[i + 1] - log_f[i])
                phase_at_fc = phase_deg[i] + frac * (phase_deg[i + 1] - phase_deg[i])
                break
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
    all_x = [x * x_scale for item in series for x in item[1]]
    all_y = [y for item in series for y in item[2]]
    x_min, x_max = float(min(all_x)), float(max(all_x))
    y_min, y_max = float(min(all_y)), float(max(all_y))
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
        "model": "datasheet-parameter average current-mode model; not a Richtek SPICE model and not bench validation",
        "datasheets": {
            "buck_ic": "datasheets/richtek/RT8296A_DS8296A-08.pdf (Rev. 08, Feb 2018; p. 1-2, 4-5)",
            "inductor": "datasheets/cenker/CENKER_CKST_series.pdf (Ver. B3, 2022-04-09; p. 10, CKST0605-6.8uH/M)",
        },
        "target_output_V": VOUT_TARGET,
        "switching_frequency_Hz": {"min": FSW_MIN, "typ": FSW, "max": FSW_MAX},
        "soft_start_s_typ": SOFT_START,
        "current_limit_A": {"minimum": CURRENT_LIMIT_MIN, "typical": CURRENT_LIMIT_TYP},
        "parameter_provenance": {
            "datasheet_guaranteed": [
                "VFB = 0.788..0.812 V (DS8296A-08 p. 4)",
                "fOSC1 = 300..380 kHz (DS8296A-08 p. 4)",
                "Upper switch current limit min = 3.8 A, max = 6.4 A (DS8296A-08 p. 4)",
                "CKST0605-6.8uH/M L = 6.8 uH +/-20% (CENKER Ver. B3 p. 10)",
                "CKST0605-6.8uH/M DCR max = 44 mOhm @ 25C (CENKER Ver. B3 p. 10)",
            ],
            "datasheet_typical": [
                "GM_EA = 940 uA/V, G_CS = 5.4 A/V, RDS(ON) = 85 mOhm (DS8296A-08 p. 4)",
                "tSS = 13.5 ms at CSS = 0.1 uF (DS8296A-08 p. 5)",
                "CKST0605-6.8uH/M DCR typ = 38 mOhm, Isat typ = 7.0 A, Irms typ = 5.0 A (CENKER Ver. B3 p. 10)",
            ],
            "model_assumptions": [
                "Ideal 12.0 V input source (no PCIe slot inductance/ESR)",
                "Output capacitor effective capacitance/ESR sensitivity bounds (44 uF/5 mOhm, 22 uF/10 mOhm, 88 uF/3 mOhm)",
                "One-cycle inner-current-loop lag (tau = 1/fSW) without sub-harmonic slope-compensation dynamics",
                "Continuous-conduction average model; no switch-node parasitics, thermal derating, or layout inductance",
            ],
        },
        "inductor": {},
        "input_capacitor": {},
        "cases": {},
    }

    ripple_12v = RIPPLE_AT_12V
    ripple_pcie_max = VOUT_TARGET / (FSW * L) * (1.0 - VOUT_TARGET / VIN_PCIE_MAX)
    ripple_23v = VOUT_TARGET / (FSW * L) * (1.0 - VOUT_TARGET / VIN_DS_MAX)
    l_min = L * (1.0 - L_TOLERANCE)
    ripple_pcie_wc = VOUT_TARGET / (FSW_MIN * l_min) * (1.0 - VOUT_TARGET / VIN_PCIE_MAX)
    ripple_23v_wc = VOUT_TARGET / (FSW_MIN * l_min) * (1.0 - VOUT_TARGET / VIN_DS_MAX)
    summary["inductor"] = {
        "part": "CENKER CKST0605-6.8uH/M (LCSC C3002649)",
        "value_H_nom": L,
        "value_H_min_minus20pct": l_min,
        "DCR_ohm_typ": L_DCR_TYP,
        "DCR_ohm_max": L_DCR_MAX,
        "Isat_A_typ": INDUCTOR_SAT_TYP,
        "Irms_A_typ": INDUCTOR_IRMS_TYP,
        "ripple_pp_A_at_12V_nom": ripple_12v,
        "ripple_pp_A_at_12p96V_nom": ripple_pcie_max,
        "ripple_pp_A_at_23V_nom": ripple_23v,
        "peak_A_at_3A_12V_nom": 3.0 + ripple_12v / 2.0,
        "peak_A_at_3A_12p96V_nom": 3.0 + ripple_pcie_max / 2.0,
        "peak_A_at_3A_23V_nom": 3.0 + ripple_23v / 2.0,
        "peak_A_at_3A_12p96V_worst_case_Lmin_fmin": 3.0 + ripple_pcie_wc / 2.0,
        "peak_A_at_3A_23V_worst_case_Lmin_fmin": 3.0 + ripple_23v_wc / 2.0,
        "margin_to_min_current_limit_A_at_12V_nom": CURRENT_LIMIT_MIN - (3.0 + ripple_12v / 2.0),
        "margin_to_min_current_limit_A_at_23V_nom": CURRENT_LIMIT_MIN - (3.0 + ripple_23v / 2.0),
        "margin_to_min_current_limit_A_at_12p96V_wc": CURRENT_LIMIT_MIN - (3.0 + ripple_pcie_wc / 2.0),
        "margin_to_min_current_limit_A_at_23V_wc": CURRENT_LIMIT_MIN - (3.0 + ripple_23v_wc / 2.0),
        "margin_to_inductor_sat_typ_A_at_23V_nom": INDUCTOR_SAT_TYP - (3.0 + ripple_23v / 2.0),
        "conduction_loss_W_at_3A_DCR_max": (3.0 ** 2 + (ripple_12v ** 2) / 12.0) * L_DCR_MAX,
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
            25e-3, 0.1e-6, (0.0, 0.0, 0.0), c_out, esr, startup_load, soft_start=True
        )
        initial_load = 0.3
        initial_q = C_COMP * initial_load / G_CS
        step_load = lambda t, _voltage: 0.3 if t < 1e-3 else 3.0
        t_step, i_step, v_step, load_step = integrate(
            4e-3,
            0.05e-6,
            (initial_load, VOUT_TARGET, initial_q),
            c_out,
            esr,
            step_load,
        )
        freq, loop, fc, phase_margin = loop_response(c_out, esr)
        v_step_after = [v for t, v in zip(t_step, v_step) if t >= 1e-3]
        i_step_after = [i for t, i in zip(t_step, i_step) if t >= 1e-3]
        v_start_settled = [v for t, v in zip(t_start, v_start) if t >= 20e-3]
        summary["cases"][name] = {
            "effective_output_capacitance_F": c_out,
            "assumed_ESR_ohm": esr,
            "startup_peak_V": float(max(v_start)),
            "startup_final_mean_V": float(sum(v_start_settled) / len(v_start_settled)),
            "load_step_min_V": float(min(v_step_after)),
            "load_step_max_V": float(max(v_step_after)),
            "load_step_peak_inductor_current_A": float(max(i_step_after)),
            "load_step_estimated_peak_switch_current_A": float(max(i_step_after) + ripple_12v / 2.0),
            "minimum_peak_current_limit_reached": bool(
                max(i_step_after) >= AVERAGE_CURRENT_LIMIT_MIN * 0.999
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
