#!/usr/bin/env node
/**
 * Repository health checks for the Principal Engineer Bible.
 *
 * Checks:
 *   - broken relative Markdown links
 *   - directories that contain .md files but no README.md
 *   - duplicate numeric prefixes in the same directory (01- and 01a- may coexist)
 *   - placeholder text (TODO/TBD/FIXME/Coming soon/Lorem ipsum)
 *   - near-empty Markdown files and missing top-level headings
 *   - Markdown files not linked from any other file (orphans)
 *
 * Usage:
 *   node scripts/repo-health.mjs
 *   node scripts/repo-health.mjs --strict   # warnings also fail
 *   node scripts/repo-health.mjs --quiet    # errors only
 *
 * Exit code: 0 healthy (or warnings only), 1 errors (or warnings with --strict).
 */

import { readFileSync, readdirSync, statSync } from "node:fs";
import { dirname, join, relative, resolve, sep } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const EXCLUDED_DIRS = new Set([".git", ".claude", ".github", "node_modules", "__pycache__", ".pytest_cache"]);
const EXCLUDED_FILES = new Set(["CONTRIBUTING.md", "IMPROVEMENT_PLAN.md", "CLAUDE.md", "README.md"]);
const LINK_RE = /!?\[[^\]]*\]\(([^)]+)\)/g;
const PREFIX_RE = /^(\d+[a-z]?)-/;
const PLACEHOLDER_RE = /(^|\s)(TODO|FIXME)(:|\s*$)|(^|\s)TBD(\s*$|\s*[|])|Coming soon|Lorem ipsum/i;

const args = new Set(process.argv.slice(2));
const strict = args.has("--strict");
const quiet = args.has("--quiet");

const toPosix = (p) => p.split(sep).join("/");
const rel = (p) => toPosix(relative(ROOT, p));

function walk(dir) {
  const out = [];
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.isDirectory()) {
      if (EXCLUDED_DIRS.has(entry.name)) continue;
      out.push(...walk(join(dir, entry.name)));
    } else if (entry.isFile() && entry.name.toLowerCase().endsWith(".md")) {
      out.push(join(dir, entry.name));
    }
  }
  return out;
}

function read(path) {
  return readFileSync(path, "utf8");
}

function stripCode(text) {
  return text
    .replace(/```[\s\S]*?```/g, "")
    .replace(/~~~[\s\S]*?~~~/g, "")
    .replace(/`[^`\n]*`/g, "");
}

function linkTargets(text) {
  const targets = [];
  for (const match of stripCode(text).matchAll(LINK_RE)) {
    let target = match[1].trim().replace(/^<|>$/g, "");
    if (/^(https?:|mailto:|tel:)/i.test(target) || target.startsWith("#")) continue;
    target = target.split("#")[0].split("?")[0].trim();
    if (!target) continue;
    try {
      targets.push(decodeURIComponent(target));
    } catch {
      targets.push(target);
    }
  }
  return targets;
}

function checkLinks(files) {
  const errors = [];
  const referenced = new Set();
  for (const file of files) {
    for (const target of linkTargets(read(file))) {
      const resolved = target.startsWith("/")
        ? resolve(ROOT, target.slice(1))
        : resolve(dirname(file), target);
      referenced.add(resolved);
      try {
        statSync(resolved);
      } catch {
        errors.push(`broken link: ${rel(file)} -> ${target}`);
      }
    }
  }
  return { errors, referenced };
}

function checkReadmes(files) {
  const warnings = [];
  const dirs = new Map();
  const withReadme = new Set();
  for (const file of files) {
    const dir = dirname(file);
    dirs.set(dir, (dirs.get(dir) ?? 0) + 1);
    if (file.split(sep).pop().toLowerCase() === "readme.md") withReadme.add(dir);
  }
  for (const [dir, count] of [...dirs].sort(([a], [b]) => a.localeCompare(b))) {
    if (!withReadme.has(dir)) {
      warnings.push(`missing README: ${rel(dir)}/ (${count} markdown file${count === 1 ? "" : "s"})`);
    }
  }
  return warnings;
}

function checkPrefixes(files) {
  const errors = [];
  const byDir = new Map();
  for (const file of files) {
    const name = file.split(sep).pop();
    const prefix = name.match(PREFIX_RE)?.[1];
    if (!prefix) continue;
    const dir = dirname(file);
    if (!byDir.has(dir)) byDir.set(dir, new Map());
    const group = byDir.get(dir);
    if (!group.has(prefix)) group.set(prefix, []);
    group.get(prefix).push(name);
  }
  for (const [dir, group] of byDir) {
    for (const [prefix, names] of group) {
      if (names.length > 1) {
        errors.push(`duplicate prefix ${prefix}- in ${rel(dir)}/: ${names.sort().join(", ")}`);
      }
    }
  }
  return errors;
}

function checkPlaceholders(files) {
  const warnings = [];
  for (const file of files) {
    if (EXCLUDED_FILES.has(file.split(sep).pop())) continue;
    let inFence = false;
    read(file)
      .split(/\r?\n/)
      .forEach((line, index) => {
        if (/^\s*(```|~~~)/.test(line)) {
          inFence = !inFence;
          return;
        }
        if (inFence) return;
        const prose = line.replace(/`[^`]*`/g, "");
        if (PLACEHOLDER_RE.test(prose)) {
          warnings.push(`placeholder: ${rel(file)}:${index + 1}: ${line.trim().slice(0, 100)}`);
        }
      });
  }
  return warnings;
}

function checkEmpty(files) {
  const errors = [];
  for (const file of files) {
    const text = read(file);
    const nonEmpty = text.split(/\r?\n/).filter((line) => line.trim().length > 0);
    if (nonEmpty.length < 5) {
      errors.push(`near-empty document: ${rel(file)} (${nonEmpty.length} non-empty lines)`);
    }
    if (!text.trimStart().startsWith("# ")) {
      errors.push(`missing top-level heading: ${rel(file)}`);
    }
  }
  return errors;
}

function checkOrphans(files, referenced) {
  const warnings = [];
  for (const file of files) {
    if (EXCLUDED_FILES.has(file.split(sep).pop())) continue;
    if (!referenced.has(resolve(file))) {
      warnings.push(`orphan (not linked from any markdown file): ${rel(file)}`);
    }
  }
  return warnings;
}

const files = walk(ROOT).sort((a, b) => a.localeCompare(b));
const links = checkLinks(files);
const readmeWarnings = checkReadmes(files);
const prefixErrors = checkPrefixes(files);
const placeholderWarnings = checkPlaceholders(files);
const emptyErrors = checkEmpty(files);
const orphanWarnings = checkOrphans(files, links.referenced);

const errors = [...links.errors, ...prefixErrors, ...emptyErrors];
const warnings = [...readmeWarnings, ...placeholderWarnings, ...orphanWarnings];

console.log(`Checked ${files.length} Markdown files under ${ROOT.split(sep).pop()}/`);
console.log(`Errors: ${errors.length} · Warnings: ${warnings.length}`);

if (errors.length) {
  console.log("\nERRORS");
  for (const item of errors) console.log(`  ✗ ${item}`);
}

if (warnings.length && !quiet) {
  console.log("\nWARNINGS");
  for (const item of warnings) console.log(`  ! ${item}`);
}

process.exit(errors.length > 0 || (strict && warnings.length > 0) ? 1 : 0);
