/**
 * CONTROLLER: systemController
 * Trách nhiệm: Healthcheck, thống kê Dashboard cho Admin.
 */
import { Request, Response } from "express";
import mongoose from "mongoose";
import { asyncHandler } from "../utils/asyncHandler";
import redisClient from "../services/common/redis";
import User from "../models/User";
import Post from "../models/Post";
import Comment from "../models/Comment";
import Like from "../models/Like";

/** GET /api/health - Trạng thái back-end, MongoDB và Redis */
export const getHealth = (req: Request, res: Response) => {
  const mongo = mongoose.connection.readyState === 1 ? "up" : "down";
  const redis = redisClient.isReady ? "up" : "down";
  const ok = mongo === "up" && redis === "up";
  res.status(ok ? 200 : 503).json({
    status: ok ? "ok" : "degraded",
    mongo,
    redis,
    uptime: Math.round(process.uptime()),
  });
};

/** GET /api/stats/dashboard (Admin) - Số liệu tổng hợp */
export const getDashboardStats = asyncHandler(
  async (req: Request, res: Response) => {
    const alive = { is_deleted: { $ne: true } };
    const weekAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000);

    const [pendingPosts, approvedPosts, totalUsers, newUsersLast7Days, totalComments, totalLikes] =
      await Promise.all([
        Post.countDocuments({ ...alive, status: "pending" }),
        Post.countDocuments({ ...alive, status: "approved" }),
        User.countDocuments(alive),
        User.countDocuments({ ...alive, createdAt: { $gte: weekAgo } }),
        Comment.countDocuments(alive),
        Like.countDocuments(),
      ]);

    res.json({
      pendingPosts,
      approvedPosts,
      totalUsers,
      newUsersLast7Days,
      totalComments,
      totalLikes,
    });
  },
);
