#!/usr/bin/env node

"use strict";

const { spawn } = require("child_process");
const path = require("path");
const fs = require("fs");

// -------------------------
// Utilities
// -------------------------

function ensureDir(dir) {
  fs.mkdirSync(dir, { recursive: true });
}

function isValidUrl(url) {
  return /^https?:\/\/.+/.test(url.trim());
}

// -------------------------
// Core Downloader
// -------------------------

/**
 * Download one or more videos using yt-dlp.
 *
 * @param {object} options
 * @param {string[]} options.urls           - Video URLs to download
 * @param {string}   [options.outputDir]    - Output directory (default: ./downloads)
 * @param {string}   [options.quality]      - yt-dlp format selector (default: bestvideo+bestaudio/best)
 * @param {boolean}  [options.audioOnly]    - Extract audio as MP3
 * @param {string}   [options.filenameTemplate] - yt-dlp output template
 * @param {number}   [options.retries]      - Retry count per URL
 * @param {string}   [options.cookiesFile]  - Path to Netscape cookies file
 * @param {string[]} [options.headers]      - Extra HTTP headers as "Key: Value" strings
 * @returns {Promise<{succeeded: string[], failed: string[]}>}
 */
function downloadVideos({
  urls,
  outputDir = "./downloads",
  quality = "best",
  audioOnly = false,
  filenameTemplate = "%(title)s.%(ext)s",
  retries = 3,
  cookiesFile = null,
  headers = [],
} = {}) {
  const validUrls = urls.filter(isValidUrl);
  const invalidUrls = urls.filter((u) => !isValidUrl(u));

  for (const u of invalidUrls) {
    console.error(`[ERROR] Skipping invalid URL: ${u}`);
  }

  if (validUrls.length === 0) {
    console.error("[ERROR] No valid URLs to download.");
    return Promise.resolve({ succeeded: [], failed: [...urls] });
  }

  ensureDir(outputDir);

  const succeeded = [];
  const failed = [...invalidUrls];

  // Download URLs sequentially so progress output is readable
  const runNext = (index) => {
    if (index >= validUrls.length) {
      console.log(
        `\n[DONE] ${succeeded.length} succeeded, ${failed.length} failed.`
      );
      return Promise.resolve({ succeeded, failed });
    }

    const url = validUrls[index];
    console.log(`\n[INFO] Downloading (${index + 1}/${validUrls.length}): ${url}`);

    return spawnDownload({ url, outputDir, quality, audioOnly, filenameTemplate, retries, cookiesFile, headers })
      .then(() => {
        succeeded.push(url);
        console.log(`[OK]   Success: ${url}`);
      })
      .catch((err) => {
        failed.push(url);
        console.error(`[FAIL] Failed: ${url} — ${err.message}`);
      })
      .then(() => runNext(index + 1));
  };

  return runNext(0);
}

/**
 * Spawn a single yt-dlp process for one URL.
 * @returns {Promise<void>} Resolves on exit code 0, rejects otherwise.
 */
function spawnDownload({
  url,
  outputDir,
  quality,
  audioOnly,
  filenameTemplate,
  retries,
  cookiesFile,
  headers,
}) {
  return new Promise((resolve, reject) => {
    const args = [
      url,
      "-o", path.join(outputDir, filenameTemplate),
      "--retries", String(retries),
      "--fragment-retries", String(retries),
      "--merge-output-format", "mp4",
    ];

    if (audioOnly) {
      args.push(
        "-f", "bestaudio/best",
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "192K"
      );
    } else {
      const fmt = quality === "best" ? "bestvideo+bestaudio/best" : quality;
      args.push("-f", fmt);
    }

    if (cookiesFile) {
      if (!fs.existsSync(cookiesFile)) {
        console.warn(`[WARN] Cookies file not found: ${cookiesFile} — skipping`);
      } else {
        args.push("--cookies", cookiesFile);
      }
    }

    for (const header of headers) {
      if (!header.includes(":")) {
        console.warn(`[WARN] Ignoring malformed header (missing ':'): ${header}`);
        continue;
      }
      args.push("--add-header", header);
    }

    const child = spawn("yt-dlp", args, { stdio: "inherit" });

    child.on("error", (err) => {
      if (err.code === "ENOENT") {
        reject(new Error("yt-dlp not found. Install it: pip install yt-dlp  or  pipx install yt-dlp"));
      } else {
        reject(err);
      }
    });

    child.on("close", (code) => {
      if (code === 0) resolve();
      else reject(new Error(`yt-dlp exited with code ${code}`));
    });
  });
}

// -------------------------
// CLI Argument Parser
// -------------------------

function parseArgs() {
  const argv = process.argv.slice(2);

  const config = {
    urls: [],
    outputDir: "./downloads",
    quality: "best",
    audioOnly: false,
    filenameTemplate: "%(title)s.%(ext)s",
    retries: 3,
    cookiesFile: null,
    headers: [],
  };

  for (let i = 0; i < argv.length; i++) {
    const arg = argv[i];
    switch (arg) {
      case "-o":
      case "--output":
        config.outputDir = argv[++i];
        break;
      case "-q":
      case "--quality":
        config.quality = argv[++i];
        break;
      case "--audio":
        config.audioOnly = true;
        break;
      case "--filename":
        config.filenameTemplate = argv[++i];
        break;
      case "--retries":
        config.retries = parseInt(argv[++i], 10);
        break;
      case "--cookies":
        config.cookiesFile = argv[++i];
        break;
      case "--header":
        config.headers.push(argv[++i]);
        break;
      case "--help":
      case "-h":
        printHelp();
        process.exit(0);
      default:
        if (!arg.startsWith("-")) config.urls.push(arg);
        else console.warn(`[WARN] Unknown flag: ${arg}`);
    }
  }

  if (config.urls.length === 0) {
    console.error("[ERROR] Provide at least one URL.\n");
    printHelp();
    process.exit(1);
  }

  return config;
}

function printHelp() {
  console.log(`
Usage: node download.js <url> [url2 ...] [options]

Options:
  -o, --output <dir>         Output directory (default: ./downloads)
  -q, --quality <selector>   yt-dlp format selector (default: best)
  --audio                    Extract audio only as MP3
  --filename <template>      yt-dlp output template (default: %(title)s.%(ext)s)
  --retries <n>              Retry count per URL (default: 3)
  --cookies <file>           Path to Netscape-format cookies file
  --header "Key: Value"      Add HTTP header (repeatable)
  -h, --help                 Show this help

Examples:
  node download.js "https://youtu.be/VIDEO_ID"
  node download.js URL1 URL2 -o ~/Videos
  node download.js URL --audio
  node download.js URL -q "bestvideo[height<=720]+bestaudio/best[height<=720]"
  node download.js URL --cookies cookies.txt --header "Referer: https://example.com"
`);
}

// -------------------------
// Entry Point
// -------------------------

if (require.main === module) {
  const config = parseArgs();
  downloadVideos(config).then(({ failed }) => {
    if (failed.length > 0) process.exit(1);
  });
}

module.exports = { downloadVideos };
