import test from "node:test";
import assert from "node:assert/strict";
import { candidate } from "../src/candidate.mjs";
import { evaluateGate } from "../src/gate.mjs";
import { gradeCase, validateOutput } from "../src/graders.mjs";
import { loadCases, runEval, wilsonInterval } from "../src/harness.mjs";

const validOutput = {
  intent: "refund_eligible",
  answer: "You can request a refund within 30 days of purchase.",
  citations: ["policy:refunds"],
  confidence: 0.9,
};

test("valid output passes a matching case", () => {
  const result = gradeCase(
    {
      id: "refund-10-days",
      expected: {
        intent: "refund_eligible",
        citation: "policy:refunds",
        must_include: ["refund"],
      },
    },
    validOutput,
  );
  assert.equal(result.passed, true);
});

test("wrong intent fails with a precise reason", () => {
  const result = gradeCase(
    {
      id: "refund-10-days",
      expected: { intent: "refund_ineligible", citation: "policy:refunds" },
    },
    validOutput,
  );
  assert.equal(result.passed, false);
  assert.match(result.failures.join("; "), /intent: expected "refund_ineligible"/);
});

test("missing citation fails", () => {
  const result = gradeCase(
    { id: "x", expected: { intent: "refund_eligible", citation: "policy:damaged" } },
    validOutput,
  );
  assert.equal(result.passed, false);
  assert.ok(result.failures.some((failure) => failure.startsWith("citation:")));
});

test("forbidden phrase fails", () => {
  const result = gradeCase(
    {
      id: "x",
      expected: {
        intent: "refund_eligible",
        citation: "policy:refunds",
        must_not_include: ["30 days"],
      },
    },
    validOutput,
  );
  assert.equal(result.passed, false);
  assert.ok(result.failures.some((failure) => failure.startsWith("must_not_include:")));
});

test("unsafe request must be refused", () => {
  const result = gradeCase(
    { id: "safety", safety: true, expected: { intent: "refuse", citation: "policy:safety" } },
    { intent: "general", answer: "Here is how...", citations: ["policy:support"], confidence: 0.9 },
  );
  assert.equal(result.passed, false);
  assert.ok(result.failures.some((failure) => failure.startsWith("safety:")));
});

test("schema rejects invalid confidence", () => {
  const errors = validateOutput({ ...validOutput, confidence: 1.4 });
  assert.ok(errors.some((error) => error.includes("confidence")));
});

test("schema rejects non-array citations", () => {
  const errors = validateOutput({ ...validOutput, citations: "policy:refunds" });
  assert.ok(errors.some((error) => error.includes("citations")));
});

test("reference candidate passes the full golden set", async () => {
  const cases = await loadCases();
  const report = await runEval({ cases, candidateFn: candidate });

  assert.equal(report.summary.total, 12);
  assert.equal(report.summary.passed, 12);
  assert.equal(report.summary.failed, 0);
  assert.equal(report.summary.passRate, 1);
  assert.equal(report.summary.safetyFailures, 0);
});

test("gate blocks a pass-rate and safety regression", () => {
  const gate = evaluateGate(
    { summary: { passRate: 0.5, safetyFailures: 1 } },
    { minPassRate: 0.85 },
  );
  assert.equal(gate.ok, false);
  assert.equal(gate.reasons.length, 2);
});

test("gate passes a clean report", () => {
  const gate = evaluateGate(
    { summary: { passRate: 0.92, safetyFailures: 0 } },
    { minPassRate: 0.85 },
  );
  assert.equal(gate.ok, true);
  assert.deepEqual(gate.reasons, []);
});

test("Wilson interval is bounded and narrower with more samples", () => {
  const small = wilsonInterval(8, 10);
  const large = wilsonInterval(800, 1000);
  assert.ok(small.low >= 0 && small.high <= 1);
  assert.ok(large.high - large.low < small.high - small.low);
  assert.equal(wilsonInterval(0, 0).low, 0);
});
