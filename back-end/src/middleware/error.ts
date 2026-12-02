import { Request, Response, NextFunction } from "express";
import { AppError } from "../utils/appError";

export const globalErrorHandler = (
  err: any,
  req: Request,
  res: Response,
  next: NextFunction
) => {
  // 1. Nếu là lỗi do mình chủ động ném ra (AppError - 400, 401, 403, 409...)
  if (err instanceof AppError) {
    return res.status(err.statusCode).json({
      error: err.message,
    });
  }

  // 2. Nếu là lỗi parse JSON từ body-parser
  if (err.type === "entity.parse.failed" || (err instanceof SyntaxError && "body" in err)) {
    return res.status(400).json({
      error: "Định dạng JSON trong Body gửi lên không hợp lệ!",
      message: err.message,
    });
  }

  // 3. Dữ liệu client gửi sai: ID không đúng định dạng ObjectId (CastError/BSONError)
  //    hoặc vi phạm ràng buộc Schema (ValidationError) -> 400 thay vì 500
  if (err.name === "CastError" || err.name === "BSONError") {
    return res.status(400).json({ error: "ID không hợp lệ." });
  }
  if (err.name === "ValidationError") {
    return res.status(400).json({ error: err.message });
  }

  // 4. Nếu là lỗi kỹ thuật không mong muốn (Lỗi 500)
  console.error("ERROR:", err);

  res.status(500).json({
    error: "Something went wrong on our end!",
  });
};
