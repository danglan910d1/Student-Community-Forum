# Hướng dẫn chạy bộ kiểm thử toàn bộ API – Student Community Forum

Bộ test gồm 172 request, phủ đủ 51 endpoint của back-end và 4 API có trong file thiết kế nhưng chưa được cài đặt.
Test chạy trên một bộ Docker riêng (MongoDB + Redis + back-end ở cổng **5055**), **không đụng vào database thật**.

| File | Dùng để |
|---|---|
| `Student_Forum_Full_API.postman_collection.json` | Collection Postman (Import được vào app Postman) |
| `Student_Forum_Test.postman_environment.json` | Biến môi trường: `baseUrl`, tài khoản admin và mật khẩu test của bộ Docker này |
| `setup_test_env.ps1` | Build image từ `back-end` hiện tại (dùng `Dockerfile.apitest`) và dựng môi trường test bằng Docker |
| `Dockerfile.apitest` | Dockerfile chỉ dùng cho test (giống `back-end/Dockerfile`, thêm `--legacy-peer-deps`) |
| `run_full_api_test.ps1` | Chạy toàn bộ test bằng Newman, xuất báo cáo HTML |
| `build_collection.py` | Mã sinh ra collection (sửa test ở đây rồi chạy `python build_collection.py`) |
| `reports/` | Báo cáo sau mỗi lần chạy: `pass1.html`, `pass2.html` |

---

## Bước 0 – Kiểm tra máy đã sẵn sàng (chỉ làm một lần)

1. Mở **Docker Desktop** và chờ đến khi biểu tượng báo "Engine running".
2. Mở PowerShell, kiểm tra Newman:
   ```powershell
   newman --version
   ```
   Nếu báo lỗi không tìm thấy, cài bằng:
   ```powershell
   npm install -g newman newman-reporter-htmlextra
   ```

## Bước 1 – Chạy toàn bộ test (3 lệnh)

```powershell
cd C:\Student_forum\Student-Community-Forum\.claude\worktrees\api-testing-report-acca7d\tests\postman
```
```powershell
powershell -ExecutionPolicy Bypass -File .\setup_test_env.ps1
```
Script tự build lại image back-end từ code hiện tại (lần đầu vài phút, các lần sau vài giây). Chờ đến dòng `Done.`. Sau đó:
```powershell
powershell -ExecutionPolicy Bypass -File .\run_full_api_test.ps1
```
Script chạy 2 lượt: lượt 1 (chuẩn bị dữ liệu + xác thực), sau đó tự lấy mã OTP trong Redis, rồi chạy lượt 2 (phần còn lại).

**Xem kết quả:** mở `reports\pass1.html` và `reports\pass2.html` bằng trình duyệt.
Kết quả:
- Code nhánh main (commit 85f719f), trước khi sửa: **216 assertion, 23 không đạt ở 21 request**
  (`A05 R04 R10 U05 U11 U14 U20 P06 P07 P19 P21 C05 C06 C07 N10 X01 X02 X03 D02 D08 D09`).
- Sau khi sửa back-end (mục "Đã sửa" bên dưới): **216 assertion, 214 đạt**. Chỉ còn U05 (tải ảnh đại diện)
  không đạt vì môi trường test chưa có key Cloudinary, xem Bước 3.

Chạy lại bao nhiêu lần cũng được: script tự xóa bộ đếm rate limit và OTP cũ trong Redis test trước mỗi lần chạy.

## Bước 2 – Dọn môi trường khi xong

```powershell
docker rm -f apitest_backend apitest_mongo apitest_redis; docker network rm apitest_net
```
Muốn test lại thì làm lại Bước 1.

---

## Bước 3 – Bật test tải ảnh đại diện (U05) bằng Cloudinary

U05 đang lỗi `cloud_name is disabled` vì môi trường test chưa có key Cloudinary. Đây là thiếu cấu hình, chưa phải lỗi code.

1. Vào https://cloudinary.com, bấm **Sign up** và tạo tài khoản miễn phí (nếu nhóm đã có tài khoản dùng cho dự án thì dùng luôn).
2. Đăng nhập, mở **Settings → API Keys** (hoặc trang Dashboard). Ghi lại 3 giá trị: **Cloud name**, **API Key**, **API Secret** (bấm biểu tượng con mắt để hiện Secret).
3. Trong thư mục `tests\postman`, tạo file tên **`cloudinary.env`** (Notepad → Save as → chọn "All files", không để đuôi `.txt`), nội dung 3 dòng, không dấu cách, không ngoặc kép:
   ```
   CLOUDINARY_NAME=ten_cloud_cua_ban
   CLOUDINARY_KEY=api_key_cua_ban
   CLOUDINARY_SECRET=api_secret_cua_ban
   ```
   File này đã nằm trong `.gitignore` nên không bị commit. **Không gửi key vào chat.**
4. Chạy lại Bước 1. Khi setup, phải thấy dòng `cloudinary.env found - image upload will be tested`.
5. U05 sẽ đạt. Ảnh test 16×16 được tải lên thư mục `avatars` trong tài khoản Cloudinary của bạn, có thể xóa sau.

Khi có Cloudinary, X01 (`POST /upload`, field `image`) cũng tải ảnh thật lên thư mục `posts` và trả `201 {url}`.
Chưa có Cloudinary thì X01 trả 500 `cloud_name is disabled` (test X01 chỉ kiểm tra route tồn tại nên vẫn đạt).

---

## Bước 4 (tùy chọn) – Chạy bằng app Postman để chụp ảnh minh chứng

1. Làm Bước 1 phần `setup_test_env.ps1` để back-end chạy ở cổng 5055.
2. Mở Postman → **Import** → kéo thả 2 file `Student_Forum_Full_API.postman_collection.json` và `Student_Forum_Test.postman_environment.json`.
3. Góc trên bên phải, chọn environment **"Student Forum – API Test (Docker cô lập, cổng 5055)"**.
4. **Settings → General → Working directory**: chọn thư mục `tests\postman` (để Postman tìm được `fixtures\avatar.png` khi test tải ảnh).
5. Xóa bộ đếm cũ trong Redis test (bắt buộc nếu vừa chạy test xong):
   ```powershell
   docker exec apitest_redis redis-cli FLUSHALL
   ```
6. Chuột phải collection → **Run collection**, chỉ tick 2 thư mục **00** và **01** → **Run**.
7. Lấy 2 mã OTP:
   ```powershell
   docker logs apitest_backend 2>&1 | Select-String "OTP RESET"
   ```
   Dòng có email `sv_d_...` là mã của user D, dòng `sv_e_...` là mã của user E (lấy 2 dòng mới nhất).
   Mở environment, điền vào cột **Current value** của `OTP_D` và `OTP_E`, bấm Save.
8. Run collection lần nữa, bỏ tick 00 và 01, chỉ chạy **02 → 11** theo đúng thứ tự.
   Không chạy lại thư mục 00 ở bước này: nó tạo user mới nên mã OTP vừa điền sẽ không khớp.

---

## Đã sửa trong back-end (theo kết quả test)

### a) 4 API còn thiếu – đã thêm

| Test | API | Trước | Sau khi sửa |
|---|---|---|---|
| U11 | `PUT /users/me/password` (BUG_01) | 404 | Route alias trỏ về `updatePassword`, nhận cả `currentPassword` (Android) lẫn `oldPassword` (Web) |
| X01 | `POST /upload` (BUG_02) | 404 | `routes/systemRoutes.ts`: 1 ảnh, field `image`, Cloudinary thư mục `posts`, trả `201 {url}` |
| X02 | `GET /health` (BUG_18) | 404 | `200 {status, mongo, redis, uptime}`; trả 503 nếu MongoDB hoặc Redis mất kết nối |
| X03 | `GET /stats/dashboard` (BUG_18) | 404 | Chỉ admin: số bài chờ duyệt/đã duyệt, tổng user, user mới 7 ngày, bình luận, lượt thích |

### b) Lỗi trong code – đã sửa

| Test | Lỗi | Đã sửa ở |
|---|---|---|
| A05 | Email sai định dạng vẫn đăng ký được (BUG_17) | `authController.register`: kiểm tra định dạng email |
| R10 | Token đã đăng xuất vẫn dùng được (BUG_16) | `middleware/auth.ts`, `optionalAuth.ts`: tra danh sách thu hồi theo chính token (logout lưu token, token không có `jti`) |
| R04 | Đặt lại mật khẩu chấp nhận mật khẩu 3 ký tự | `authController.resetPassword`: kiểm tra `MIN_PASSWORD_LENGTH` |
| U20, D08, D09 | Tài khoản bị khóa/đã xóa vẫn dùng token cũ, vẫn đăng bài được | `middleware/auth.ts`: tra user theo `_id`; đã xóa → 401, bị khóa → 403; role lấy từ DB |
| D02 | `PUT /users/admin/:id/status` ghi đè mọi trường, kể cả mật khẩu | `userController.updateUserStatus`: chỉ nhận `status`, `role`, có kiểm tra enum |
| C05, C06 | Bình luận được vào bài chưa duyệt / không tồn tại | `commentController.createComment`: bài phải tồn tại, `approved`, chưa xóa |
| U14, P06, P07, C07, N10 | Dữ liệu sai trả 500 thay vì 400 | `middleware/error.ts`: CastError/BSONError/ValidationError → 400 |
| P21 | Duyệt bài không tồn tại → 500 | `services/posts/adminApprovePost.ts`: `AppError(404)` |
| P19 | Duyệt bài thiếu `pendingTagActions` → 500 | `postController.adminApprovePostController`: mặc định `[]` |

### c) Sửa file thiết kế `File_Thiet_Ke_Test_Case_Va_Bug_Report_Chuan.xlsx`

- API-39 / TC-REG-46: body đúng là `{"ids": [...], "status": "approved"}`, không phải `{"tagIds", "action"}`.
- API-12 / TC-REG-20: body duyệt bài cần thêm `"pendingTagActions": []`.
- API-13: ghim bài phải gửi `{"is_sticky": true}`, không gửi body thì bài không được ghim.
- API-01: mật khẩu tối thiểu **8** ký tự, không phải 6.
- API-07, API-16: tạo bài và bình luận trả **201**, không phải 200.
- Vòng 3/Vòng 4: ghi BUG_01, BUG_02 "đã sửa, Pass 100%" nhưng code nhánh main chưa có hai route này (đã thêm ở nhánh `claude/api-testing-report-acca7d`); nhiều assertion chấp nhận "200 hoặc 401/404" nên luôn Pass.

---

## Sự cố thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| `Test stack is not running` | Chạy `setup_test_env.ps1` trước |
| `Build failed` khi chạy setup | Cần internet cho lần build đầu (npm install). `back-end/Dockerfile` của nhánh main build lỗi xung đột peer dependency, nên bộ test dùng `Dockerfile.apitest` có `--legacy-peer-deps` |
| Cổng 5055 đang bị dùng | `.\setup_test_env.ps1 -Port 5056` và sửa `baseUrl` trong environment thành `http://localhost:5056/api` |
| Lỗi 429 Too Many Requests khi chạy bằng app Postman | `docker exec apitest_redis redis-cli FLUSHALL` |
| PowerShell báo không cho chạy script | Luôn chạy bằng `powershell -ExecutionPolicy Bypass -File ...` như trên |
| Duyệt bài lỗi 500 khi dùng MongoDB cài trên máy | Chức năng duyệt bài dùng transaction, MongoDB phải chạy dạng replica set (Atlas có sẵn; script setup đã tự cấu hình) |
