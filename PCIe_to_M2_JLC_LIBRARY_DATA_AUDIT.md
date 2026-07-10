# JLC / EasyEDA Library Data Audit

This document records JLCPCB/LCSC/EasyEDA library data that has been downloaded into the project for footprint and BOM screening.

It is not a final BOM lock. Stock, pricing, assembly class, pinout, and package drawings must still be rechecked during BOM/CPL upload.

## 1. Data Rule

- Prefer JLCPCB/LCSC parts that have a public JLCPCB/LCSC page, EasyEDA symbol/footprint data, datasheet or drawing access, and SMT assembly support.
- Treat local EasyEDA metadata as design evidence, not as live inventory.
- Treat a JLC page with no downloaded footprint data as a sourcing lead, not a footprint lock.
- Use Taobao, independent distributors, consignment, or hand assembly only when no acceptable JLCPCB/LCSC route exists.

## 2. Downloaded Local Library Data

| Function | Part | Local Data | Package In EasyEDA Data | Footprint Shape Summary | Metadata Note |
| --- | --- | --- | --- | --- | --- |
| Current J2 geometry reference | TE `1-2199230-5` / `C590854` | `datasheets/easyeda/C590854_components.json` | `PCIE-SMD_75P-P0.50_1-2199230-5` | 69 pads, 2 holes, 152 total shapes | Local data shows stock `0`; keep as geometry reference, not sourcing lock. |
| J2 alternate | UMAX `91302-42-067RDM` / `C601195` | `datasheets/easyeda/C601195.raweasy.json`, `datasheets/easyeda/C601195.bettereasy.json`; drawing `datasheets/umax/C601195_UMAX_91302-42-067RDM_lcsc.pdf` | `CONN-SMD_91302-32-067RDM` | 69 pads, 2 holes, 151 total shapes | Missing-pad pattern matches current M-key footprint; drawing confirms `91302-42`, 4.2 mm height, 67 contacts, and M-key option. Package-title mismatch is now a JLC preview warning, not a hard blocker. |
| J2 paused lead | SOFNG `PCIE-67P42H` / `C19188865` | `datasheets/easyeda/C19188865.raweasy.json`, `datasheets/easyeda/C19188865.bettereasy.json` | `PCIE-SMD_75P-P0.50_HYC01B-05NGFF-420` | 69 pads, 2 holes, 151 total shapes | Footprint missing-pad pattern does not match current M-key footprint; pause until key orientation is reconciled. |
| Buck alternate | Axelite `AX3484ESA` / `C211632` | `datasheets/easyeda/C211632.raweasy.json`, `datasheets/easyeda/C211632.bettereasy.json` | `ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP2.5` | 9 pads, 37 total shapes | Strong JLC-native 3 A / 23 V-class alternate with local footprint metadata. |
| Buck alternate | Fitipower `FR8209SPCTR` / `C248609` | `datasheets/easyeda/C248609.raweasy.json`, `datasheets/easyeda/C248609.bettereasy.json` | `ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP-1` | 9 pads, 33 total shapes | JLC-native 3 A alternate; electrical values likely differ from RT8296A. |
| Buck alternate | Silergy `SY8253AIC` / `C207641` | `datasheets/easyeda/C207641.raweasy.json`, `datasheets/easyeda/C207641.bettereasy.json` | `TSOT-23-8_L2.9-W1.6-P0.65-LS2.8-BL` | 8-pin-class footprint, 37 total shapes | Lower priority because the smaller package is less comfortable thermally for a 3 A rail. |
| MP2307 family lead | MPS `MP2307DN-LF-P` / `C6306034` | `datasheets/easyeda/C6306034.raweasy.json`, `datasheets/easyeda/C6306034.bettereasy.json` | `ESOP-8_L4.9-W3.9-P1.27-LS6.0-BL-EP-1` | 9 pads, 33 total shapes | Related MP2307 family JLC data exists. The earlier `C3040883` page remains useful, but the EasyEDA download tool did not find it in this pass. |

## 3. Consequences

- `J2` should not be locked to `C590854` for production unless stock/assembly risk is resolved.
- `C601195` is now the first practical JLC/EasyEDA-data candidate for `J2` because its key-gap/missing-pad pattern matches the current M-key footprint and the downloaded drawing supports the 4.2 mm / 67-contact / M-key identity.
- `C19188865` is paused because the downloaded footprint missing-pad pattern does not match the current M-key footprint, despite its attractive page/package name.
- The buck path now has JLC/EasyEDA data for `C211632`, `C248609`, `C207641`, and `C6306034`; this makes a JLC-native buck redesign feasible if we decide not to use RT8296A.
- RT8296A remains the electrical baseline because the user has tested it, but it is still a sourcing exception unless JLC global sourcing, consignment, or hand assembly is accepted.

## 4. Next Use

1. For `J2`, use `C601195` for the next controlled footprint-substitution test; keep `C19188865` paused until its key-gap mismatch is explained.
2. For buck, compare `AX3484ESA`, `FR8209SPCTR`, `SY8253AIC`, and `MP2307DN-LF-P` pin order against the current RT8296A nets before changing the schematic.
3. During BOM/CPL upload, recheck live stock and PCBA class; do not rely on the downloaded metadata alone.

## 5. References

- JLCPCB `C601195` UMAX M.2 socket: https://jlcpcb.com/partdetail/UMAX-91302_42067RDM/C601195
- JLCPCB `C19188865` SOFNG M.2 socket: https://jlcpcb.com/partdetail/SOFNG-PCIE67P42H/C19188865
- LCSC `C590854` TE M.2 socket: https://www.lcsc.com/product-detail/C590854.html
- JLCPCB `C211632` Axelite `AX3484ESA`: https://jlcpcb.com/partdetail/AxeliteTech-AX3484ESA/C211632
- JLCPCB `C248609` Fitipower `FR8209SPCTR`: https://jlcpcb.com/partdetail/245222-FR8209SPCTR/C248609
- JLCPCB `C207641` Silergy `SY8253AIC`: https://jlcpcb.com/partdetail/SilergyCorp-SY8253AIC/C207641
- JLCPCB `C6306034` MPS `MP2307DN-LF-P`: https://jlcpcb.com/partdetail/7253335-MP2307DN_LFP/C6306034
