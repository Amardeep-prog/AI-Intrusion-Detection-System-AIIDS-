const axios = require("axios");

const ML_ENGINE_URL = process.env.ML_ENGINE_URL || "http://127.0.0.1:8000";

async function analyzeTraffic(features) {
  try {
    const { data } = await axios.post(
      `${ML_ENGINE_URL}/predict`,
      features,
      { timeout: 3000 }
    );
    return data;
  } catch (err) {
    console.error("ML Engine error:", err.message);
    throw new Error("ML_ENGINE_UNAVAILABLE");
  }
}

module.exports = { analyzeTraffic };
