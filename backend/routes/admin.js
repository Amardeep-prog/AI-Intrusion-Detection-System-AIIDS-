const router = require("express").Router();
const auth = require("../middleware/auth");
const adminOnly = require("../middleware/adminOnly");
const Log = require("../models/Log");
const BlockedIP = require("../models/BlockedIP");

/**
 * GET /api/admin/stats
 */
router.get("/stats", auth, adminOnly, async (req, res) => {
  try {
    const totalLogs = await Log.countDocuments();
    const anomalies = await Log.countDocuments({ isAnomaly: true });
    const blockedIPs = await BlockedIP.countDocuments();

    res.json({ totalLogs, anomalies, blockedIPs });
  } catch (err) {
    res.status(500).json({ message: "Failed to load stats" });
  }
});

/**
 * GET /api/admin/blocked-ips
 */
router.get("/blocked-ips", auth, adminOnly, async (req, res) => {
  try {
    const ips = await BlockedIP.find().sort({ createdAt: -1 });
    res.json(ips);
  } catch (err) {
    res.status(500).json({ message: "Failed to fetch blocked IPs" });
  }
});

/**
 * POST /api/admin/block-ip
 */
router.post("/block-ip", auth, adminOnly, async (req, res) => {
  try {
    const { ip, reason } = req.body;

    const exists = await BlockedIP.findOne({ ip });
    if (exists) {
      return res.status(400).json({ message: "IP already blocked" });
    }

    const blocked = await BlockedIP.create({ ip, reason });
    res.status(201).json(blocked);
  } catch (err) {
    res.status(500).json({ message: "Failed to block IP" });
  }
});

/**
 * DELETE /api/admin/block-ip/:id
 */
router.delete("/block-ip/:id", auth, adminOnly, async (req, res) => {
  try {
    await BlockedIP.findByIdAndDelete(req.params.id);
    res.json({ message: "IP unblocked" });
  } catch (err) {
    res.status(500).json({ message: "Failed to unblock IP" });
  }
});

module.exports = router;
