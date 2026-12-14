# HƯỚNG DẪN CHẠY DỰ ÁN STUDENT COMMUNITY FORUM

| Service | Vai trò | Địa chỉ |
| :--- | :--- | :--- |
| `frontend` | Next.js 16 + React 19 | [http://localhost:3000](http://localhost:3000) |
| `backend` | Express 5 + TypeScript, mọi API nằm dưới `/api` | [http://localhost:5000/api](http://localhost:5000/api) |
| `redis` | Cache, giới hạn truy cập, OTP, lượt xem | `localhost:6379` (chỉ trên máy này) |
| `mongo` | MongoDB replica set, **chỉ dùng cho dev** | `localhost:27017` (chỉ trên máy này) |

Địa chỉ gốc `http://localhost:5000` trả về 404 là bình thường. Để kiểm tra backend, mở [http://localhost:5000/api/topics](http://localhost:5000/api/topics).

---

## I. CHUẨN BỊ

1. Cài và mở **Docker Desktop** (Docker Compose 2.20 trở lên). Nếu chạy local, cài thêm **Node.js 20 trở lên**.
2. Tạo file `.env` ở thư mục gốc:
   ```powershell
   copy .env.example .env
   ```
   Trên macOS / Linux / Git Bash: `cp .env.example .env`
3. Tạo khóa JWT rồi dán vào `JWT_SECRET` trong `.env`. **Mỗi môi trường dùng một khóa riêng.**
   ```powershell
   docker run --rm node:20-alpine node -p "crypto.randomBytes(48).toString('hex')"
   ```

Thiếu `MONGO_URI` hoặc `JWT_SECRET` thì Docker Compose dừng ngay và báo tên biến còn thiếu. Thiếu `CLOUDINARY_*` thì hệ thống vẫn chạy nhưng không tải được ảnh đại diện.

> **Không commit hoặc gửi file `.env` cho người khác.** Khi nén dự án để gửi, bỏ `.env`, `back-end/.env`, `front-end/.env.local`, `node_modules/`, `back-end/dist/` và `front-end/.next/`.

---

## II. CHẠY BẰNG DOCKER

```powershell
docker compose up -d --build
```

Lần chạy đầu, `mongo` tự khởi tạo replica set `rs0`. Backend chỉ khởi động khi MongoDB đã sẵn sàng. Chức năng duyệt bài cần replica set vì có dùng transaction.

**Docker không có hot reload**, kể cả ở chế độ development. Sửa code xong, chạy lại lệnh trên. Nếu cần hot reload cho frontend, xem mục III.

### Tạo tài khoản admin
Hệ thống **không tự tạo admin**. Điền `ADMIN_EMAIL` và `ADMIN_PASSWORD` vào `.env`, chạy lại `docker compose up -d`, rồi chạy:
```powershell
docker compose exec backend npx ts-node seed.ts
```
- Lệnh này chỉ thêm admin nếu email chưa tồn tại, không xóa dữ liệu. **Hãy kiểm tra `MONGO_URI` trước khi chạy.**
- Lệnh chỉ chạy được khi `BUILD_TARGET=development`, và có in mật khẩu admin ra terminal.
- Tài khoản thường thì đăng ký trên giao diện. Sau khi có admin, tạo chủ đề và thẻ trong trang quản trị.

---

## III. CHẠY LOCAL

MongoDB và Redis vẫn chạy bằng Docker, nên vẫn cần file `.env` ở mục I.

1. Nếu trước đó đã chạy bằng Docker, dừng hai service này để giải phóng cổng:
   ```powershell
   docker compose stop backend frontend
   ```
2. Chạy MongoDB và Redis:
   ```powershell
   docker compose up -d --wait mongo redis
   ```
3. Tạo `back-end/.env`. Khi chạy local, backend **không đọc** file `.env` ở thư mục gốc.
   ```env
   MONGO_URI=mongodb://localhost:27017/forum_dev?directConnection=true
   JWT_SECRET=<dùng cùng khóa với .env ở thư mục gốc>
   CLOUDINARY_NAME=
   CLOUDINARY_KEY=
   CLOUDINARY_SECRET=
   ```
   Phải có `directConnection=true`, vì tên máy `mongo` chỉ dùng được bên trong Docker. Không cần `REDIS_URL`, mặc định là `redis://localhost:6379`.
4. Cài thư viện (chỉ cần cho lần đầu hoặc khi thư viện thay đổi):
   ```powershell
   npm --prefix back-end ci
   ```
   ```powershell
   npm --prefix front-end ci
   ```
5. Chạy backend và frontend ở hai terminal:
   ```powershell
   npm --prefix back-end run dev
   ```
   ```powershell
   npm --prefix front-end run dev
   ```

Frontend tự cập nhật khi sửa code. Backend thì phải dừng và chạy lại. Frontend mặc định gọi `http://localhost:5000/api`; muốn đổi, tạo `front-end/.env.local` và đặt `NEXT_PUBLIC_API_URL`.

Chạy kiểm thử backend (dùng Redis giả lập, không kết nối database):
```powershell
npm --prefix back-end test
```

---

## IV. DÙNG MONGODB ATLAS

Trong `.env`:
1. Xóa dòng `COMPOSE_PROFILES=dev` để không chạy MongoDB trong Docker. Nếu `mongo` đang chạy, tắt bằng `docker compose --profile dev stop mongo`.
2. Đặt `MONGO_URI` theo mẫu `mongodb+srv://<user>:<password>@<cluster>/<database>`.

> **Lưu ý:** nếu `MONGO_URI` không có tên database, dữ liệu được lưu trong database `test`. Đổi tên database sẽ mở một database khác, nên dữ liệu cũ trông như bị mất dù vẫn còn. Hãy kiểm tra trên Atlas trước khi đổi. Nên dùng database và tài khoản riêng cho môi trường dev.

---

## V. CHUYỂN SANG PRODUCTION

1. Trong `.env`, đổi **cả hai** biến:
   ```env
   BUILD_TARGET=production
   NODE_ENV=production
   ```
2. Dùng database có xác thực (như mục IV). **Không dùng service `mongo`**, vì service này không có mật khẩu.
3. Đặt `NEXT_PUBLIC_API_URL` thành địa chỉ API mà trình duyệt truy cập được, có `/api` ở cuối. Giá trị này được gắn vào frontend **lúc build**.
4. Chạy lại `docker compose up -d --build`.

---

## VI. LỆNH THƯỜNG DÙNG

| Việc cần làm | Lệnh |
| :--- | :--- |
| Xem trạng thái | `docker compose ps` |
| Xem log | `docker compose logs -f` hoặc `docker compose logs -f backend` |
| Tạm dừng | `docker compose stop` |
| Xóa container, **giữ dữ liệu** | `docker compose down` |
| Xóa container **và toàn bộ dữ liệu MongoDB, Redis trong Docker** | `docker compose down -v` |

> **Không chạy các script sau trên database có dữ liệu cần giữ:** `back-end/reset_db.js` (`npm run reset-db`), `back-end/topic.js`, `back-end/tag.js` và `back-end/src/playground/playground.mongodb.js`. Chúng **xóa dữ liệu mà không hỏi lại**.

---

## VII. XỬ LÝ LỖI

| Hiện tượng | Cách xử lý |
| :--- | :--- |
| `required variable ... is missing a value` | Điền biến được báo thiếu vào `.env` ở thư mục gốc. |
| `FATAL: JWT_SECRET is not defined` khi chạy local | Thêm `JWT_SECRET` vào `back-end/.env`. |
| Frontend báo lỗi 404 khi gọi API | `NEXT_PUBLIC_API_URL` phải có `/api` ở cuối. Sửa xong, chạy lại với `--build`. |
| Cổng 3000, 5000, 6379 hoặc 27017 đã được dùng | Dừng chương trình hoặc container đang dùng cổng đó. |
| `Transaction numbers are only allowed on a replica set` | `MONGO_URI` đang trỏ tới MongoDB không phải replica set. |
| Mất kết nối Redis | API vẫn chạy nhưng **tạm thời không giới hạn truy cập và không khóa tài khoản khi nhập sai mật khẩu nhiều lần**. Đăng xuất qua API và OTP sẽ báo lỗi. Backend tự kết nối lại khi Redis hoạt động trở lại. |
