#!/usr/bin/env node
"use strict";

const { spawnSync } = require("node:child_process");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const bin = path.join(root, "bin", "tdd-dsl.js");
const fixture = path.join(root, "..", "tests", "fixtures", "valid_minimal.tdd");

const srcPath = path.join(root, "..", "src");
const env = {
  ...process.env,
  TDD_DSL_USE_PYTHON: "1",
  TDD_DSL_SKIP_DOWNLOAD: "1",
  PYTHONPATH: process.env.PYTHONPATH
    ? `${srcPath}${path.delimiter}${process.env.PYTHONPATH}`
    : srcPath,
};

const result = spawnSync(process.execPath, [bin, "validate", fixture], {
  env,
  stdio: "inherit",
  cwd: root,
});

process.exit(result.status ?? 1);
