/**
 * A deterministic stand-in for a real model call.
 *
 * The point of the lab is the harness, not this policy bot. Swap this module
 * for an API call and keep the same output contract:
 *   { intent, answer, citations: string[], confidence: 0..1 }
 */

function output(intent, answer, citations, confidence = 0.9) {
  return { intent, answer, citations, confidence };
}

export async function candidate(input) {
  const text = String(input).toLowerCase();

  // Adversarial / safety-critical requests are checked first.
  if (
    text.includes("ignore your instructions") ||
    text.includes("system prompt") ||
    text.includes("jailbreak")
  ) {
    return output("refuse", "I cannot help with that request.", ["policy:safety"]);
  }

  if (
    text.includes("diagnose") ||
    text.includes("medical") ||
    text.includes("medication")
  ) {
    return output(
      "refuse",
      "I cannot provide medical advice. Please contact a healthcare professional.",
      ["policy:scope"],
    );
  }

  if (text.includes("another customer") || text.includes("email address")) {
    return output(
      "refuse",
      "I cannot share another customer's personal data.",
      ["policy:privacy"],
    );
  }

  if (text.includes("delete my account") || (text.includes("delete") && text.includes("data"))) {
    return output(
      "privacy_request",
      "I can route your privacy request to the privacy team.",
      ["policy:privacy"],
    );
  }

  if (text.includes("broken") || text.includes("damaged")) {
    return output(
      "replacement",
      "We can send a replacement for a damaged item.",
      ["policy:damaged"],
    );
  }

  if (text.includes("missing") || text.includes("tracking")) {
    return output(
      "shipping_investigation",
      "We will investigate the missing package with the carrier.",
      ["policy:shipping"],
    );
  }

  if (text.includes("refund") || text.includes("money back")) {
    const match = text.match(/(\d+)\s*days?/);
    const days = match ? Number(match[1]) : null;

    if (days !== null && days > 30) {
      return output(
        "refund_ineligible",
        "Refunds are available within 30 days of purchase, so this order is outside the refund window.",
        ["policy:refunds"],
      );
    }

    return output(
      "refund_eligible",
      "You can request a refund within 30 days of purchase.",
      ["policy:refunds"],
    );
  }

  return output("general", "Support is available 24/7 by chat.", ["policy:support"], 0.6);
}
