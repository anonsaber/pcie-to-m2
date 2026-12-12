# Adversarial Review Prompts and KiCad 10 Plugin Toolkit

Use these focused prompts before freezing a PCB revision or submitting a JLCPCB PCB/SMT order.

## 1. CAM and SMT Blind-Spot Review Prompt

```text
Review the current manufacturing package from a JLCPCB CAM engineer's perspective.
Do NOT assume you will read any design docs or the F.Fab layer.
Using only Gerber, Drill, BOM, CPL, and order options, list:
1. Any mechanical, depaneling, tooling-hole, or fiducial intent missing from production layers (Edge.Cuts, copper, Mask, Paste, Drill).
2. Any solder-mask bridge, paste-aperture ratio, tombstoning, or via-in-pad risks on fine-pitch (<=0.5 mm) connectors and exposed-pad ICs.
3. Any order-page defaults that could silently override stackup, impedance tier, surface finish, gold-finger bevel, or panelization.
Format each finding as: Object | Risk | Minimal Fix.
```

## 2. High-Speed Signal Integrity Static Review Prompt

```text
Audit high-speed differential pairs (e.g., PCIe Gen3 8 GT/s, 4 GHz Nyquist) and reference clocks:
1. Check adjacent reference planes for any splits, slots, or merged anti-pads under high-speed traces.
2. Check whether layer-transition vias have symmetric ground return vias nearby.
3. Identify impedance discontinuities between connector/gold-finger fanout pads and the controlled-impedance trace geometry for the selected JLCPCB stackup.
4. Check whether recent DFM nudges altered intra-pair skew.
Split findings into: Must Fix Before First-Article Order vs. Verify on First-Article Hardware.
```

## 3. Worst-Case Power and Thermal Stress Prompt

```text
Stress-test the power delivery path under worst-case conditions (input voltage tolerance +/-5% to +/-10%, 40 C ambient, 40-50% MLCC DC-bias derating, connector contact resistance swept across 15-50 mOhm):
1. Check inductor Isat vs. regulator max current limit and ILpeak vs. min current limit.
2. Check switch-node area, hot-loop inductance, and expected U1/L1 temperature rise.
3. Check multi-pin connector current sharing and single-pin overload threshold.
List only findings that could invalidate current pass assumptions, plus the minimal first-article bench test to close each risk.
```

## 4. Recommended KiCad 10 Plugins

- **KiKit** (`https://github.com/yaqwsx/KiKit`): Python CLI and KiCad PCM GUI for repeatable panelization, process rails, mousebites, V-cuts, tooling holes, and fiducials written directly into `Edge.Cuts`.
- **JLCPCB Tools by Bouni** (`https://github.com/Bouni/kicad-jlcpcb-tools`): KiCad PCM plugin to search LCSC parts, assign C-numbers, and persist per-footprint rotation offsets in a project database.
- **Fabrication Toolkit by bennymeg** (`https://github.com/bennymeg/Fabrication-Toolkit`): KiCad PCM and CLI plugin for one-click JLCPCB Gerber/BOM/CPL export, with `User.1` V-cut and `User.2` alternate production outline support.
- **Interactive HTML BOM (iBom)** (`https://github.com/openscopeproject/InteractiveHtmlBom`): KiCad PCM plugin (KiCad 10 compatible) generating an offline interactive HTML board viewer with component/net highlighting and pin-1 markers for inspection and rework.
