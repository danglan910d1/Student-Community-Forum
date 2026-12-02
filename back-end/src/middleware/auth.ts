/**
 * MIDDLEWARE: authMiddleware
 * * Trách nhiệm: Xác thực token JWT, trích xuất userId và userRole, gán vào req.
 * * Tra Redis để kiểm tra Token đã bị Thu hồi (Revoked) chưa, và tra DB (theo _id)
 * * để chặn token cũ của tài khoản đã bị khóa/xóa và lấy role hiện tại.
 */
import { Request, Response, NextFunction, RequestHandler } from "express";
import jwt from "jsonwebtoken"; // Thư viện đã có định nghĩa kiểu (@types/jsonwebtoken)
import { AuthenticatedRequest } from "../types/express";
import { isTokenRevoked } from "../services/common/redis";
import { asyncHandler } from "../utils/asyncHandler";
import User from "../models/User";

// Lấy secret key từ biến môi trường hoặc dùng giá trị mặc định
const JWT_SECRET = process.env.JWT_SECRET || "secret";

// Định nghĩa kiểu payload JWT (Phải khớp với generateToken - hàm mã hoá)
interface JwtPayload {
  id: string;
  role: "user" | "admin";
  // THÊM TRƯỜNG JTI (JWT ID) ĐỂ PHỤC VỤ VIỆC THU HỒI
  jti?: string; // JTI là ID duy nhất của token (cần phải thêm khi generate token)
}

/**
 * MIDDLEWARE: authMiddleware (Bắt buộc)
 * * @description Xác thực JWT, kiểm tra danh sách thu hồi (Redis) và gán danh tính vào Request.
 * @param {Request} req - Đối tượng Request chứa Header Authorization.
 * @param {Response} res - Đối tượng Response trả về lỗi 401 nếu Token không hợp lệ.
 * @param {NextFunction} next - Hàm callback chuyển tiếp.
 * @throws {JsonWebTokenError} Nếu token sai hoặc hết hạn.
 */

// Middleware kiểm tra và xác thực token JWT
export const authMiddlewareImpl = async (
  req: Request,
  res: Response,
  next: NextFunction
) => {
  // Lấy token từ header Authorization (dạng: 'Bearer TOKEN')
  const token = req.headers.authorization?.split(" ")[1];

  // 1. Kiểm tra token tồn tại
  if (!token) {
    return res.status(401).json({ error: "No token, authorization denied" });
  }

  // 2. Xác thực token và giải mã payload
  let decoded: JwtPayload;
  try {
    decoded = jwt.verify(token, JWT_SECRET) as JwtPayload;
  } catch (error) {
    // Token không hợp lệ (hết hạn, sai chữ ký,...)
    return res.status(401).json({ error: "Invalid token" });
  }

  // KIỂM TRA DANH SÁCH THU HỒI TRONG REDIS
  // logoutService lưu chính chuỗi token (token không có jti), nên phải tra theo token.
  if (await isTokenRevoked(decoded.jti ?? token)) {
    return res.status(401).json({ error: "Token has been revoked" });
  }

  // 3. Kiểm tra tài khoản còn hiệu lực: token cũ của tài khoản đã xóa/bị khóa không được dùng tiếp
  const user = await User.findById(decoded.id).select("role status is_deleted").lean();
  if (!user || user.is_deleted) {
    return res.status(401).json({ error: "User no longer exists" });
  }
  if (user.status === "banned") {
    return res.status(403).json({ error: "Your account has been banned. Please contact admin." });
  }

  // 4. Gán ID và VAI TRÒ (lấy từ DB để admin đổi role có hiệu lực ngay)
  (req as AuthenticatedRequest).userId = decoded.id;
  (req as AuthenticatedRequest).userRole = user.role;

  // Chuyển sang middleware hoặc controller tiếp theo
  next();
};

// ----------------------------------------------------------------------
// 2. EXPORT HÀM ĐÃ ĐƯỢC BỌC BẰNG asyncHandler
// ----------------------------------------------------------------------

/**
 * Xuất phiên bản đã được bọc của authMiddleware.
 * Nó đảm bảo rằng nếu có lỗi không được xử lý (ví dụ: lỗi kết nối Redis)
 * bên ngoài khối try...catch, nó sẽ được chuyển đến next(error).
 */
export const authMiddleware: RequestHandler = asyncHandler(authMiddlewareImpl);
