const Log = require("../models/Log");
const BlockedIP = require("../models/BlockedIP");
const { analyzeTraffic } = require("../services/mlService");

exports.ingestTraffic = async (req, res) => {
  try {
    const { ip, features } = req.body;

    // 1️⃣ Check if IP already blocked
    const blocked = await BlockedIP.findOne({ ip });
    if (blocked) {
      return res.status(403).json({ message: "IP is blocked" });
    }

    // 2️⃣ Call ML Engine
    const result = await analyzeTraffic(features);

    const isAnomaly = result.anomaly.is_anomaly;
    const attackType = result.classification.predicted_label;
    const confidence = result.classification.confidence;

    // 3️⃣ Store log
    const log = await Log.create({
      ip,
      features,
      isAnomaly,
      anomalyScore: result.anomaly.score,
      attackType,
      confidence
    });

    // 4️⃣ Auto-block logic (CRITICAL)
    if (isAnomaly && confidence >= 0.9 && attackType !== "normal") {
      await BlockedIP.create({
        ip,
        reason: `${attackType} detected (${confidence})`
      });

      req.app.get("io").emit("alert", {
        ip,
        attackType,
        confidence
      });
    }

    res.json({ status: "processed", log });
  } catch (err) {
    console.error(err);
    res.status(500).json({ error: "Traffic analysis failed" });
  }
};
