"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { resolvePlatform } = require("./platform");
const { downloadFile, releaseAssetUrl } = require("../scripts/download");

const PACKAGE_ROOT = path.resolve(__dirname, "..");
const VENDOR_DIR = path.join(PACKAGE_ROOT, "vendor");

function readPackageVersion() {
  const pkg = JSON.parse(
    fs.readFileSync(path.join(PACKAGE_ROOT, "package.json"), "utf8")
  );
  return pkg.version;
}

function vendorBinaryPath(platformInfo = resolvePlatform()) {
  if (!platformInfo) {
    return null;
  }
  return path.join(VENDOR_DIR, platformInfo.binary);
}

async function installBinary() {
  if (process.env.TDD_DSL_SKIP_DOWNLOAD === "1") {
    console.log("@rosavera/tdd-dsl: skipping binary download (TDD_DSL_SKIP_DOWNLOAD=1)");
    return;
  }

  const platformInfo = resolvePlatform();
  if (!platformInfo) {
    console.warn(
      `@rosavera/tdd-dsl: unsupported platform ${process.platform}-${process.arch}. ` +
        "Set TDD_DSL_BIN to a local binary, or use python -m tdd_dsl."
    );
    return;
  }

  const dest = vendorBinaryPath(platformInfo);
  if (fs.existsSync(dest)) {
    return;
  }

  const version = readPackageVersion();
  const url = releaseAssetUrl(version, platformInfo.asset);
  console.log(`@rosavera/tdd-dsl: downloading ${platformInfo.asset} (v${version})`);

  try {
    await downloadFile(url, dest);
    if (process.platform !== "win32") {
      fs.chmodSync(dest, 0o755);
    }
  } catch (err) {
    console.warn(
      `@rosavera/tdd-dsl: could not download release binary from ${url}.\n` +
        `  ${err.message}\n` +
        "  Dev fallback: set TDD_DSL_BIN, or ensure `python -m tdd_dsl` works on PATH."
    );
    try {
      if (fs.existsSync(dest)) {
        fs.unlinkSync(dest);
      }
    } catch {
      // ignore cleanup errors
    }
  }
}

if (require.main === module) {
  installBinary().catch((err) => {
    console.error(err);
    process.exitCode = 1;
  });
}

module.exports = {
  VENDOR_DIR,
  installBinary,
  vendorBinaryPath,
  readPackageVersion,
};
