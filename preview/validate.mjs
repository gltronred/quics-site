// Validate block markup in the real block editor of the running preview (preview/run.sh).
//
//   node preview/validate.mjs                 check dist-preview/pages/*.html and parts
//   node preview/validate.mjs --fix-sources   rewrite content/pages/*.html and site/parts/*.html
//                                             into the editor's canonical serialization
//   node preview/validate.mjs --shots         also save desktop + mobile screenshots to preview/.screens/
//
// Env: PREVIEW_URL (default http://127.0.0.1:9400), CHROME (browser executable, optional).
import { chromium } from "playwright-core";
import { readFileSync, writeFileSync, readdirSync, mkdirSync, existsSync } from "node:fs";
import { join, dirname } from "node:path";
import { fileURLToPath } from "node:url";
import { homedir } from "node:os";

const ROOT = join(dirname(fileURLToPath(import.meta.url)), "..");
const URL = process.env.PREVIEW_URL || "http://127.0.0.1:9400";
const fix = process.argv.includes("--fix-sources");
const shots = process.argv.includes("--shots");

function findChrome() {
  if (process.env.CHROME) return process.env.CHROME;
  const base = join(homedir(), ".cache/ms-playwright");
  const dir = existsSync(base) && readdirSync(base).filter((d) => /^chromium-\d+$/.test(d)).sort().pop();
  return dir ? join(base, dir, "chrome-linux/chrome") : undefined;
}

const files = fix
  ? [...readdirSync(join(ROOT, "content/pages")).map((f) => `content/pages/${f}`),
     ...readdirSync(join(ROOT, "site/parts")).map((f) => `site/parts/${f}`)]
  : [...readdirSync(join(ROOT, "dist-preview/pages")).map((f) => `dist-preview/pages/${f}`),
     ...readdirSync(join(ROOT, "dist-preview/parts")).map((f) => `dist-preview/parts/${f}`)];

const browser = await chromium.launch({ executablePath: findChrome() });
const page = await browser.newPage();
await page.goto(`${URL}/wp-admin/post-new.php?post_type=page`);
await page.waitForFunction(() => window.wp?.blocks?.getBlockTypes?.().length > 50, null, { timeout: 120000 });

let failures = 0;
for (const file of files) {
  const src = readFileSync(join(ROOT, file), "utf8");
  const res = await page.evaluate((content) => {
    const { parse, serialize, createBlock, validateBlock } = window.wp.blocks;
    const invalid = [];
    // parse() silently applies built-in fixes (e.g. unknown classes → className), so check each
    // block strictly with validateBlock(): what we write must be exactly what the editor saves.
    const walk = (bs) => bs.forEach((b) => {
      if (b.name === "core/freeform" && b.attributes.content?.trim()) invalid.push({ name: "stray HTML", issue: b.attributes.content.slice(0, 120) });
      else if (!["core/missing", "core/freeform"].includes(b.name)) {
        const [ok, issues] = validateBlock(b);
        if (!ok || b.isValid === false) invalid.push({ name: b.name, issue: issues.slice(0, 1).map((i) => i.args?.slice(0, 4).join(" ")).join(" | ").slice(0, 400) });
        // Classes WordPress generates from attributes must not survive as custom classes: they would
        // keep a style (background, border…) after the attribute that produced it is removed.
        const stray = (b.attributes.className || "").split(/\s+/).filter((c) => /^(has-|wp-|is-(dark|light|layout|position|resized))/.test(c));
        if (stray.length) invalid.push({ name: b.name, issue: `generated class kept as custom className: ${stray.join(" ")}` });
      }
      walk(b.innerBlocks);
    });
    const blocks = parse(content);
    walk(blocks);
    // Rebuild every block from its attributes. Generated classes (has-*, is-*, wp-*) are recomputed by
    // save(), so leftovers in className are dropped instead of being kept as custom classes.
    const GENERATED = /^(has-|wp-|is-(dark|light|layout|position|resized))/;
    const rebuild = (b) => {
      if (b.name === "core/missing") return b;
      const attrs = { ...b.attributes };
      if (attrs.className) {
        attrs.className = attrs.className.split(/\s+/).filter((c) => c && !GENERATED.test(c)).join(" ") || undefined;
      }
      return createBlock(b.name, attrs, b.innerBlocks.map(rebuild));
    };
    return { invalid, canonical: serialize(blocks.map(rebuild)) };
  }, src);
  if (fix) {
    if (res.canonical.trim() !== src.trim()) {
      writeFileSync(join(ROOT, file), res.canonical + "\n");
      console.log(`rewrote ${file}`);
    }
  } else if (res.invalid.length) {
    failures += res.invalid.length;
    console.log(`✗ ${file}`);
    res.invalid.forEach((i) => console.log(`    ${i.name}: ${i.issue}`));
  } else {
    console.log(`✓ ${file}`);
  }
}

if (shots) {
  mkdirSync(join(ROOT, "preview/.screens"), { recursive: true });
  const slugs = readdirSync(join(ROOT, "dist-preview/pages")).map((f) => f.replace(".html", ""));
  for (const [label, viewport] of [["desktop", { width: 1440, height: 900 }], ["mobile", { width: 390, height: 844 }]]) {
    const ctx = await browser.newContext({ viewport, deviceScaleFactor: 1 });
    const p = await ctx.newPage();
    for (const slug of slugs) {
      await p.goto(`${URL}/${slug === "home" ? "" : slug + "/"}`, { waitUntil: "networkidle" });
      await p.screenshot({ path: join(ROOT, `preview/.screens/${slug}-${label}.png`), fullPage: true });
    }
    await ctx.close();
  }
  console.log("screenshots → preview/.screens/");
}

await browser.close();
if (failures) {
  console.log(`\n${failures} invalid block(s)`);
  process.exit(1);
}
