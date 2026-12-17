// Local WASM and language files only. No per-document downloads or disk cache.
const fs = require("node:fs");
const path = require("node:path");
const {createWorker} = require("tesseract.js");

async function run() {
  const langPath = fs.realpathSync(process.env.EVIDENCEGUARD_TESSDATA);
  fs.accessSync(path.join(langPath, "eng.traineddata"));
  const worker = await createWorker("eng", 1, {langPath, gzip: false, cacheMethod: "none"});
  try {
    await worker.setParameters({tessedit_pageseg_mode: "6"});
    const {data} = await worker.recognize(fs.readFileSync(0));
    process.stdout.write(JSON.stringify(data.text));
  } finally {
    await worker.terminate();
  }
}
run().catch(() => process.exit(1));
