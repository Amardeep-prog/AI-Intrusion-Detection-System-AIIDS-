const mongoose = require('mongoose');

module.exports = mongoose.model('Alert', new mongoose.Schema({
  logId: { type: mongoose.Schema.Types.ObjectId, ref: 'Log' },
  severity: String,
  sourceIP: String,
  attackType: String,
  status: { type: String, default: 'NEW' }
}, { timestamps: true }));
