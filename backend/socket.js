let io;

function initSocket(server) {
  io = require("socket.io")(server, {
    cors: { origin: "*" },
  });

  io.on("connection", (socket) => {
    console.log("🟢 Client connected:", socket.id);
  });
}

function emitAlert(alert) {
  if (io) {
    io.emit("ids-alert", alert);
  }
}

module.exports = { initSocket, emitAlert };
