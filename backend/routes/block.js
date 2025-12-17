const router = require('express').Router();
const BlockedIP = require('../models/BlockedIP');
const auth = require('../middleware/auth');

router.post('/', auth, async (req, res) =>
  res.json(await BlockedIP.create(req.body))
);

router.get('/', auth, async (_, res) =>
  res.json(await BlockedIP.find())
);

module.exports = router;
