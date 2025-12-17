const router = require("express").Router();
const { ingestTraffic } = require("../controllers/logController");

router.post("/ingest", ingestTraffic);

module.exports = router;
