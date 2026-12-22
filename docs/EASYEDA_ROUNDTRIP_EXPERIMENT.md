# EasyEDA Pro native round-trip experiment

Baseline is GitHub main `aed1f1d231839ce9ad854b326122704f74b655a9`. This experiment uses isolated copies and does not replace the production design or change provenance.

On 2026-12-22 EasyEDA Pro 4.1.128 `SYS_FileManager.getProjectFile` exported the single-board project as EPRO2. `importProjectByProjectFile` imported it as a separate EPRJ3 project. The import API documents that library import configuration is not preserved. All PCB record keys and JSON bodies matched the source, including all 141 vias, 41 teardrops and four filled pours. High-speed length, reference continuity and 45-degree audits passed. Native DRC on the imported single-board project returned zero schematic errors and warnings and passed PCB with zero violations and failed items. The schematic file was not byte-identical after import. A full schematic semantic or exported Gerber comparison has not been completed. Each CLI session was destroyed and the repository hygiene audit rerun.

The already-generated Route A panel was exported as EPRO2, imported separately and compared. All PCB record keys and bodies matched the original panel. The panel was not refilled. Native EPRO and EPRO2 panel files were each placed in a ZIP and uploaded at the JLC China order page. Both uploads completed but the order page reported that file parsing failed. No order was submitted from either attempt. The failure does not establish whether another export or upload format is accepted, or whether a migrated project qualifies for an EDA-only coupon.

| Uploaded file | SHA-256 | Result |
| --- | --- | --- |
| EPRO2 ZIP | `ca50dd86a638bfdfdab106bdd8bec7685b9ece82c5cb4b13ed3acd029b7ae74b` | Upload succeeded, order parser failed |
| EPRO ZIP | `77f2600dcc44950f4a1cc0c40f62e02b6d28afb5ec4b7b297157befbc985c0c0` | Upload succeeded, order parser failed |

Before relying on this conversion, obtain JLC guidance on the supported EasyEDA Pro upload workflow, parser failure, and coupon eligibility for a migrated design. Reproduce the panel from the approved source, compare native-exported Gerbers, verify schematic connectivity, complete online preview and maintain the existing manufacturing gates. The EDA coupon does not authorize changing file provenance. The prior order Y13 was cancelled without payment.

## Direct ZIP retry and published eligibility

An additional attempt renamed the native `.epro` archive itself to `native-panel-direct.zip` without nesting it inside another ZIP. Its SHA-256 is `414d9a21ae72457c0fddfdea16adc7f4f53ac722d025bcc232588984d81cf98a`. Upload succeeded, but the JLC China order page again reported `文件解析失败，请重新上传文件`. The earlier nested ZIP attempts do not establish whether their failures were due to the wrapper. The direct retry rules out that wrapper as the sole cause for this export. No order or coupon was submitted.

JLC's [free PCB rules](https://www.jlc.com/portal/server_guide_65083.html), updated 2026-11-17, state that EDA-only coupon designs must have the schematic and PCB drawn throughout in JLC EDA. Imported third-party library parts may be used when drawing from scratch, while importing another EDA PCB and modifying it is excluded. The same page lists single-board shipment and no impedance among the free manufacturing conditions. This project's imported KiCad design and its reviewed panel and impedance requirements therefore do not satisfy those published conditions as written. The coupon landing page and general guide may differ in detail. Confirm any exception with JLC rather than changing provenance or selecting incompatible manufacturing settings.
