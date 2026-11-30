// Builds the fuelscape final presentation (10 slides, warm-stone light theme).
const path = require("path");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("/home/robert/.claude/skills/synced/d9be68aa-b201-44a2-9fa4-09244ef373a9_3927c548-56af-4f6f-800b-9d8ba4fb5450/pptx/scripts/apply_theme.js");

const FIGS = path.join(__dirname, "figs");
const OUT = path.join(__dirname, "fuelscape-final-slides.pptx");

const THEME = {
  name: "Warm Stone",
  headFontFace: "Cambria",
  bodyFontFace: "Calibri",
  colors: {
    dk1: "2A2A28", lt1: "F6F4F0", dk2: "4A6274", lt2: "E7E3DC",
    accent1: "4A6274", accent2: "6B6660", accent3: "2A78D6", accent4: "EB6834",
    accent5: "5E8C61", accent6: "B5483A", hlink: "4A6274", folHlink: "6B6660",
  },
};
const WHITE = "FFFFFF";
const MONO = "Courier New";

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.33 x 7.5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "fuelscape: a Python package for wildfire fuel and burn-severity layers";
pres.author = "Robert Ashe";
const C = pres.SchemeColor;

const W = 13.33;
const MARGIN = 0.6;
const CONTENT_W = W - 2 * MARGIN;

pres.defineSlideMaster({
  title: "TITLE_SLIDE",
  background: { color: THEME.colors.lt1 },
  objects: [],
});
pres.defineSlideMaster({
  title: "CONTENT",
  background: { color: THEME.colors.lt1 },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: MARGIN, y: 0.42, w: CONTENT_W, h: 0.9,
        fontSize: 32, bold: true, color: C.text1, align: "left", valign: "middle", margin: 0 }, text: "" } },
    { text: { text: "fuelscape  ·  GEOG 582  ·  Fall 2026", options: { x: MARGIN, y: 7.0, w: 6, h: 0.3,
        fontSize: 10, color: C.accent2, margin: 0 } } },
  ],
  slideNumber: { x: W - MARGIN - 0.6, y: 7.0, w: 0.6, h: 0.3, fontSize: 10, color: C.accent2, align: "right" },
});

// ---------- helpers ----------
function card(slide, x, y, w, h, name, fill) {
  slide.addShape(pres.ShapeType.roundRect, { x, y, w, h, rectRadius: 0.08, objectName: name,
    fill: { color: fill || WHITE }, line: { color: THEME.colors.lt2, width: 0.75 } });
}
function picture(slide, file, x, y, w, h, alt) {
  slide.addImage({ path: path.join(FIGS, file), x, y, w, h, altText: alt, objectName: alt });
}
function text(slide, value, opts) {
  slide.addText(value, Object.assign({ isTextBox: true, margin: 0, color: C.text1, valign: "top" }, opts));
}
function stepCircle(slide, n, x, y) {
  slide.addShape(pres.ShapeType.ellipse, { x, y, w: 0.44, h: 0.44, fill: { color: C.text2 }, line: { color: C.text2 },
    objectName: "Step " + n + " marker" });
  slide.addText(String(n), { isTextBox: true, x, y, w: 0.44, h: 0.44, margin: 0, align: "center", valign: "middle",
    fontSize: 15, bold: true, color: WHITE, objectName: "Step " + n + " number" });
}
function stat(slide, number, label, x, y, w, size) {
  text(slide, number, { x, y, w, h: 0.62, fontSize: size || 32, bold: true, color: C.text2, fontFace: THEME.headFontFace,
    objectName: "Stat " + label });
  text(slide, label, { x, y: y + 0.64, w, h: 0.5, fontSize: 12, color: C.accent2, objectName: "Stat label " + label });
}
function notes(points, script) {
  const lines = ["TALKING POINTS"];
  for (const p of points) lines.push("- " + p);
  lines.push("", "SCRIPT", script);
  return lines.join("\n");
}

// ================= Slide 1: title =================
pres.addSection({ title: "The package" });
{
  const s = pres.addSlide({ masterName: "TITLE_SLIDE", sectionTitle: "The package" });
  text(s, "fuelscape", { x: 0.8, y: 1.45, w: 5.6, h: 1.1, fontSize: 60, bold: true, fontFace: THEME.headFontFace,
    valign: "middle", objectName: "Title" });
  text(s, "A Python package that turns lidar and satellite imagery into wildfire fuel and burn-severity layers",
    { x: 0.8, y: 2.75, w: 5.5, h: 1.75, fontSize: 22, color: C.text2, objectName: "Subtitle" });
  text(s, "Robert Ashe", { x: 0.8, y: 4.75, w: 5.5, h: 0.4, fontSize: 18, bold: true, objectName: "Author" });
  text(s, "GEOG 582 final project  ·  Fall 2026\nSan Diego State University",
    { x: 0.8, y: 5.17, w: 5.5, h: 0.7, fontSize: 15, color: C.accent2, objectName: "Course" });
  text(s, "Built with AI assistance (Claude) for planning, coding, testing and review, under my direction.",
    { x: 0.8, y: 6.3, w: 5.5, h: 0.55, fontSize: 12, italic: true, color: C.accent2, objectName: "AI disclosure" });
  card(s, 6.85, 0.75, 5.9, 5.95, "Title figure card");
  picture(s, "example_buildings.png", 7.0, 0.95, 5.6, 5.32,
    "Map from the package: canopy height with destroyed and surviving buildings in the test area");
  text(s, "Output of the package's worked example: canopy height, with buildings by outcome",
    { x: 7.0, y: 6.3, w: 5.6, h: 0.3, fontSize: 11, color: C.accent2, align: "center", objectName: "Title figure caption" });
  s.addNotes(notes([
    "fuelscape is a Python package: lidar and satellite imagery in, fuel and burn-severity layers out.",
    "Built around the August 1, 2026 Spokane fires. Spokane is my hometown.",
    "The talk is about the package and how it is used. A brief look at results comes near the end.",
    "AI disclosure is on the slide: Claude assisted with planning, coding, testing and review.",
  ], "My project is a Python package called fuelscape. It takes two kinds of public data, airborne lidar and satellite imagery, and turns them into map layers that describe wildfire fuel and burn severity. I built it around three fires that burned into Spokane, Washington, on August 1st of this year. Spokane is my hometown, so this one is personal. Most of this talk is about the package itself: what it does, how it is organized, and how you run it. Near the end I will show a brief first look at what it found. I also want to say up front that I used an AI assistant, Claude, to help plan, write, test and review the code, under my direction."));
}

// ================= Slide 2: the problem =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The package" });
  s.addText("Three fires, and no tool to connect the data", { placeholder: "title" });
  stat(s, "3", "fires on one afternoon", 0.6, 1.6, 1.6);
  stat(s, "9,932", "acres burned", 2.35, 1.6, 1.7);
  stat(s, "950", "structures destroyed", 4.2, 1.6, 1.8);
  text(s, [
    { text: "On August 1, 2026, the Old Trails, Autumn Lane and Fairview fires burned into Spokane, Washington.",
      options: { bullet: true, breakLine: true } },
    { text: "Airborne lidar recorded the vegetation before the fires. Satellites and a building-by-building survey recorded the damage.",
      options: { bullet: true, breakLine: true } },
    { text: "Getting from one to the other takes many manual steps across several programs.",
      options: { bullet: true } },
  ], { x: 0.6, y: 3.05, w: 5.4, h: 2.75, fontSize: 16, paraSpaceAfter: 9, objectName: "Problem points" });
  text(s, "fuelscape automates that workflow in one Python package.",
    { x: 0.6, y: 5.9, w: 5.4, h: 0.75, fontSize: 18, bold: true, color: C.text2, objectName: "Problem takeaway" });
  card(s, 6.35, 1.55, 6.38, 5.2, "Severity map card");
  picture(s, "event_severity.png", 6.5, 1.7, 6.08, 4.24,
    "Map from the package: burn-severity classes with the three fire perimeters");
  text(s, "Burn-severity classes computed by the package, with the three fire perimeters. From left: Autumn Lane (top), Old Trails (bottom), Fairview (right).",
    { x: 6.55, y: 6.02, w: 5.98, h: 0.6, fontSize: 11, color: C.accent2, objectName: "Severity map caption" });
  s.addNotes(notes([
    "Three fires started within about three and a half hours on August 1, 2026.",
    "9,932 acres, about 950 structures destroyed, most of them homes.",
    "Lidar from 2019 and 2022 recorded the fuel before; imagery and a damage survey recorded what burned.",
    "No single tool goes from raw lidar to a statement about what burned. That is the GIS task the package automates.",
  ], "Here is the problem. On August 1st, three wildfires ignited within a few hours of each other around Spokane: Old Trails, Autumn Lane and Fairview. Together they burned almost ten thousand acres and destroyed about 950 structures, most of them homes. Two kinds of public data bracket that event. Lidar flown in 2019 and 2022 recorded the three-dimensional structure of the vegetation before the fires. Afterward, satellite imagery and a building-by-building damage survey recorded what burned. But there is no tool that connects the two. Going from a raw point cloud to a statement about what burned takes many manual steps in several programs. My package automates that workflow. The map on the right is one of its outputs: burn severity for all three fires."));
}

// ================= Slide 3: data =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The package" });
  s.addText("Five public datasets feed the package", { placeholder: "title" });
  const head = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: THEME.colors.dk2 } } });
  const first = (t) => ({ text: t, options: { bold: true } });
  const rows = [
    [head("Dataset"), head("Source"), head("What the package uses it for")],
    [first("Fire perimeters"), "National Interagency Fire Center", "Define the study area and the grid"],
    [first("Lidar point clouds (2019, 2022)"), "USGS 3D Elevation Program", "Measure fuel structure before the fires"],
    [first("Sentinel-2 imagery (before, after)"), "European Space Agency", "Measure burn severity"],
    [first("Structure damage survey"), "City of Spokane and Spokane County", "Label each building lost or surviving"],
    [first("Soil burn severity map"), "Washington Dept. of Natural Resources", "Check the burn-severity result"],
  ];
  s.addTable(rows, { x: MARGIN, y: 1.6, w: CONTENT_W, colW: [3.7, 4.0, 4.43], rowH: 0.58, fontSize: 15,
    color: THEME.colors.dk1, fill: { color: WHITE }, valign: "middle", margin: [0, 0.15, 0, 0.15],
    border: { type: "solid", pt: 0.75, color: THEME.colors.lt2 }, objectName: "Datasets table" });
  const facts = [
    ["Free and public", "No login is needed for any of the five."],
    ["Read from the cloud", "Only the lidar tiles that touch the study area are downloaded."],
    ["At full density", "3.8 billion lidar points read for the three fires, about 11 GB."],
  ];
  for (let i = 0; i < facts.length; i++) {
    const x = MARGIN + i * 4.11;
    card(s, x, 5.4, 3.91, 1.3, "Fact card " + (i + 1), THEME.colors.lt2);
    text(s, facts[i][0], { x: x + 0.2, y: 5.53, w: 3.5, h: 0.35, fontSize: 15, bold: true, objectName: "Fact title " + (i + 1) });
    text(s, facts[i][1], { x: x + 0.2, y: 5.9, w: 3.5, h: 0.7, fontSize: 13, objectName: "Fact text " + (i + 1) });
  }
  s.addNotes(notes([
    "Five datasets, each with one job. All are free and public.",
    "Lidar is the heavy one: read straight from the USGS cloud collections, only the tiles needed.",
    "The damage survey gives a label for every building: destroyed or not.",
    "The state soil burn severity map is used only as a check.",
  ], "The package works from five public datasets, and each has one job. The fire perimeters define the study area. The lidar point clouds, from the USGS 3D Elevation Program, measure the structure of the fuel before the fires. Two Sentinel-2 scenes, one before and one after, measure burn severity. A structure damage survey from the City of Spokane and Spokane County labels every building as lost or surviving. And a state soil burn severity map is used as a check on my own severity result. All of this is free, and none of it needs a login. The lidar is the heavy part. The package reads it straight from the cloud and downloads only the pieces that touch the study area. For the three fires that came to 3.8 billion points."));
}

// ================= Slide 4: package design =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "The package" });
  s.addText("One package: two sensor streams, shared utils", { placeholder: "title" });
  const LX = 0.6, LW = 8.0, GAP = 0.2, HALF = (LW - GAP) / 2;
  // entry points
  const entries = [["main.py", "worked example on a bundled test area"], ["run_spokane.py", "the full three-fire event"]];
  for (let i = 0; i < 2; i++) {
    const x = LX + i * (HALF + GAP);
    card(s, x, 1.6, HALF, 0.8, "Entry card " + entries[i][0]);
    text(s, [{ text: entries[i][0], options: { bold: true, fontFace: MONO, fontSize: 15, breakLine: true } },
             { text: entries[i][1], options: { fontSize: 12, color: C.accent2 } }],
      { x: x + 0.2, y: 1.68, w: HALF - 0.4, h: 0.66, valign: "middle", objectName: "Entry text " + entries[i][0] });
  }
  // subpackages
  const subs = [
    ["lidar/", "the point-cloud stream", [["ept.py", "read points from the cloud"], ["ground.py", "ground, height, slope"], ["metrics.py", "five fuel metrics"]]],
    ["optical/", "the imagery stream", [["stac.py", "find the scene files"], ["scene.py", "read bands, mask clouds"], ["indices.py", "NBR, dNBR, severity"]]],
  ];
  for (let i = 0; i < 2; i++) {
    const x = LX + i * (HALF + GAP);
    card(s, x, 2.6, HALF, 2.0, "Subpackage card " + subs[i][0]);
    text(s, [{ text: subs[i][0], options: { bold: true, fontFace: MONO, fontSize: 17, color: C.text2 } },
             { text: "   " + subs[i][1], options: { fontSize: 13, color: C.accent2 } }],
      { x: x + 0.2, y: 2.72, w: HALF - 0.4, h: 0.4, objectName: "Subpackage title " + subs[i][0] });
    const lines = [];
    subs[i][2].forEach((m, k) => {
      lines.push({ text: m[0], options: { fontFace: MONO, fontSize: 13, bold: true } });
      lines.push({ text: "   " + m[1], options: { fontSize: 13, breakLine: k < 2 } });
    });
    text(s, lines, { x: x + 0.2, y: 3.25, w: HALF - 0.4, h: 1.25, paraSpaceAfter: 6, objectName: "Subpackage modules " + subs[i][0] });
  }
  // top-level modules
  card(s, LX, 4.8, LW, 0.85, "Top-level modules card");
  text(s, [{ text: "fires  ·  buildings  ·  analysis  ·  figures  ·  workflow", options: { fontFace: MONO, fontSize: 14, bold: true, breakLine: true } },
           { text: "top-level modules that join the two streams into tables and maps", options: { fontSize: 12, color: C.accent2 } }],
    { x: LX + 0.2, y: 4.88, w: LW - 0.4, h: 0.7, valign: "middle", objectName: "Top-level modules text" });
  // utils
  card(s, LX, 5.85, LW, 0.85, "Utils card", THEME.colors.lt2);
  text(s, [{ text: "utils/", options: { fontFace: MONO, fontSize: 15, bold: true, color: C.text2 } },
           { text: "   grid  ·  crs  ·  raster  ·  download  ·  plotting  ·  save", options: { fontFace: MONO, fontSize: 13, breakLine: true } },
           { text: "shared by both streams: written once, used everywhere", options: { fontSize: 12, color: C.accent2 } }],
    { x: LX + 0.2, y: 5.93, w: LW - 0.4, h: 0.7, valign: "middle", objectName: "Utils text" });
  // right column
  const points = [
    ["Shared behavior lives in utils", "The grid, reprojection, file reading and saving exist once. Neither subpackage repeats them."],
    ["Deliberately plain code", "Ordinary functions, one small class, simple loops, and almost no error handling."],
    ["Tested", "70 tests. One checks that the worked example and the full pipeline give the same layers."],
  ];
  let y = 1.6;
  for (let i = 0; i < points.length; i++) {
    text(s, points[i][0], { x: 9.0, y, w: 3.73, h: 0.35, fontSize: 16, bold: true, objectName: "Design point title " + (i + 1) });
    text(s, points[i][1], { x: 9.0, y: y + 0.4, w: 3.73, h: 1.15, fontSize: 14, objectName: "Design point text " + (i + 1) });
    y += 1.72;
  }
  s.addNotes(notes([
    "Two subpackages, one per sensor: lidar and optical. This was Dr. Nara's suggestion.",
    "Behavior both need (the shared grid, reprojection, reading and writing layers, saving) lives in utils.",
    "Top-level modules join the streams: fires, buildings, analysis, figures, workflow.",
    "Two entry points: main.py is the worked example; run_spokane.py runs all three fires.",
    "Kept deliberately simple; 70 tests.",
  ], "This is how the package is organized. There are two subpackages, one for each sensor. The lidar subpackage reads point clouds from the cloud, builds a ground surface, and computes the fuel metrics. The optical subpackage finds the two satellite scenes, reads their bands, and computes burn severity. Anything both of them need is written once in a utils subpackage: the shared grid, coordinate reprojection, reading and writing layers, cached downloads, plotting and saving. Above those sit a few top-level modules that join the two streams, for example the building footprints and the tables. There are two ways in. main.py is a worked example on a small bundled test area, and run_spokane.py runs the full three-fire event. I kept the code deliberately plain: ordinary functions, one small class, simple loops. And there are 70 tests."));
}

// ================= Slide 5: lidar stream =================
pres.addSection({ title: "How it works" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "How it works" });
  s.addText("Lidar: from raw points to fuel layers", { placeholder: "title" });
  const steps = [
    ["Read", "Download only the cloud tiles that touch a 500 m tile of the study area."],
    ["Ground", "Build a 1 m ground surface from the points classified as ground."],
    ["Height", "Subtract it, so every point has a height above ground."],
    ["Metrics", "Summarize the heights in each 20 m cell: five fuel metrics, plus slope."],
  ];
  let y = 1.65;
  for (let i = 0; i < steps.length; i++) {
    stepCircle(s, i + 1, 0.6, y);
    text(s, steps[i][0], { x: 1.22, y: y - 0.02, w: 3.4, h: 0.4, fontSize: 17, bold: true, valign: "middle", objectName: "Lidar step title " + (i + 1) });
    text(s, steps[i][1], { x: 1.22, y: y + 0.42, w: 3.4, h: 0.75, fontSize: 14, objectName: "Lidar step text " + (i + 1) });
    y += 1.28;
  }
  card(s, 4.95, 1.55, 7.78, 3.75, "Cross-section card");
  picture(s, "cross_section.png", 5.1, 1.68, 7.48, 3.28, "Cross-section of real lidar points from the test area, with the height bands behind each fuel metric");
  text(s, "Real points from the test area: a 4 m wide strip, 140 m long, after height normalization",
    { x: 5.1, y: 4.97, w: 7.48, h: 0.28, fontSize: 11, color: C.accent2, align: "center", objectName: "Cross-section caption" });
  const metrics = ["canopy height", "canopy cover", "canopy base height", "ladder fuel density", "understory density"];
  const chipW = (7.78 - 4 * 0.14) / 5;
  for (let i = 0; i < metrics.length; i++) {
    const x = 4.95 + i * (chipW + 0.14);
    card(s, x, 5.55, chipW, 0.62, "Metric chip " + metrics[i], THEME.colors.lt2);
    text(s, metrics[i], { x, y: 5.55, w: chipW, h: 0.62, fontSize: 11, bold: true, align: "center", valign: "middle", objectName: "Metric name " + metrics[i] });
  }
  text(s, "Points on building footprints are dropped first, so roofs do not count as canopy.",
    { x: 4.95, y: 6.33, w: 7.78, h: 0.32, fontSize: 13, color: C.accent2, objectName: "Roof note" });
  s.addNotes(notes([
    "Four steps: read, ground, height, metrics.",
    "The collections are huge; the reader walks the cloud index and fetches only what a tile needs.",
    "Height above ground is what makes the points comparable across terrain.",
    "The picture is real data from the test area. The bands show which heights feed which metric.",
    "Five fuel metrics per 20 m cell, plus elevation, slope and aspect.",
  ], "Here is the lidar stream, in four steps. First, read. The collections hold billions of points, so the package walks the cloud index and downloads only the pieces that touch one 500 meter tile at a time. Second, it builds a ground surface on a one meter grid from the points that are classified as ground. Third, it subtracts that surface, so every point has a height above the ground. Fourth, it summarizes those heights in every 20 meter cell. The picture on the right is real data from the test area: a thin strip of points seen from the side. You can see individual trees. The shaded bands show which heights feed which metric: the canopy above two meters, ladder fuel from one to four meters, and understory from half a meter to two. That gives five fuel metrics per cell, plus slope from the ground surface."));
}

// ================= Slide 6: imagery + buildings =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "How it works" });
  s.addText("Imagery and buildings: what burned, and where", { placeholder: "title" });
  // left: burn severity
  text(s, "Burn severity from two satellite scenes", { x: 0.6, y: 1.55, w: 5.85, h: 0.4, fontSize: 19, bold: true, color: C.text2, objectName: "Severity header" });
  text(s, "Two cloud-free Sentinel-2 scenes, July 27 and September 20. The Normalized Burn Ratio drops where vegetation burned, and that drop (dNBR) puts each 20 m cell in a severity class.",
    { x: 0.6, y: 2.02, w: 5.85, h: 0.85, fontSize: 14, objectName: "Severity text" });
  card(s, 0.6, 3.0, 5.85, 3.75, "dNBR card");
  picture(s, "example_dnbr.png", 0.72, 3.12, 3.69, 3.5, "Map from the package: dNBR in the test area");
  text(s, "dNBR in the test area, as the package draws it. Darker red is a larger drop.",
    { x: 4.55, y: 3.12, w: 1.75, h: 3.5, fontSize: 12, color: C.accent2, valign: "middle", objectName: "dNBR caption" });
  // right: rings
  text(s, "Fuel in rings around each building", { x: 6.88, y: 1.55, w: 5.85, h: 0.4, fontSize: 19, bold: true, color: C.text2, objectName: "Rings header" });
  text(s, "For every building: the same five fuel metrics within 10 m, from 10 to 30 m, and from 30 to 100 m of its footprint, plus the distance to its neighbors. The damage survey labels each one lost or surviving.",
    { x: 6.88, y: 2.02, w: 5.85, h: 0.85, fontSize: 14, objectName: "Rings text" });
  card(s, 6.88, 3.0, 5.85, 3.75, "Rings card");
  picture(s, "rings.png", 7.0, 3.12, 3.5, 3.5, "Diagram: lidar points colored by height around one destroyed building, with rings at 10, 30 and 100 m from its footprint");
  text(s, "One destroyed building (orange), lidar points colored by height, and its three rings.",
    { x: 10.68, y: 3.12, w: 1.9, h: 3.5, fontSize: 12, color: C.accent2, valign: "middle", objectName: "Rings caption" });
  s.addNotes(notes([
    "Burn severity: before and after Sentinel-2 scenes, Normalized Burn Ratio, difference (dNBR), severity classes.",
    "Checked against the state's soil burn severity map for Autumn Lane: the classes line up in order.",
    "Buildings: dNBR is unreliable in neighborhoods, so buildings use the damage survey instead.",
    "For every building: the five fuel metrics in three rings measured from the footprint's edge, plus spacing.",
  ], "The second stream is the imagery. The package takes two cloud-free Sentinel-2 scenes, one from July 27th and one from September 20th. It computes the Normalized Burn Ratio for each. That ratio drops where vegetation burned, and the size of the drop, called dNBR, puts each 20 meter cell into a burn severity class. I checked that result against the state's soil burn severity map, and the classes line up in order. Satellite severity is not reliable inside neighborhoods, though, so for buildings the package uses the damage survey. Around every building footprint it measures the same five fuel metrics in three rings: within 10 meters, 10 to 30, and 30 to 100. The diagram shows one destroyed home in orange, with the lidar points around it colored by height. The package also records how close the neighboring buildings are."));
}

// ================= Slide 7: main.py =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "How it works" });
  s.addText("python main.py runs the whole example offline", { placeholder: "title" });
  card(s, 0.6, 1.55, 7.75, 3.3, "Code card");
  text(s, "main.py  (the run_example function, comments shortened)", { x: 0.8, y: 1.63, w: 7.35, h: 0.28, fontSize: 11, color: C.accent2, objectName: "Code label" });
  const code = [
    ["def run_example(out_dir):", false],
    ["    # 1. Study area: the fire, its buildings, the grid", true],
    ["    fires, buildings, in_fire, grid = study_area()", false],
    ["    # 2. Lidar: fuel and terrain layers", true],
    ["    lidar, points = lidar_layers(grid, buildings)", false],
    ["    # 3. Imagery: burn severity", true],
    ["    burn = burn_severity(grid)", false],
    ["    # 4. Cells: fuel, slope and burn severity of each cell", true],
    ["    cells = cell_measures(lidar, burn, buildings, fires, grid)", false],
    ["    # 5. Buildings: fuel in rings around each one, and spacing", true],
    ["    building_rows = building_measures(points, buildings, in_fire, ...)", false],
    ["    # 6. Save the layers, the tables and the maps", true],
    ["    save_results(out_dir, grid, fires, lidar, ..., building_rows, in_fire)", false],
    ["    # 7. Rank correlations of fuel with what burned", true],
    ["    correlate_fuel_with_outcomes(cells, building_rows)", false],
  ];
  text(s, code.map((c, i) => ({ text: c[0], options: { fontFace: MONO, fontSize: 11, color: c[1] ? C.accent5 : C.text1, bold: !c[1] && i === 0, breakLine: i < code.length - 1 } })),
    { x: 0.8, y: 1.98, w: 7.4, h: 2.8, objectName: "Code excerpt" });
  const chips = [["Under a minute", "about 35 seconds on a laptop"], ["Offline", "the test area ships with the package"], ["11 layers, 12 maps, 2 tables", "written to output/example/"]];
  for (let i = 0; i < chips.length; i++) {
    const y = 1.55 + i * 1.15;
    card(s, 8.6, y, 4.13, 1.0, "Run fact card " + (i + 1), THEME.colors.lt2);
    text(s, chips[i][0], { x: 8.8, y: y + 0.12, w: 3.75, h: 0.4, fontSize: 17, bold: true, color: C.text2, objectName: "Run fact title " + (i + 1) });
    text(s, chips[i][1], { x: 8.8, y: y + 0.53, w: 3.75, h: 0.4, fontSize: 13, objectName: "Run fact text " + (i + 1) });
  }
  card(s, 0.6, 5.0, CONTENT_W, 1.75, "Output card");
  const out = [
    "$ python main.py",
    "Step 1 of 7: study area of 25 x 25 cells, 20 m each",
    "Step 2 of 7: 5,120,021 lidar points read; tallest canopy 29 m",
    "Step 3 of 7: 29% of cells burned at moderate or high severity",
    "Step 4 of 7: 266 cells in the fire, leaving out footprints and water",
    "Step 5 of 7: rings around 166 buildings; 89 destroyed, 69 undamaged, 8 other",
    "Step 6 of 7: saved 11 layers, 12 maps and 2 tables",
    "Step 7 of 7: rank correlations (Spearman, -1 to 1)",
  ];
  text(s, out.map((t, i) => ({ text: t, options: { fontFace: MONO, fontSize: 11, bold: i === 0, color: i === 0 ? C.text2 : C.text1, breakLine: i < out.length - 1 } })),
    { x: 0.8, y: 5.1, w: CONTENT_W - 0.4, h: 1.55, objectName: "Printed output" });
  s.addNotes(notes([
    "main.py is a worked example: seven numbered steps, each a call into the package.",
    "It runs on a 500 m test area inside Old Trails that ships with the package: 89 destroyed and 69 surviving buildings.",
    "No internet needed; about 35 seconds.",
    "It prints one line per step and writes layers, maps and two tables.",
    "Step 7 prints a short list of correlations after its header line; that list is on the next slide in words.",
  ], "So how do you use it? You run python main.py. That file is a worked example in seven numbered steps, and each step is a call into the package. Step one sets up the study area. Step two turns the lidar into fuel and terrain layers. Step three turns the imagery into burn severity. Steps four and five build two tables, one row per grid cell and one row per building. Step six saves everything, and step seven prints a few correlations. It runs on a small test area that ships with the package, a 500 meter square inside the Old Trails fire, so it needs no internet and finishes in about 35 seconds. At the bottom is some of what it prints: five million lidar points read, 29 percent of cells burned at moderate or high severity, and 166 buildings, 89 of them destroyed."));
}

// ================= Slide 8: full event + brief results =================
pres.addSection({ title: "Results and next steps" });
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results and next steps" });
  s.addText("All three fires, and a first look at results", { placeholder: "title" });
  card(s, 0.6, 1.55, 5.75, 5.2, "Old Trails map card");
  picture(s, "old_trails_buildings.png", 0.75, 1.68, 5.45, 4.93, "Map from the package: Old Trails canopy height with destroyed and surviving buildings");
  const stats = [["278", "lidar tiles"], ["3.8", "billion lidar points"], ["95,817", "grid cells"], ["1,623", "buildings"]];
  for (let i = 0; i < stats.length; i++) stat(s, stats[i][0], stats[i][1], 6.7 + i * 1.55, 1.55, 1.45, 28);
  text(s, "What the tables show", { x: 6.7, y: 2.95, w: 6.03, h: 0.38, fontSize: 17, bold: true, objectName: "Results header" });
  text(s, [
    { text: "Fuel near the ground went with burn severity in all three fires (rank correlation 0.17 to 0.38).", options: { bullet: true, breakLine: true } },
    { text: "For buildings, fuel added a little to spacing alone in telling lost from surviving (AUC 0.60 against 0.53, where 0.5 is chance).", options: { bullet: true } },
  ], { x: 6.7, y: 3.4, w: 6.03, h: 1.7, fontSize: 15, paraSpaceAfter: 8, objectName: "Results points" });
  card(s, 6.7, 5.3, 6.03, 1.45, "Wind limitation card", THEME.colors.lt2);
  text(s, "Wind was not modelled", { x: 6.92, y: 5.45, w: 5.6, h: 0.38, fontSize: 17, bold: true, color: C.accent6, objectName: "Limitation title" });
  text(s, "Winds of 15 to 30 mph drove these fires. These numbers show association only. They cannot say what will burn.",
    { x: 6.92, y: 5.88, w: 5.6, h: 0.75, fontSize: 15, objectName: "Limitation text" });
  s.addNotes(notes([
    "The same code scaled to all three fires: 278 tiles, 3.8 billion points, about two hours with the fires in parallel.",
    "Map: Old Trails. Orange is destroyed, blue is surviving, gray is canopy height.",
    "Cells: ladder fuel and understory density correlate with burn severity, 0.17 to 0.38, same sign in every fire.",
    "Buildings: a model fitted on two fires and scored on the third. Fuel plus spacing 0.60 AUC; spacing alone 0.53. Weak.",
    "Say the limitation plainly: wind was not modelled, so this is association, not prediction.",
  ], "The same package then ran on all three fires: 278 tiles and 3.8 billion lidar points, which took about two hours. The map is the Old Trails fire. Gray is canopy height, orange buildings were destroyed, and blue ones survived. Now a first, brief look at what the tables show. For vegetated land, the fuel near the ground, ladder fuel and understory, went with burn severity in all three fires, with rank correlations between 0.17 and 0.38. For buildings, I fitted a simple model on two fires and scored it on the third. Fuel added a little beyond building spacing alone, but the score is only 0.60, where 0.5 is a coin flip. And there is a large caveat. Wind drove these fires, at 15 to 30 miles per hour, and wind is not in this analysis. So these numbers show association only. They cannot predict what will burn."));
}

// ================= Slide 9: future work =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results and next steps" });
  s.addText("Next: a weather package that plugs in", { placeholder: "title" });
  text(s, "Already in place for it", { x: 0.6, y: 1.55, w: 5.5, h: 0.4, fontSize: 19, bold: true, color: C.text2, objectName: "Ready header" });
  text(s, [
    { text: "Every layer is a GeoTIFF on one shared 20 m grid.", options: { bullet: true, breakLine: true } },
    { text: "Both tables carry an id column to join wind onto.", options: { bullet: true, breakLine: true } },
    { text: "Elevation, slope and aspect are written with the fuel layers.", options: { bullet: true, breakLine: true } },
    { text: "The fire table records each ignition time and point.", options: { bullet: true, breakLine: true } },
    { text: "Ring summaries can be limited to one side, such as upwind.", options: { bullet: true } },
  ], { x: 0.6, y: 2.05, w: 5.5, h: 2.85, fontSize: 15, paraSpaceAfter: 8, objectName: "Ready points" });
  text(s, "What the wind records already show", { x: 6.6, y: 1.55, w: 6.13, h: 0.4, fontSize: 19, bold: true, color: C.text2, objectName: "Wind header" });
  const head = (t) => ({ text: t, options: { bold: true, color: WHITE, fill: { color: THEME.colors.dk2 } } });
  const first = (t) => ({ text: t, options: { bold: true } });
  s.addTable([
    [head("Fire"), head("Wind blowing toward"), head("Fire spread toward")],
    [first("Old Trails"), "Northeast", "Northeast"],
    [first("Autumn Lane"), "East-northeast to east", "East"],
    [first("Fairview"), "Northeast to east", "East-southeast"],
  ], { x: 6.6, y: 2.05, w: 6.13, colW: [1.63, 2.5, 2.0], rowH: 0.5, fontSize: 14, color: THEME.colors.dk1,
    fill: { color: WHITE }, valign: "middle", margin: [0, 0.12, 0, 0.12],
    border: { type: "solid", pt: 0.75, color: THEME.colors.lt2 }, objectName: "Wind table" });
  text(s, "Hourly records from four airports around Spokane, August 1: sustained 15 to 30 mph, gusts 25 to 40 mph. Two of the three fires line up with the wind.",
    { x: 6.6, y: 4.15, w: 6.13, h: 0.75, fontSize: 12, color: C.accent2, objectName: "Wind caption" });
  // flow
  const flow = [
    ["fuelscape", "fuel, terrain and burn-severity layers; cell and building tables"],
    ["weather package", "wind speed and direction for each fire and hour, on the same grid"],
    ["the next question", "was the fuel upwind of a building the fuel that mattered?"],
  ];
  const FW = 3.6, FG = (CONTENT_W - 3 * FW) / 2;
  for (let i = 0; i < flow.length; i++) {
    const x = MARGIN + i * (FW + FG);
    card(s, x, 5.2, FW, 1.5, "Flow card " + (i + 1), i === 1 ? THEME.colors.lt2 : WHITE);
    text(s, flow[i][0], { x: x + 0.2, y: 5.32, w: FW - 0.4, h: 0.38, fontSize: 16, bold: true, color: C.text2, objectName: "Flow title " + (i + 1) });
    text(s, flow[i][1], { x: x + 0.2, y: 5.74, w: FW - 0.4, h: 0.9, fontSize: 13, objectName: "Flow text " + (i + 1) });
    if (i < flow.length - 1) {
      s.addShape(pres.ShapeType.rightArrow, { x: x + FW + 0.1, y: 5.78, w: FG - 0.2, h: 0.34, fill: { color: C.accent2 }, line: { color: C.accent2 }, objectName: "Flow arrow " + (i + 1) });
    }
  }
  s.addNotes(notes([
    "Weather, and wind above all, is the missing piece. Dr. Nara raised it at the consultation.",
    "I did not build it, but I designed the outputs so a weather package can plug in.",
    "Shared grid, id columns, terrain layers, ignition time and point, and a direction option on the rings.",
    "Station records already show the fires ran with the wind in two of three cases.",
    "Next question: is the fuel upwind of a building the fuel that matters?",
  ], "The obvious next step is weather, and wind above all. Dr. Nara raised this when I showed him the plan. I did not build a weather package, but I designed fuelscape so that one can plug in. Every layer is a GeoTIFF on the same 20 meter grid, so wind can be resampled onto it. Both tables carry an id column to join onto. The terrain layers that wind models need are already written. The fire table records when and where each fire started. And the ring summaries can be limited to one side of a building, such as the upwind side. I also pulled the hourly wind records for that day. For two of the three fires, the direction the wind was blowing matches the direction the fire spread. So the next question is a good one: was the fuel upwind of a building the fuel that mattered? Thank you. I am happy to take questions."));
}

// ================= Slide 10: optional live run =================
{
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: "Results and next steps" });
  s.addText("If time allows: a live run", { placeholder: "title" });
  card(s, 0.6, 1.55, 6.5, 1.35, "Command card", THEME.colors.lt2);
  text(s, [{ text: "pip install .", options: { fontFace: MONO, fontSize: 18, color: C.accent2, breakLine: true } },
           { text: "python main.py", options: { fontFace: MONO, fontSize: 28, bold: true, color: C.text2 } }],
    { x: 0.85, y: 1.63, w: 6.0, h: 1.2, valign: "middle", objectName: "Command" });
  const watch = [
    ["Seven lines print", "One for each step as it finishes, with a number that means something."],
    ["Results land in output/example/", "Three folders: layers, tables and figures."],
    ["Open the buildings map", "figures/canopy_height_buildings.png: the picture on the right."],
  ];
  let y = 3.2;
  for (let i = 0; i < watch.length; i++) {
    stepCircle(s, i + 1, 0.6, y);
    text(s, watch[i][0], { x: 1.22, y: y - 0.02, w: 5.85, h: 0.4, fontSize: 17, bold: true, valign: "middle", objectName: "Live step title " + (i + 1) });
    text(s, watch[i][1], { x: 1.22, y: y + 0.42, w: 5.85, h: 0.6, fontSize: 14, objectName: "Live step text " + (i + 1) });
    y += 1.15;
  }
  card(s, 7.45, 1.55, 5.28, 5.2, "Live run figure card");
  picture(s, "example_buildings.png", 7.6, 1.68, 4.98, 4.73, "Map written by the worked example: canopy height with buildings by outcome");
  text(s, "What the run writes", { x: 7.6, y: 6.43, w: 4.98, h: 0.26, fontSize: 11, color: C.accent2, align: "center", objectName: "Live run caption" });
  s.addNotes(notes([
    "Optional. Only if there is time after questions, or instead of them.",
    "Have a terminal open in the project folder with the environment active before the talk.",
    "Run: python main.py. It takes about 35 seconds to a minute and needs no internet.",
    "While it runs, read the step lines aloud. Then open output/example/figures/canopy_height_buildings.png.",
    "If anything goes wrong, slide 7 already shows the output.",
  ], "If we have a minute, I can run it live. I have a terminal open in the project folder. I type python main.py. Each of the seven steps prints one line as it finishes. Step two is the slow one, because that is where five million lidar points are read and turned into heights. When it finishes, the results are in a folder called output, example, with three subfolders for layers, tables and figures. I will open the buildings map, which is the same picture you see here, made just now on this laptop with no internet connection."));
}

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("wrote", OUT);
})();
