"use strict";

const PLATFORMS = {
  "linux-x64": { asset: "tdd-dsl-linux-x64", binary: "tdd-dsl" },
  "darwin-x64": { asset: "tdd-dsl-darwin-x64", binary: "tdd-dsl" },
  "darwin-arm64": { asset: "tdd-dsl-darwin-arm64", binary: "tdd-dsl" },
  "win32-x64": { asset: "tdd-dsl-win32-x64.exe", binary: "tdd-dsl.exe" },
};

function platformKey(platform = process.platform, arch = process.arch) {
  return `${platform}-${arch}`;
}

function resolvePlatform(platform = process.platform, arch = process.arch) {
  const key = platformKey(platform, arch);
  const entry = PLATFORMS[key];
  if (!entry) {
    return null;
  }
  return { key, ...entry };
}

module.exports = {
  PLATFORMS,
  platformKey,
  resolvePlatform,
};
