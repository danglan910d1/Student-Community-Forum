import * as crypto from "crypto";
import jwt from "jsonwebtoken";

// Dừng ngay khi khởi động nếu thiếu: dùng khóa mặc định thì ai cũng giả mạo được token
const secret = process.env.JWT_SECRET;
if (!secret) {
  throw new Error("FATAL: JWT_SECRET is not defined in environment variables.");
}
export const JWT_SECRET: string = secret;
const TOKEN_EXPIRES = "30d"; // Token hết hạn sau 30 ngày

/**
 * Generates a JSON Web Token (JWT) for user authentication.
 * @param id - The user's MongoDB ID.
 * @param role - The user's role ('user' or 'admin').
 * @returns A signed JWT string.
 */
export const generateToken = (id: string, role: string): string => {
  // Ký token với ID người dùng, Role (Payload) và jti duy nhất để phục vụ thu hồi khi logout
  return jwt.sign({ id, role }, JWT_SECRET, {
    expiresIn: TOKEN_EXPIRES,
    jwtid: crypto.randomUUID(),
  });
};
