# JLC M.2 Socket Alternate Screen

This document screens JLCPCB-native M.2 M-key 4.2 mm socket candidates against the current TE `1-2199230-5` / LCSC `C590854` footprint.

It does not lock `J2`. It decides which JLC candidate deserves footprint overlay and mechanical verification first. The first actual overlay audit is recorded in `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`.

## 1. Baseline

Current PCB `J2` uses the UMAX `91302-42-067RDM` / JLCPCB `C601195` production-candidate footprint for review placement.

Known issue:

- The local EasyEDA data for `C590854` exists and generated the current candidate footprint.
- The local `C590854` metadata shows stock `0`.
- Therefore `C590854` is useful as a geometry reference, but it should not be treated as a JLC-first production sourcing lock.

## 2. Candidate Screen

| Rank | Candidate | JLCPCB / LCSC Part | Local Library Data | Why It Matters | Concern |
| --- | --- | --- | --- | --- | --- |
| 1 | UMAX `91302-42-067RDM` | `C601195` | `datasheets/easyeda/C601195.raweasy.json`, `datasheets/easyeda/C601195.bettereasy.json`; drawing `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | 4.2 mm / 67P / M-key JLC candidate with local stock/price fields; its missing pad pattern matches the current TE/LCSC M-key footprint, and the downloaded drawing confirms `42 = 4.2 mm`, `067 = 67 contacts`, and key-ID option `M`. | EasyEDA package title is `CONN-SMD_91302-32-067RDM`, while the part is `91302-42-067RDM`; the drawing makes this likely a library naming/reuse warning, but JLC BOM/CPL preview still needs to accept it. |
| Paused | SOFNG `PCIE-67P42H` | `C19188865` | `datasheets/easyeda/C19188865.raweasy.json`, `datasheets/easyeda/C19188865.bettereasy.json` | 4.2 mm / 67P / M-key JLC candidate by page/package name. | Downloaded footprint missing pad numbers `12-19`, while the current M-key footprint misses `59-66`; do not use until key orientation and footprint are reconciled. |
| Reference | TE `1-2199230-5` | `C590854` | `datasheets/easyeda/C590854_components.json` | Already placed in the PCB and visually reviewed. | Local stock metadata is `0`; TE drawing and sourcing path still need confirmation. |

## 3. Current Recommendation

Use `C601195` as the placed JLC-native `J2` socket candidate because its downloaded footprint's missing-pad pattern matches the current TE/LCSC M-key footprint and its downloaded drawing confirms the intended 4.2 mm / 67-contact / M-key family.

Keep `C19188865` paused even though its name looks attractive, because the downloaded footprint's key-gap pattern does not match the current M-key footprint.

Do not move the M.2 connector only for sourcing convenience. The connector position must still respect the DXF silhouette, 2280 retention geometry, SSD body keepout, PCIe routing escape, and user-visible discussion layout.

## 4. Required Checks Before Locking J2

1. Confirm front/back card insertion side and pin-1 orientation in the substituted PCB.
2. Confirm paste mask behavior for fine-pitch pads and large mechanical tabs.
3. Use JLC BOM/CPL preview to confirm that the `91302-32` EasyEDA package-title warning does not break assembly mapping for `C601195`.
4. Confirm the actual connector's insertion side and pin-1 orientation before BOM lock.
5. Keep the TE/C590854 footprint as a geometry fallback, not the preferred JLC sourcing path.

## 5. References

- JLC/EasyEDA library data audit: `PCIe_to_M2_JLC_LIBRARY_DATA_AUDIT.md`
- JLC M.2 socket overlay audit: `PCIe_to_M2_JLC_M2_SOCKET_OVERLAY_AUDIT.md`
- Current M.2 footprint audit: `PCIe_to_M2_M2_FOOTPRINT_AUDIT.md`
- Local UMAX/JLC drawing: `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf`
- JLCPCB `C19188865` / SOFNG `PCIE-67P42H`: https://jlcpcb.com/partdetail/SOFNG-PCIE67P42H/C19188865
- JLCPCB `C601195` / UMAX `91302-42-067RDM`: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- LCSC `C590854` / TE `1-2199230-5`: https://www.lcsc.com/product-detail/C590854.html
