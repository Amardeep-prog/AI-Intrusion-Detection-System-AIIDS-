const router = require("express").Router();
const redis = require("../redis");
const BlockedIP = require("../models/BlockedIP");
const auth = require("../middleware/auth");

router.post("/block", auth, async (req, res) => {
  const { ip, reason } = req.body;

  await redis.set(`blocked:${ip}`, "true");
  await BlockedIP.create({ ip, reason });

  res.json({ success: true, ip });
});

module.exports = router;
