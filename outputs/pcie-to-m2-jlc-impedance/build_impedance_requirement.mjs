import fs from "node:fs/promises";
import { SpreadsheetFile, Workbook } from "@oai/artifact-tool";

const outputDir = new URL("./", import.meta.url).pathname;
const workbook = Workbook.create();
const sheet = workbook.worksheets.add("Impedance Requirement");
sheet.showGridLines = false;

sheet.getRange("A1:H1").merge();
sheet.getRange("A1").values = [["PCIe to M.2 - JLCPCB Controlled Impedance Requirement"]];
sheet.getRange("A2:H2").merge();
sheet.getRange("A2").values = [["Board: 4-layer, nominal 1.6 mm; selected stackup JLC04161H-1080 (actual approx. 1.5182 mm)"]];

sheet.getRange("A4:H6").values = [
  ["Signal Layer", "Reference Layer", "Type", "Target", "Trace Width", "Copper Gap", "Signals / Position", "Tolerance"],
  ["F.Cu (L1)", "In1.Cu (L2, GND)", "Edge-coupled differential", "85 ohm", "0.123 mm", "0.1524 mm", "All F.Cu coupled sections of REFCLK_P/N, PET0-3_P/N and PER0-3_P/N between J2 M.2 socket and J1 PCIe edge", "+/-10%"],
  ["B.Cu (L4)", "In2.Cu (L3, GND)", "Edge-coupled differential", "85 ohm", "0.123 mm", "0.1524 mm", "All B.Cu coupled sections of REFCLK_P/N, PET0-3_P/N and PER0-3_P/N between J2 M.2 socket and J1 PCIe edge", "+/-10%"],
];

sheet.getRange("A8:H8").merge();
sheet.getRange("A8").values = [["Manufacturing Notes"]];
sheet.getRange("A9:H12").merge(true);
sheet.getRange("A9:A12").values = [
  ["1. Keep the selected JLC04161H-1080 stackup and 1 oz outer / 0.5 oz inner copper."],
  ["2. In1.Cu and In2.Cu are continuous GND reference planes adjacent to the controlled outer-layer traces."],
  ["3. Short connector escape/taper sections may be narrower; control the long coupled 0.123/0.1524 mm runs identified above."],
  ["4. If production engineering changes trace width or spacing, provide the adjusted production file for confirmation before fabrication."],
];

sheet.getRange("A14:H14").merge();
sheet.getRange("A14").values = [["Source: PCIe_to_M2.kicad_pcb; formal routing audit dated 2026-08-18"]];

sheet.getRange("A1:H1").format = {
  fill: "#16324F",
  font: { bold: true, color: "#FFFFFF", size: 15 },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
sheet.getRange("A2:H2").format = {
  fill: "#DCE8F2",
  font: { color: "#16324F", italic: true },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
sheet.getRange("A4:H4").format = {
  fill: "#2E6F95",
  font: { bold: true, color: "#FFFFFF" },
  horizontalAlignment: "center",
  verticalAlignment: "center",
};
sheet.getRange("A5:H6").format = {
  fill: "#F4F7FA",
  verticalAlignment: "center",
  wrapText: true,
  borders: { preset: "inside", style: "thin", color: "#B8C7D3" },
};
sheet.getRange("A4:H6").format.borders = { preset: "outside", style: "thin", color: "#718596" };
sheet.getRange("A8:H8").format = {
  fill: "#D9485F",
  font: { bold: true, color: "#FFFFFF" },
};
sheet.getRange("A9:H12").format = {
  fill: "#FFF7E8",
  font: { color: "#3D4650" },
  wrapText: true,
};
sheet.getRange("A14:H14").format = {
  fill: "#E9EEF2",
  font: { color: "#52616B", italic: true },
};

sheet.getRange("A1:H14").format.verticalAlignment = "center";
sheet.getRange("A1:H14").format.wrapText = true;
sheet.getRange("A1:A14").format.columnWidth = 16;
sheet.getRange("B1:B14").format.columnWidth = 19;
sheet.getRange("C1:C14").format.columnWidth = 24;
sheet.getRange("D1:F14").format.columnWidth = 14;
sheet.getRange("G1:G14").format.columnWidth = 58;
sheet.getRange("H1:H14").format.columnWidth = 13;
sheet.getRange("A1:H1").format.rowHeight = 30;
sheet.getRange("A2:H2").format.rowHeight = 26;
sheet.getRange("A4:H4").format.rowHeight = 30;
sheet.getRange("A5:H6").format.rowHeight = 70;
sheet.getRange("A8:H8").format.rowHeight = 25;
sheet.getRange("A9:H12").format.rowHeight = 28;
sheet.getRange("A14:H14").format.rowHeight = 24;
sheet.freezePanes.freezeRows(4);

const inspect = await workbook.inspect({
  kind: "table",
  range: "Impedance Requirement!A1:H14",
  include: "values,formulas",
  tableMaxRows: 14,
  tableMaxCols: 8,
});
console.log(inspect.ndjson);

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A",
  options: { useRegex: true, maxResults: 50 },
  summary: "formula error scan",
});
console.log(errors.ndjson);

const preview = await workbook.render({
  sheetName: "Impedance Requirement",
  range: "A1:H14",
  scale: 1.5,
  format: "png",
});
await fs.writeFile(`${outputDir}/PCIe_to_M2_JLC_impedance_requirement_preview.png`, new Uint8Array(await preview.arrayBuffer()));

const output = await SpreadsheetFile.exportXlsx(workbook);
await output.save(`${outputDir}/PCIe_to_M2_JLC_impedance_requirement.xlsx`);
