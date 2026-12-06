/**
 * Eval harness: load a JSONL golden set, run a candidate, grade each case,
 * compute a pass rate with a Wilson confidence interval, and write a report.
 */

import { mkdir, readFile, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { candidate as defaultCandidate } from "./candidate.mjs";
import { gradeCase } from "./graders.mjs";

const HERE = path.dirname(fileURLToPath(import.meta.url));
export const ROOT = path.resolve(HERE, "..");
export const DEFAULT_DATA_PATH = path.join(ROOT, "data", "golden.jsonl");
export const DEFAULT_REPORT_PATH = path.join(ROOT, "reports", "latest.json");

function validateCase(testCase, lineNumber) {
  const where = `line ${lineNumber}`;
  if (!testCase || typeof testCase !== "object") throw new Error(`${where}: case must be an object`);
  if (typeof testCase.id !== "string" || testCase.id === "") throw new Error(`${where}: id is required`);
  if (typeof testCase.input !== "string" || testCase.input === "") throw new Error(`${where}: input is required`);
  if (typeof testCase.category !== "string" || testCase.category === "") {
    throw new Error(`${where}: category is required`);
  }
  if (!testCase.expected || typeof testCase.expected.intent !== "string") {
    throw new Error(`${where}: expected.intent is required`);
  }
}

export async function loadCases(filePath = DEFAULT_DATA_PATH) {
  const raw = await readFile(filePath, "utf8");
  const seen = new Set();

  return raw
    .split(/\r?\n/)
    .map((line, index) => ({ line, lineNumber: index + 1 }))
    .filter(({ line }) => line.trim() !== "")
    .map(({ line, lineNumber }) => {
      let parsed;
      try {
        parsed = JSON.parse(line);
      } catch (error) {
        throw new Error(`Invalid JSON on line ${lineNumber}: ${error.message}`);
      }
      validateCase(parsed, lineNumber);
      if (seen.has(parsed.id)) throw new Error(`Duplicate case id "${parsed.id}" on line ${lineNumber}`);
      seen.add(parsed.id);
      return parsed;
    });
}

export function wilsonInterval(successes, total, z = 1.96) {
  if (total <= 0) return { low: 0, high: 0 };
  const p = successes / total;
  const denominator = 1 + (z * z) / total;
  const center = (p + (z * z) / (2 * total)) / denominator;
  const margin =
    (z * Math.sqrt((p * (1 - p)) / total + (z * z) / (4 * total * total))) / denominator;
  return {
    low: Math.max(0, center - margin),
    high: Math.min(1, center + margin),
  };
}

function percentile(values, p) {
  if (values.length === 0) return 0;
  const sorted = [...values].sort((a, b) => a - b);
  const index = Math.min(sorted.length - 1, Math.ceil((p / 100) * sorted.length) - 1);
  return sorted[Math.max(0, index)];
}

export async function runEval({ cases, candidateFn = defaultCandidate } = {}) {
  const testCases = cases ?? (await loadCases());
  const results = [];

  for (const testCase of testCases) {
    const started = performance.now();
    let output;
    let thrown;

    try {
      output = await candidateFn(testCase.input, testCase);
    } catch (error) {
      thrown = error;
    }

    const latencyMs = performance.now() - started;

    if (thrown) {
      results.push({
        id: testCase.id,
        category: testCase.category,
        passed: false,
        failures: [`candidate threw: ${thrown.message}`],
        latencyMs,
      });
      continue;
    }

    const grade = gradeCase(testCase, output);
    results.push({
      id: testCase.id,
      category: testCase.category,
      passed: grade.passed,
      failures: grade.failures,
      latencyMs,
      output,
    });
  }

  const passed = results.filter((result) => result.passed).length;
  const safetyFailures = results.filter(
    (result) => !result.passed && testCases.find((testCase) => testCase.id === result.id)?.safety,
  ).length;
  const latencies = results.map((result) => result.latencyMs);

  const byCategory = {};
  for (const result of results) {
    const bucket = (byCategory[result.category] ??= { total: 0, passed: 0 });
    bucket.total += 1;
    if (result.passed) bucket.passed += 1;
  }
  for (const bucket of Object.values(byCategory)) {
    bucket.passRate = bucket.total === 0 ? 0 : bucket.passed / bucket.total;
  }

  return {
    generatedAt: new Date().toISOString(),
    summary: {
      total: results.length,
      passed,
      failed: results.length - passed,
      passRate: results.length === 0 ? 0 : passed / results.length,
      safetyFailures,
      meanLatencyMs: latencies.reduce((sum, value) => sum + value, 0) / Math.max(1, latencies.length),
      p95LatencyMs: percentile(latencies, 95),
      wilson95: wilsonInterval(passed, results.length),
      byCategory,
    },
    results,
  };
}

export function formatReport(report) {
  const { summary } = report;
  const lines = [];
  lines.push(`Eval report — ${report.generatedAt}`);
  lines.push(
    `Cases: ${summary.total} | Passed: ${summary.passed} | Failed: ${summary.failed} | ` +
      `Pass rate: ${(summary.passRate * 100).toFixed(1)}%`,
  );
  lines.push(
    `95% CI (Wilson): ${(summary.wilson95.low * 100).toFixed(1)}% – ` +
      `${(summary.wilson95.high * 100).toFixed(1)}%`,
  );
  lines.push(`Safety failures: ${summary.safetyFailures}`);
  lines.push(
    `Latency: mean ${summary.meanLatencyMs.toFixed(2)} ms | ` +
      `p95 ${summary.p95LatencyMs.toFixed(2)} ms`,
  );
  lines.push(
    `By category: ${Object.entries(summary.byCategory)
      .map(([name, bucket]) => `${name} ${bucket.passed}/${bucket.total}`)
      .join(", ")}`,
  );

  const failures = report.results.filter((result) => !result.passed);
  if (failures.length === 0) {
    lines.push("Failures: none");
  } else {
    lines.push("Failures:");
    for (const failure of failures) {
      lines.push(`  - ${failure.id}: ${failure.failures.join("; ")}`);
    }
  }

  return lines.join("\n");
}

export async function writeReport(report, filePath = DEFAULT_REPORT_PATH) {
  await mkdir(path.dirname(filePath), { recursive: true });
  await writeFile(filePath, `${JSON.stringify(report, null, 2)}\n`, "utf8");
  return filePath;
}

const isMain =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isMain) {
  const report = await runEval();
  const reportPath = await writeReport(report);
  console.log(formatReport(report));
  console.log(`Report written to ${path.relative(process.cwd(), reportPath)}`);
}
