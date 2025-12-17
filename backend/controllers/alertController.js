const Alert = require('../models/Alert');

exports.getAlerts = async (_, res) => {
  res.json(await Alert.find().sort({ createdAt: -1 }));
};
