import test from "node:test";
import assert from "node:assert/strict";
import { existsSync, readFileSync, readdirSync } from "node:fs";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

test("browser modules refer to existing local files", () => {
  const root = fileURLToPath(new URL("../static/", import.meta.url));
  const missing = [];
  for (const name of readdirSync(root).filter((entry) => entry.endsWith(".js"))) {
    const path = resolve(root, name);
    const source = readFileSync(path, "utf8");
    const imports = source.matchAll(/(?:from\s*|import\s*\(\s*|import\s*)["'](\.[^"']+)["']/g);
    for (const [, specifier] of imports) {
      if (!existsSync(resolve(dirname(path), specifier))) missing.push(`${name}: ${specifier}`);
    }
  }
  assert.deepEqual(missing, []);
});
