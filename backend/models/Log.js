const mongoose = require("mongoose");

const logSchema = new mongoose.Schema({
  ip: { type: String, required: true },
  features: { type: Object, required: true },

  isAnomaly: { type: Boolean, default: false },
  anomalyScore: Number,

  attackType: String,
  confidence: Number,

  createdAt: { type: Date, default: Date.now }
});

module.exports = mongoose.model("Log", logSchema);
