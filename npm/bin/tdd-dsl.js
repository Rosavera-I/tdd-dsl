#!/usr/bin/env node
"use strict";

const { spawnSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");
const { resolvePlatform } = require("../lib/platform");
const { vendorBinaryPath } = require("../lib/install");

function resolveCommand() {
  if (process.env.TDD_DSL_BIN) {
    return { command: process.env.TDD_DSL_BIN, argsPrefix: [] };
  }

  const platformInfo = resolvePlatform();
  const vendorPath = vendorBinaryPath(platformInfo);
  if (vendorPath && fs.existsSync(vendorPath)) {
    return { command: vendorPath, argsPrefix: [] };
  }

  if (process.env.TDD_DSL_USE_PYTHON === "1") {
    return { command: process.env.TDD_DSL_PYTHON || "python", argsPrefix: ["-m", "tdd_dsl"] };
  }

  return null;
}

function main(argv) {
  const resolved = resolveCommand();
  if (!resolved) {
    const key = `${process.platform}-${process.arch}`;
    console.error(
      `@rosavera/tdd-dsl: no binary available for ${key}.\n` +
        "  Install a matching GitHub Release asset, set TDD_DSL_BIN, or set TDD_DSL_USE_PYTHON=1."
    );
    process.exit(1);
  }

  const result = spawnSync(resolved.command, [...resolved.argsPrefix, ...argv], {
    stdio: "inherit",
    shell: process.platform === "win32",
  });

  if (result.error) {
    console.error(`@rosavera/tdd-dsl: failed to launch ${resolved.command}: ${result.error.message}`);
    process.exit(1);
  }

  process.exit(result.status ?? 1);
}

main(process.argv.slice(2));
