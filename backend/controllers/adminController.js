const Log = require("../models/Log");
const BlockedIP = require("../models/BlockedIP");

exports.getStats = async (_, res) => {
  const totalLogs = await Log.countDocuments();
  const anomalies = await Log.countDocuments({ isAnomaly: true });
  const blockedIPs = await BlockedIP.countDocuments();

  res.json({ totalLogs, anomalies, blockedIPs });
};

exports.getBlockedIPs = async (_, res) => {
  const ips = await BlockedIP.find().sort({ blockedAt: -1 });
  res.json(ips);
};
