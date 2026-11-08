const mongoose = require("mongoose");
const bcrypt = require("bcryptjs");
require("dotenv").config({ path: __dirname + "/.env" });

const MONGO_URI = process.env.MONGO_URI;

async function resetDatabase() {
  console.log("==================================================");
  console.log("ĐANG KẾT NỐI VÀ LÀM SẠCH DATABASE MONGODB ATLAS...");
  console.log("==================================================");

  await mongoose.connect(MONGO_URI);
  console.log("Kết nối MongoDB thành công!");

  const db = mongoose.connection.db;

  // 1. Xoá sạch toàn bộ các collection nội dung & tương tác
  const collectionsToClean = ["posts", "comments", "likes", "notifications", "topics", "tags"];
  for (const colName of collectionsToClean) {
    try {
      await db.collection(colName).deleteMany({});
      console.log(`- Đã xoá sạch dữ liệu trong collection: [${colName}]`);
    } catch (e) {
      console.log(`- Bỏ qua [${colName}]: chưa tồn tại`);
    }
  }

  // 2. Làm sạch users: Xoá tất cả tài khoản cũ/rác, chỉ giữ/tạo lại tài khoản Admin
  await db.collection("users").deleteMany({});
  console.log("- Đã xoá sạch toàn bộ tài khoản người dùng cũ");

  // 3. Khởi tạo lại 2 tài khoản Admin chuẩn mực
  const hashedAdminPass = await bcrypt.hash("Password123@", 10);
  const hashedSuperPass = await bcrypt.hash("SuperAdmin@123", 10);

  const adminUsers = [
    {
      name: "Postman Test Admin",
      email: "admin@gmail.com",
      password: hashedAdminPass,
      role: "admin",
      status: "active",
      avatar: "",
      is_deleted: false,
      createdAt: new Date(),
      updatedAt: new Date()
    },
    {
      name: "Dang Hinh Dat Nuoc (Super Admin)",
      email: "dhdn.team.devs@gmail.com",
      password: hashedSuperPass,
      role: "admin",
      status: "active",
      avatar: "",
      is_deleted: false,
      createdAt: new Date(),
      updatedAt: new Date()
    }
  ];

  await db.collection("users").insertMany(adminUsers);
  console.log("\n==================================================");
  console.log("DATABASE ĐÃ ĐƯỢC RESET VỀ TRẠNG THÁI SẠCH TINH TƯƠM!");
  console.log("Tài khoản Admin đã sẵn sàng cho Postman:");
  console.log("1. admin@gmail.com | Mật khẩu: Password123@ (Dùng cho Postman)");
  console.log("2. dhdn.team.devs@gmail.com | Mật khẩu: SuperAdmin@123 (Super Admin)");
  console.log("==================================================");

  await mongoose.disconnect();
}

resetDatabase().catch((err) => {
  console.error("Lỗi:", err);
  process.exit(1);
});
