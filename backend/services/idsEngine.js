function analyzeRequest({ ip, endpoint, count }) {
  let attackType = "Normal";
  let severity = "LOW";
  let score = 0;

  if (count > 200) {
    attackType = "DDoS";
    severity = "CRITICAL";
    score = 95;
  } else if (endpoint.includes("admin")) {
    attackType = "BruteForce";
    severity = "HIGH";
    score = 80;
  } else if (count > 50) {
    attackType = "PortScan";
    severity = "MEDIUM";
    score = 60;
  }

  return {
    attackType,
    severity,
    score,
    isAnomaly: score >= 60,
  };
}

module.exports = { analyzeRequest };
