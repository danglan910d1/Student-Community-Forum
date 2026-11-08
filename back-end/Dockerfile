# ==========================================
# BACKEND DOCKERFILE (Node.js + TypeScript)
# ==========================================

# 1. Base stage: Nền tảng Alpine nhẹ, tối ưu bảo mật
FROM node:20-alpine AS base
WORKDIR /app

# Cài đặt công cụ build cần thiết cho bcrypt native (nếu có)
RUN apk add --no-cache python3 make g++

COPY package*.json ./

# 2. Development Stage: Dùng cho dev hot-reload (npm run dev)
FROM base AS development
ENV NODE_ENV=development
RUN npm install
COPY . .
EXPOSE 5000
CMD ["npm", "run", "dev"]

# 3. Builder Stage: Biên dịch TypeScript sang JavaScript
FROM base AS builder
RUN npm install
COPY . .
RUN npm run build

# 4. Production Stage: Image tối giản, chỉ chạy mã đã biên dịch
FROM node:20-alpine AS production
WORKDIR /app
ENV NODE_ENV=production

COPY package*.json ./
# Chỉ cài dependencies phục vụ runtime (bỏ qua devDependencies)
RUN npm install --omit=dev && npm cache clean --force

# Copy thư mục dist đã biên dịch từ builder
COPY --from=builder /app/dist ./dist

# Cấu hình user phi đặc quyền (non-root) tăng cường bảo mật
USER node

EXPOSE 5000

# Chạy ứng dụng production
CMD ["node", "dist/index.js"]
