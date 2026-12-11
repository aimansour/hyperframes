const assert = require("node:assert/strict");
const { execFile } = require("node:child_process");
const fs = require("node:fs/promises");
const path = require("node:path");
const { promisify } = require("node:util");
const app = process.versions.electron && require("electron").app;

async function main() {
  if (app) await app.whenReady();
  assert.ok(path.isAbsolute(process.env.PROBE_PYTHON));
  await fs.rm("words.json", { force: true });
  await promisify(execFile)(process.env.PROBE_PYTHON, [
    path.resolve("transcribe_mlx.py"), path.resolve("speech.wav"), "en"
  ], { cwd: __dirname, timeout: 120_000 });
  const words = JSON.parse(await fs.readFile("words.json", "utf8"));
  assert.equal(words.length, 22);
  if (app) {
    assert.deepEqual(words, JSON.parse(await fs.readFile("node-words.json", "utf8")));
  } else {
    await fs.writeFile("node-words.json", JSON.stringify(words));
  }
  console.log(JSON.stringify({ host: app ? "Electron" : "Node", version: process.versions.electron || process.version, words: words.length, first: words[0], last: words.at(-1) }));
}

main().then(() => { if (app) app.exit(0); }).catch(error => {
  console.error(error);
  if (app) app.exit(1);
  else process.exitCode = 1;
});
