# ==========================================
# FRONTEND DOCKERFILE (Next.js 16 + React 19)
# ==========================================

# 1. Base stage
FROM node:20-alpine AS base
WORKDIR /app

# Tắt telemetry thu thập thông tin của Next.js
ENV NEXT_TELEMETRY_DISABLED=1

COPY package*.json ./

# 2. Development Stage: Dùng cho dev hot-reload (npm run dev)
FROM base AS development
ENV NODE_ENV=development
RUN npm install
COPY . .
EXPOSE 3000
CMD ["npm", "run", "dev"]

# 3. Builder Stage: Build Next.js production
FROM base AS builder
RUN npm install
COPY . .
# Nhận biến môi trường build-time nếu cần
ARG NEXT_PUBLIC_API_URL
ENV NEXT_PUBLIC_API_URL=${NEXT_PUBLIC_API_URL}
RUN npm run build

# 4. Production Stage: Image tối giản phục vụ production (npm start)
FROM node:20-alpine AS production
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

COPY package*.json ./
RUN npm install --omit=dev && npm cache clean --force

# Copy bundle Next.js và static assets
COPY --from=builder /app/.next ./.next
COPY --from=builder /app/public ./public

# Chạy dưới quyền user node an toàn
USER node

EXPOSE 3000

CMD ["npm", "start"]
