const { execFileSync, spawnSync } = require("child_process");
const fs = require("fs");
const path = require("path");

function parseTimestamp(ts) {
  const parts = ts.trim().split(":").map(Number);
  if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
  if (parts.length === 2) return parts[0] * 60 + parts[1];
  return parts[0];
}

function secondsToTs(seconds) {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  return `${String(h).padStart(2, "0")}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function sanitizeFilename(name) {
  return name
    .replace(/[^\w\s\-]/g, "")
    .trim()
    .replace(/\s+/g, "_");
}

function getVideoDuration(inputFile) {
  const result = spawnSync("ffprobe", [
    "-v",
    "error",
    "-show_entries",
    "format=duration",
    "-of",
    "default=noprint_wrappers=1:nokey=1",
    inputFile,
  ]);
  if (result.status !== 0) return null;
  return Math.floor(parseFloat(result.stdout.toString().trim()));
}

function splitVideo(
  inputFile,
  timestamps,
  outputDir = "./splits",
  prefix = "",
) {
  if (!fs.existsSync(inputFile)) {
    console.error(`Input file not found: ${inputFile}`);
    process.exit(1);
  }

  fs.mkdirSync(outputDir, { recursive: true });

  const duration = getVideoDuration(inputFile);
  const ext = path.extname(inputFile) || ".mp4";
  const total = timestamps.length;

  for (let i = 0; i < total; i++) {
    const [ts, label] = timestamps[i];
    const start = parseTimestamp(ts);
    const end = i + 1 < total ? parseTimestamp(timestamps[i + 1][0]) : duration;

    const safeLabel = sanitizeFilename(label);
    const outName = `${String(i + 1).padStart(2, "0")}_${prefix ? prefix + "_" : ""}${safeLabel}${ext}`;
    const outPath = path.join(outputDir, outName);

    const cmd = [
      "-y",
      "-i",
      inputFile,
      "-ss",
      secondsToTs(start),
      ...(end != null ? ["-to", secondsToTs(end)] : []),
      "-c",
      "copy",
      outPath,
    ];

    console.log(`[${i + 1}/${total}] ${label} → ${outPath}`);
    const result = spawnSync("ffmpeg", cmd, {
      stdio: ["ignore", "ignore", "pipe"],
    });
    if (result.status !== 0) {
      console.error(
        `ffmpeg failed for '${label}':\n${result.stderr.toString()}`,
      );
    } else {
      console.log(`Done: ${outName}`);
    }
  }
}

const TIMESTAMPS = [
  ["0:00:00", "00-Name"],
  ["0:10:14", "01-Name"],
];

const [, , inputFile, outputDir, prefix] = process.argv;

if (!inputFile) {
  console.error("Usage: node split.js <input-file> [output-dir] [prefix]");
  process.exit(1);
}

splitVideo(inputFile, TIMESTAMPS, outputDir || "./splits", prefix || "");
