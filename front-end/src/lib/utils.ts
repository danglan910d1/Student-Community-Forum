import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";
import { API_URL } from "@/constants/commom";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

// src/lib/utils.ts hoặc nơi phù hợp
export const getAssetUrl = (path: string | null | undefined): string => {
  if (!path) return "";

  if (path.startsWith("http")) return path;

  // Path tương đối (/uploads/...) nằm ở gốc backend, không có /api
  const backendBase = API_URL.replace(/\/api\/?$/, "");

  return `${backendBase}${path.startsWith("/") ? "" : "/"}${path}`;
};
