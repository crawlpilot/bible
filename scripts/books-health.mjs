#!/usr/bin/env node
/**
 * Book summary learning-layer scorecard.
 *
 * Checks each summary in Books/summaries against the tier contract defined in
 * Books/summaries/LEARNING_REDESIGN.md:
 *   - book card, 60-second version, five numbers, operating model, tour,
 *     toolkit, application drills, defense, failure modes, flashcards,
 *     cheat card, read/skip verdict, related books, confidence check
 *   - interaction counts: <details>, Mermaid, checkpoints, flashcards, callouts
 *   - structure: words, reading time, H2/H3, table lines, long code blocks
 *
 * Usage:
 *   node scripts/books-health.mjs
 *   node scripts/books-health.mjs --json
 *   node scripts/books-health.mjs --strict   # fail when a page misses its tier
 *
 * Exit code: 0 in report mode, 1 with --strict when any page is incomplete.
 */

import { readFileSync, readdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const DIR = join(ROOT, "Books", "summaries");
const args = new Set(process.argv.slice(2));
const strict = args.has("--strict");
const json = args.has("--json");
const quiet = args.has("--quiet");

const TIERS = {
  "designing-data-intensive-applications-kleppmann": "A",
  "alex-xu-system-design-vol1": "A",
  "alex-xu-system-design-vol2": "A",
  "fundamentals-of-software-architecture-richards-ford": "A",
  "a-philosophy-of-software-design-ousterhout": "A",
  "the-staff-engineers-path-reilly": "A",
  "the-managers-path-fournier": "A",
  "influence-cialdini": "A",
  "agentic-design-patterns": "A",
  "enterprise-integration-patterns-hohpe-woolf": "B",
  "aws-in-action-wittig-2nd-edition": "B",
  "the-effective-engineer-lau": "B",
  "building-secure-reliable-systems-google": "B",
  "the-pragmatic-programmer-thomas-hunt": "B",
  "observability-engineering-majors-fong-jones-miranda": "B",
  "software-architect-elevator-hohpe": "B",
  "never-split-the-difference-voss": "B",
  "implementing-domain-driven-design-vernon": "B",
  "thinking-fast-and-slow-kahneman": "B",
  "art-of-scalability-abbott-fisher": "C",
  "influence-and-persuasion-hbr": "C",
  "pitch-anything-klaff": "C",
  "staff-engineer-larson": "C",
  "the-mckinsey-way-rasiel": "C",
};

const REQUIRED = {
  A: ["bookCard", "progress", "depth", "sixty", "numbers", "model", "tour", "toolkit", "apply", "defense", "failure", "flashcards", "cheat", "readSkip", "related", "confidence"],
  B: ["bookCard", "sixty", "numbers", "model", "tour", "toolkit", "apply", "flashcards", "cheat", "readSkip"],
  C: ["bookCard", "sixty", "numbers", "flashcards", "cheat"],
};

const LABELS = {
  bookCard: "book card",
  progress: "progress tracker",
  depth: "depth selector",
  sixty: "60-second version",
  numbers: "five numbers",
  model: "operating model",
  tour: "10-minute tour",
  toolkit: "toolkit",
  apply: "application drills",
  defense: "defense simulator",
  failure: "failure modes",
  flashcards: "flashcards",
  cheat: "cheat card",
  readSkip: "read/skip verdict",
  related: "related books",
  confidence: "confidence check",
  diagram: "diagram",
};

const CHECKS = {
  bookCard: (t) => /\*\*Book card:\*\*/i.test(t),
  progress: (t) => /(?:^|\n)### Your Progress\b/i.test(t),
  depth: (t) => /(?:^|\n)## Choose Your Depth\b/i.test(t),
  sixty: (t) => /(?:^|\n)## The 60-Second Version\b/i.test(t),
  numbers: (t) => /(?:^|\n)### The Five Numbers\b/i.test(t),
  model: (t) => /(?:^|\n)## The Book's Operating Model\b/i.test(t),
  tour: (t) => /(?:^|\n)## The 10-Minute Tour\b/i.test(t),
  toolkit: (t) => /(?:^|\n)## The Toolkit\b/i.test(t),
  apply: (t) => /(?:^|\n)## Apply It\b/i.test(t),
  defense: (t) => /(?:^|\n)## The 45-Minute Defense\b/i.test(t),
  failure: (t) => /(?:^|\n)## Failure Modes\b/i.test(t),
  flashcards: (t) => /(?:^|\n)## Flashcards\b/i.test(t),
  cheat: (t) => /(?:^|\n)## One-Screen Cheat Card\b/i.test(t),
  readSkip: (t) => /(?:^|\n)## Read or Skip\?/i.test(t),
  related: (t) => /(?:^|\n)## Related\b/i.test(t),
  confidence: (t) => /(?:^|\n)## Confidence Check\b/i.test(t),
};

function read(path) {
  return readFileSync(path, "utf8");
}

function stripCode(text) {
  return text.replace(/```[\s\S]*?```/g, "").replace(/~~~[\s\S]*?~~~/g, "");
}

function count(text, re) {
  return (text.match(re) ?? []).length;
}

function section(text, title) {
  const escaped = title.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const re = new RegExp(`(?:^|\\n)## ${escaped}[^\\n]*\\n`);
  const match = text.match(re);
  if (!match) return "";
  const start = match.index + match[0].length;
  const rest = text.slice(start);
  const next = rest.search(/\n## /);
  return next === -1 ? rest : rest.slice(0, next);
}

function measure(file, text) {
  const name = file.replace(/\.md$/i, "");
  const tier = TIERS[name] ?? "C";
  const plain = stripCode(text);
  const words = text.split(/\s+/).filter(Boolean).length;
  const h2 = count(plain, /^## /gm);
  const h3 = count(plain, /^### /gm);
  const details = count(text, /^<details>/gm);
  const mermaid = count(text, /^```mermaid\b/gm);
  const callouts = count(text, /\[!(?:IMPORTANT|TIP|WARNING|NOTE|CAUTION)\]/g);
  const checkpoints = count(plain, /^#{2,3} Checkpoint\b/gim);
  const cards = count(section(text, "Flashcards"), /^<details>/gm);
  const tableLines = count(plain, /^\|/gm);
  const codeBlocks = Math.floor(count(text, /^```/gm) / 2);
  const longCodeBlocks = count(text, /^```[\s\S]*?^```/gm) > 0
    ? (text.match(/^```[^\n]*\n[\s\S]*?^```/gm) ?? []).filter((block) => block.split(/\r?\n/).length > 40).length
    : 0;

  const missingRequired = REQUIRED[tier].filter((key) => !CHECKS[key](text));
  const missing = [...missingRequired];
  if (tier !== "C" && mermaid === 0) missing.push("diagram");
  const present = REQUIRED[tier].length - missingRequired.length;

  return {
    file,
    name,
    tier,
    words,
    minutes: Math.max(1, Math.round(words / 200)),
    lines: text.split(/\r?\n/).length,
    h2,
    h3,
    tableLines,
    codeBlocks,
    longCodeBlocks,
    details,
    mermaid,
    callouts,
    checkpoints,
    cards,
    required: REQUIRED[tier].length,
    present,
    score: Math.round((present / REQUIRED[tier].length) * 100),
    missing: missing.map((key) => LABELS[key]),
  };
}

function load() {
  const files = readdirSync(DIR)
    .filter((name) => name.toLowerCase().endsWith(".md"))
    .filter((name) => !["readme.md", "learning_redesign.md"].includes(name.toLowerCase()))
    .sort((a, b) => a.localeCompare(b));
  return files.map((name) => measure(name, read(join(DIR, name))));
}

function pad(value, width) {
  const text = String(value);
  return text.length >= width ? text : text + " ".repeat(width - text.length);
}

function padLeft(value, width) {
  const text = String(value);
  return text.length >= width ? text : " ".repeat(width - text.length) + text;
}

function report(rows) {
  const byTier = { A: [], B: [], C: [] };
  for (const row of rows) byTier[row.tier].push(row);

  const withSixty = rows.filter((row) => CHECKS.sixty(read(join(DIR, row.file)))).length;
  const withMermaid = rows.filter((row) => row.mermaid > 0).length;
  const withCards = rows.filter((row) => row.cards >= 10).length;

  console.log("Book summary learning scorecard");
  console.log(`${rows.length} summaries | ${withSixty} with a 60-second version | ${withMermaid} with Mermaid | ${withCards} with 10+ flashcards`);
  console.log("");

  const header = `${pad("Summary", 58)} ${pad("Tier", 4)} ${padLeft("Min", 4)} ${padLeft("Det", 4)} ${padLeft("Mer", 4)} ${padLeft("CP", 3)} ${padLeft("Cards", 6)} ${padLeft("Score", 6)}  Missing`;
  console.log(header);
  console.log("-".repeat(header.length));

  for (const row of rows) {
    const missing = row.missing.length === 0
      ? "none"
      : row.missing.slice(0, 4).join(", ") + (row.missing.length > 4 ? ` +${row.missing.length - 4}` : "");
    console.log(
      `${pad(row.name.slice(0, 58), 58)} ${pad(row.tier, 4)} ${padLeft(row.minutes, 4)} ${padLeft(row.details, 4)} ${padLeft(row.mermaid, 4)} ${padLeft(row.checkpoints, 3)} ${padLeft(row.cards, 6)} ${padLeft(row.score + "%", 6)}  ${missing}`
    );
  }

  console.log("");
  for (const tier of ["A", "B", "C"]) {
    const group = byTier[tier];
    const complete = group.filter((row) => row.missing.length === 0).length;
    console.log(`Tier ${tier}: ${complete}/${group.length} complete`);
  }

  const long = rows.filter((row) => row.longCodeBlocks > 0);
  if (long.length > 0) {
    console.log("");
    console.log(`Long code blocks (>40 lines): ${long.map((row) => `${row.name} (${row.longCodeBlocks})`).join(", ")}`);
  }
}

const rows = load();

if (json) {
  console.log(JSON.stringify(rows, null, 2));
} else if (!quiet) {
  report(rows);
}

if (strict) {
  const incomplete = rows.filter((row) => row.missing.length > 0);
  if (incomplete.length > 0) {
    console.error(`\n${incomplete.length} summaries miss the tier contract.`);
    process.exitCode = 1;
  }
}
