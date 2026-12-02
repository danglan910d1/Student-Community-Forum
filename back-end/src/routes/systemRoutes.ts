// src/routes/systemRoutes.ts - mount tại /api
import { Router } from "express";
import * as systemCtrl from "../controllers/systemController";
import { authMiddleware } from "../middleware/auth";
import { adminMiddleware } from "../middleware/admin";
import { generalLimiter, sensitiveLimiter } from "../middleware/ratelimit";
import { multerErrorHandler, uploadSingleImage } from "../middleware/multer";

const router = Router();

// GET /api/health - Healthcheck (public, không giới hạn để dùng cho monitoring)
router.get("/health", systemCtrl.getHealth);

// GET /api/stats/dashboard - Thống kê cho Admin
router.get(
  "/stats/dashboard",
  authMiddleware,
  adminMiddleware,
  generalLimiter,
  systemCtrl.getDashboardStats,
);

// POST /api/upload - Upload ảnh (Android/Web), multipart field "image"
router.post(
  "/upload",
  authMiddleware,
  sensitiveLimiter,
  multerErrorHandler(uploadSingleImage),
  systemCtrl.uploadImage,
);

export default router;
