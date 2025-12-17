// createAdmin.js
require("dotenv").config();
const mongoose = require("mongoose");
const bcrypt = require("bcryptjs");
const readline = require("readline");
const User = require("./models/User");

const rl = readline.createInterface({
  input: process.stdin,
  output: process.stdout,
});

function ask(question) {
  return new Promise((resolve) => rl.question(question, resolve));
}

async function main() {
  try {
    const MONGO_URI =
      process.env.MONGO_URI || "mongodb://127.0.0.1:27017/yourdbname";

    await mongoose.connect(MONGO_URI);
    console.log("Connected to MongoDB\n");

    const email = (await ask("Enter admin email: ")).trim();
    const password = await ask("Enter admin password: ");

    if (!email || !password) {
      console.log("Email and password are required.");
      rl.close();
      process.exit(1);
    }

    const existing = await User.findOne({ email });
    if (existing) {
      console.log("\nAdmin already exists with this email.");
      rl.close();
      process.exit(0);
    }

    const hash = await bcrypt.hash(password, 10);

    const admin = await User.create({
      email,
      password: hash,
      role: "admin",
    });

    console.log("\nAdmin created:");
    console.log({
      id: admin._id.toString(),
      email: admin.email,
      role: admin.role,
    });
    console.log("\nUse these credentials to log in through your UI.");

    rl.close();
    process.exit(0);
  } catch (err) {
    console.error("\nError creating admin:", err);
    rl.close();
    process.exit(1);
  }
}

main();
