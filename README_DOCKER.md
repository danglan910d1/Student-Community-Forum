# HƯỚNG DẪN TRIỂN KHAI VÀ CHẠY DỰ ÁN BẰNG DOCKER COMPOSE

Tài liệu này hướng dẫn chi tiết cách đóng gói, chia sẻ và khởi chạy toàn bộ hệ sinh thái **Student Community Forum** gồm 3 services:
1. **Redis 7 (Alpine):** Bộ nhớ đệm, Rate Limiting, OTP, Token Revocation (Cổng `6379`).
2. **Backend (Node.js + Express + TypeScript):** RESTful API trung tâm kết nối MongoDB Atlas & Redis (Cổng `5000`).
3. **Frontend (Next.js 16 + React 19 / Vite + React):** Giao diện người dùng và quản trị (Cổng `3000`).

---

## I. CÁCH ĐÓNG GÓI VÀ GỬI CHO NGƯỜI KHÁC

### 1. Nếu đẩy lên GitHub / Git Repository (Khuyến nghị):
* Đã cấu hình `.gitignore` và `.dockerignore` đầy đủ.
* **Lưu ý bảo mật tối quan trọng:** File `.env` chứa mật khẩu bí mật đã được loại trừ tự động khỏi Git. Bạn chỉ cần commit các file:
  - `back-end/Dockerfile`, `back-end/.dockerignore`
  - `front-end/Dockerfile`, `front-end/.dockerignore`
  - `docker-compose.yml`
  - `.env.example`
  - `README_DOCKER.md`
* Người nhận chỉ cần `git clone` về máy.

### 2. Nếu nén thành file `.zip` để gửi trực tiếp (Email / Zalo / Drive):
* **Trước khi nén:** Hãy **XÓA (hoặc bỏ chọn)** các thư mục sau để file nén nhẹ (chỉ khoảng vài MB thay vì hàng GB):
  - `back-end/node_modules/` và `back-end/dist/`
  - `front-end/node_modules/` và `front-end/.next/`
* *Lý do:* Docker sẽ tự động cài đặt `node_modules` nguyên bản và biên dịch độc lập bên trong container khi build.

---

## II. HƯỚNG DẪN 3 BƯỚC KHỞI CHẠY (DÀNH CHO NGƯỜI NHẬN)

### Yêu cầu trước khi chạy:
* Máy tính đã cài đặt và đang mở **Docker Desktop** (hỗ trợ Windows, macOS hoặc Linux).

### Bước 1: Mở Terminal tại thư mục `Student-Community-Forum`
```bash
cd Student-Community-Forum
```

### Bước 2: Tạo file cấu hình môi trường `.env`
Nhân bản từ file `.env.example`:
* **Trên Windows (Command Prompt / PowerShell):**
  ```powershell
  copy .env.example .env
  ```
* **Trên macOS / Linux / Git Bash:**
  ```bash
  cp .env.example .env
  ```
*(Nếu cần, mở file `.env` vừa tạo để thay đổi tài khoản Admin hoặc chuỗi kết nối MongoDB Atlas của riêng bạn).*

### Bước 3: Khởi chạy toàn bộ hệ thống bằng 1 lệnh duy nhất
```bash
docker compose up -d --build
```
> **Giải thích lệnh:**
> - `-d` (Detached mode): Chạy ngầm các container, giải phóng cửa sổ terminal.
> - `--build`: Tự động tải base image, cài đặt thư viện và build mã nguồn của cả Backend lẫn Frontend.

---

## III. TRUY CẬP HỆ THỐNG VÀ KIỂM TRA

Sau khi khởi chạy thành công, bạn mở trình duyệt hoặc Postman truy cập các địa chỉ sau:

| Dịch vụ | Địa chỉ truy cập | Ghi chú |
| :--- | :--- | :--- |
| **Frontend Web** | [http://localhost:3000](http://localhost:3000) | Giao diện Next.js / React Diễn đàn sinh viên |
| **Backend API** | [http://localhost:5000](http://localhost:5000) | RESTful API Hub phục vụ Web và Mobile |
| **Redis Cache** | `localhost:6379` | Quản lý bộ đệm và xác thực OTP |

---

## IV. CÁC LỆNH VẬN HÀNH TIỆN ÍCH

### 1. Xem logs thời gian thực của toàn bộ hệ thống:
```bash
docker compose logs -f
```
*(Hoặc chỉ xem logs Backend: `docker compose logs -f backend`)*

### 2. Kiểm tra trạng thái các container đang chạy:
```bash
docker compose ps
```

### 3. Dừng hệ thống (tạm dừng):
```bash
docker compose stop
```

### 4. Tắt và dọn dẹp toàn bộ container:
```bash
docker compose down
```
*(Nếu muốn xóa sạch cả dữ liệu cache Redis để test lại từ đầu: `docker compose down -v`)*

---

## V. CHUYỂN ĐỔI GIỮA DEVELOPMENT VÀ PRODUCTION

Trong file `.env`:
* **Để chạy chế độ Development (Hot reload):**
  ```env
  BUILD_TARGET=development
  NODE_ENV=development
  ```
  *(Backend chạy `npm run dev`, Frontend chạy `next dev`)*
* **Để chạy chế độ Production (Tối ưu tốc độ, bảo mật cao):**
  ```env
  BUILD_TARGET=production
  NODE_ENV=production
  ```
  *(Backend chạy `node dist/index.js`, Frontend chạy `next start`)*

Sau khi sửa file `.env`, chỉ cần chạy lại:
```bash
docker compose up -d --build
```
