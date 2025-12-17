const express = require('express');
const http = require('http');
const mongoose = require('mongoose');
const cors = require('cors');
const helmet = require('helmet');
const dotenv = require('dotenv');
const mongoSanitize = require('express-mongo-sanitize');
const { Server } = require('socket.io');
const redis = require('redis');

dotenv.config();

const app = express();
const server = http.createServer(app);

// ---------------- SOCKET.IO ----------------
const io = new Server(server, {
  cors: {
    origin: process.env.FRONTEND_URL,
    credentials: true
  }
});

// ---------------- REDIS ----------------
const redisClient = redis.createClient({
  url: process.env.REDIS_URL
});

redisClient.on('error', err =>
  console.error('Redis error:', err)
);

(async () => {
  await redisClient.connect();
  console.log('✅ Redis Connected');
})();

// ---------------- MIDDLEWARE ----------------
app.use(helmet());
app.use(cors({ origin: process.env.FRONTEND_URL }));
app.use(express.json({ limit: '10mb' }));
app.use(mongoSanitize());

// ---------------- MONGODB ----------------
mongoose.connect(process.env.MONGO_URI)
  .then(() => console.log('✅ MongoDB Connected'))
  .catch(err => {
    console.error(err);
    process.exit(1);
  });

// ---------------- GLOBALS (IMPORTANT) ----------------
app.set('io', io);
app.set('redis', redisClient);

// ---------------- ROUTES ----------------
app.use('/api/auth', require('./routes/auth'));
app.use('/api/logs', require('./routes/logs'));        // ingestion + IDS
app.use('/api/alerts', require('./routes/alerts'));    // live alerts
app.use('/api/block', require('./routes/block'));      // manual block
app.use('/api/analytics', require('./routes/analytics'));
app.use("/api/admin", require("./routes/admin"));

app.get('/health', (_, res) =>
  res.json({ status: 'OK', uptime: process.uptime() })
);

// ---------------- SOCKET EVENTS ----------------
io.on('connection', socket => {
  console.log('🟢 Client connected:', socket.id);

  socket.on('disconnect', () =>
    console.log('🔴 Client disconnected:', socket.id)
  );
});

// ---------------- START SERVER ----------------
const PORT = process.env.PORT || 5000;
server.listen(PORT, () =>
  console.log(`🚀 IDS Backend running on port ${PORT}`)
);
