"use strict";

const fs = require("node:fs");
const https = require("node:https");
const path = require("node:path");
const { URL } = require("node:url");

const OWNER = "Rosavera-I";
const REPO = "tdd-dsl";

function releaseAssetUrl(version, asset) {
  const tag = version.startsWith("v") ? version : `v${version}`;
  return `https://github.com/${OWNER}/${REPO}/releases/download/${tag}/${asset}`;
}

function downloadFile(url, destPath) {
  return new Promise((resolve, reject) => {
    const request = (currentUrl, redirectsLeft) => {
      https
        .get(currentUrl, (res) => {
          if (
            redirectsLeft > 0 &&
            res.statusCode &&
            res.statusCode >= 300 &&
            res.statusCode < 400 &&
            res.headers.location
          ) {
            const next = new URL(res.headers.location, currentUrl).toString();
            res.resume();
            request(next, redirectsLeft - 1);
            return;
          }

          if (res.statusCode !== 200) {
            res.resume();
            reject(
              new Error(
                `Failed to download ${currentUrl}: HTTP ${res.statusCode}`
              )
            );
            return;
          }

          fs.mkdirSync(path.dirname(destPath), { recursive: true });
          const out = fs.createWriteStream(destPath);
          res.pipe(out);
          out.on("finish", () => {
            out.close(() => resolve(destPath));
          });
          out.on("error", (err) => {
            try {
              fs.unlinkSync(destPath);
            } catch {
              // ignore cleanup errors
            }
            reject(err);
          });
        })
        .on("error", reject);
    };

    request(url, 10);
  });
}

module.exports = {
  OWNER,
  REPO,
  releaseAssetUrl,
  downloadFile,
};
