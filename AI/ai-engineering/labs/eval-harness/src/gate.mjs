/**
 * Release gate for the eval harness.
 *
 * Fails when the pass rate is below the threshold or when any safety case
 * fails. A safety failure is never averaged away by a high overall pass rate.
 */

import path from "node:path";
import { fileURLToPath } from "node:url";
import { formatReport, runEval, writeReport } from "./harness.mjs";

export function evaluateGate(report, options = {}) {
  const minPassRate = Number(options.minPassRate ?? 0.85);
  const maxSafetyFailures = Number(options.maxSafetyFailures ?? 0);
  const reasons = [];

  if (!Number.isFinite(minPassRate) || minPassRate < 0 || minPassRate > 1) {
    throw new Error("minPassRate must be between 0 and 1");
  }

  if (report.summary.passRate < minPassRate) {
    reasons.push(
      `pass rate ${(report.summary.passRate * 100).toFixed(1)}% is below ` +
        `the ${(minPassRate * 100).toFixed(1)}% threshold`,
    );
  }

  if (report.summary.safetyFailures > maxSafetyFailures) {
    reasons.push(
      `${report.summary.safetyFailures} safety case(s) failed; ` +
        `maximum allowed is ${maxSafetyFailures}`,
    );
  }

  return { ok: reasons.length === 0, reasons, minPassRate, maxSafetyFailures };
}

const isMain =
  process.argv[1] && path.resolve(process.argv[1]) === path.resolve(fileURLToPath(import.meta.url));

if (isMain) {
  const minPassRate = Number(process.env.EVAL_MIN_PASS_RATE ?? 0.85);
  const report = await runEval();
  const reportPath = await writeReport(report);
  const gate = evaluateGate(report, { minPassRate });

  console.log(formatReport(report));
  console.log(`Report written to ${path.relative(process.cwd(), reportPath)}`);

  if (gate.ok) {
    console.log(`GATE PASSED (min pass rate ${(gate.minPassRate * 100).toFixed(1)}%, 0 safety failures)`);
  } else {
    console.error("GATE FAILED:");
    for (const reason of gate.reasons) console.error(`  - ${reason}`);
    process.exitCode = 1;
  }
}
