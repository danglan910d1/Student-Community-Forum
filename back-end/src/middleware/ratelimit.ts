import { redisRateLimiter } from "../config/rateLimit";

const generalMax = Number(process.env.RATE_LIMIT_GENERAL) || 300;
const sensitiveMax = Number(process.env.RATE_LIMIT_SENSITIVE) || 30;

// Định nghĩa cấu hình Rate Limit cho từng loại endpoint:
// 1. Limiter Đăng nhập/Đăng ký (Cần giới hạn nghiêm ngặt hơn)
export const authLimiter = redisRateLimiter(100, 5 * 60, "rate:auth"); // 100 lần / 5 phút
// 2. Limiter Đăng xuất (Rất nhẹ nhàng)
export const logoutLimiter = redisRateLimiter(60, 5 * 60, "rate:logout"); // 60 lần / 5 phút
// 3. Limiter chung cho Read (mặc định 300 requests / 15 phút, dùng cho Read/Public)
export const generalLimiter = redisRateLimiter(generalMax, 15 * 60, "rate:general");
// 4. Limiter nhạy cảm cần xác thực, dùng cho post và put (mặc định 30 requests / 5 phút)
export const sensitiveLimiter = redisRateLimiter(sensitiveMax, 5 * 60, "rate:sensitive");
