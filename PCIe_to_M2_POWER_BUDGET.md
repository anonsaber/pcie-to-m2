# M.2 Module Power Budget

This document records the current +3.3 V power-budget reasoning for the first working prototype.

## Current Decision

- Keep the on-board +3.3 V rail target at `3 A`.
- The selected buck regulator is `AX3484ESA` / JLCPCB `C211632`.
- Do not reduce the design target to `2.5 A`, even if a specific M.2 MT7916 reference lists `2.5 A` as the minimum supply requirement.

## MT7916 Interpretation

The current MT7916 power understanding has two different evidence classes:

| Evidence | Mechanical / Interface Caveat | Power Information | Interpretation |
| --- | --- | --- | --- |
| User-provided correction for the intended M.2 PCIe version | Treated as closer to the intended target than the earlier mini PCIe reference. Exact user card datasheet still needed. | Max power about `9 W`; minimum supply requirement about `2.5 A`. | This makes the 3 A buck direction reasonable for a first prototype. |
| Public AsiaRF AW7916-AED M.2 AE-key MT7916 module page | Public source is M.2 AE-key, not the user-confirmed M-key card. Use only as a power-class reference. | `3.3 V +/-5%`, max power `9 W`, recommended `3 A`, minimum `2.5 A`. | Corroborates that a M.2 MT7916-class module can fit within a 3 A rail, with limited margin. |
| Earlier MT7916 mini PCIe-class references | Not the intended M.2 card form factor. | More conservative current guidance was seen. | Keep only as a conservative warning, not as the primary requirement. |

## Current Calculation

For a `9 W` module powered from `3.3 V`:

```text
I = P / V = 9 W / 3.3 V = 2.73 A
```

So a `3 A` rail leaves roughly:

```text
3.00 A - 2.73 A = 0.27 A
```

That is about `9%` current headroom before considering regulator tolerance, thermal derating, transient load, capacitor DC bias, and board copper temperature.

## Practical Consequence

- `3 A` is acceptable as the first-prototype target for the intended M.2 MT7916 direction.
- `3 A` is still not a large-margin universal rail.
- Full-load Wi-Fi transmit testing, startup testing, and AX3484ESA thermal checks remain required.
- This power budget does not prove that every high-power NVMe SSD will work.

## Design Rule For This Project

Use `3 A` as the first-prototype design target because it balances:

- the selected AX3484ESA / C211632 direction,
- the compact board area,
- the M.2 MT7916 power-class reference,
- the need to keep the PCB manufacturable and routeable.

If the first prototype browns out, overheats, or fails under burst load, revisit the buck layout, thermal copper, inductor current rating, output capacitance, and module choice before increasing the rail target.
