// Seeds one admin into the isolated test DB (mirrors back-end/seed.ts, without printing secrets).
const mongoose = require("mongoose");
const bcrypt = require("bcrypt");
const User = require("./dist/models/User").default;
(async () => {
  await mongoose.connect(process.env.MONGO_URI);
  const email = process.env.ADMIN_EMAIL;
  if (!(await User.findOne({ email }))) {
    await User.create({ name: process.env.ADMIN_NAME, email, role: "admin", status: "active",
      password: await bcrypt.hash(process.env.ADMIN_PASSWORD, 10) });
    console.log("admin seeded");
  } else console.log("admin exists");
  await mongoose.disconnect();
})().catch(e => { console.error(e); process.exit(1); });
