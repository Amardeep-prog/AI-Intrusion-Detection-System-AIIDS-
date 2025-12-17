const router = require("express").Router();
const Log = require("../models/Log");
const auth = require("../middleware/auth");

router.get("/overview", auth, async (_, res) => {
  const totalTraffic = await Log.countDocuments();
  const attacksDetected = await Log.countDocuments({ isAnomaly: true });
  const criticalAlerts = await Log.countDocuments({ severity: "CRITICAL" });
  const blockedIPs = await Log.distinct("sourceIP", { severity: "CRITICAL" });

  res.json({
    totalTraffic,
    attacksDetected,
    criticalAlerts,
    blockedIPs: blockedIPs.length,
  });
});

router.get("/telemetry", auth, async (_, res) => {
  const data = await Log.aggregate([
    {
      $group: {
        _id: { $hour: "$createdAt" },
        attacks: { $sum: 1 },
      },
    },
    { $sort: { "_id": 1 } },
  ]);

  res.json(
    data.map((d) => ({
      time: `${d._id}:00`,
      attacks: d.attacks,
    }))
  );
});

router.get("/alerts", auth, async (_, res) => {
  const alerts = await Log.find({ isAnomaly: true })
    .sort({ createdAt: -1 })
    .limit(10);

  res.json(alerts);
});

module.exports = router;
