# PCIe x4 to M.2 M-Key DRC Policy

## What DRC Means

DRC means Design Rule Check.

In KiCad, DRC checks whether the PCB violates board rules such as:

- copper-to-copper clearance
- solder-mask bridges
- copper-to-board-edge clearance
- shorts between different nets
- text and silkscreen manufacturability
- footprint/library consistency
- unconnected pads and nets

## Current Review-Stage Policy

The current project stage is a reviewable placement/mechanical PCB drawing, not a fully routed production PCB.

For this stage, these checks remain enabled:

- shorts
- copper clearance
- solder-mask bridge
- copper-to-board-edge clearance
- board outline validity
- text/silkscreen manufacturing checks
- hole and pad geometry checks

For this stage, these checks are intentionally ignored:

- `unconnected_items`
- `lib_footprint_mismatch`

Reason:

- The board is intentionally not fully routed yet, so unconnected pads are expected.
- The current footprints are review placeholders, not final vendor-verified footprints.

## Production-Stage Requirement

Before fabrication, this policy must change:

- Re-enable `unconnected_items`.
- Re-enable or resolve `lib_footprint_mismatch`.
- Replace review placeholders with final verified footprints.
- Route all nets.
- Run DRC again and reach 0 errors / 0 warnings, except any explicitly documented fabrication-approved edge-finger rule exceptions.
