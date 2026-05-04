export function buildErrorMessage(error) {
  if (!error) {
    return "Unknown error";
  }
  if (typeof error === "string") {
    return error;
  }
  if (error.detail) {
    if (typeof error.detail === "string") {
      return error.detail;
    }
    return JSON.stringify(error.detail, null, 2);
  }
  if (error.message) {
    return error.message;
  }
  return JSON.stringify(error, null, 2);
}

export function describeStrictness(threshold) {
  if (threshold >= 0.72) {
    return "Very strict";
  }
  if (threshold >= 0.6) {
    return "Strict";
  }
  if (threshold >= 0.48) {
    return "Balanced";
  }
  if (threshold >= 0.36) {
    return "Lenient";
  }
  return "Very lenient";
}

export function strictnessImpact(threshold) {
  if (threshold >= 0.72) {
    return "Only high-confidence matches pass. Best for exams or high-stakes check-in.";
  }
  if (threshold >= 0.6) {
    return "Conservative identity checks with fewer accidental matches.";
  }
  if (threshold >= 0.48) {
    return "Balanced between recognition rate and false-positive control.";
  }
  if (threshold >= 0.36) {
    return "More tolerant of weak captures, but easier to over-match.";
  }
  return "Very forgiving. Only use when image quality is poor and manual review is expected.";
}
