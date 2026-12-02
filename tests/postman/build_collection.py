"""Generates the full-API Postman collection (v2.1) for the Student Community Forum back-end.

Run: python build_collection.py  ->  writes Student_Forum_Full_API.postman_collection.json
Expectations follow the intended behaviour (code intent + REST conventions), so a failing
assertion points at a defect or a missing endpoint, not at the test.
"""
import json
from pathlib import Path

OUT = Path(__file__).with_name("Student_Forum_Full_API.postman_collection.json")
ZERO_ID = "000000000000000000000000"


def t(name, js):
    return f"pm.test({json.dumps(name, ensure_ascii=False)}, function () {{ {js} }});"


def status(code):
    return t(f"Mã trạng thái {code}", f"pm.response.to.have.status({code});")


def one_of(*codes):
    return t(f"Mã trạng thái thuộc {list(codes)}", f"pm.expect(pm.response.code).to.be.oneOf({list(codes)});")


def save(var, expr):
    return f"if (pm.response.code < 300) {{ pm.environment.set('{var}', {expr}); }}"


def j(path):
    """JS expression reading a field from the JSON body."""
    return f"pm.response.json(){path}"


def req(name, method, path, tok=None, body=None, tests=(), pre=None, headers=(), form=None):
    hdr = [{"key": k, "value": v} for k, v in headers]
    if tok:
        hdr.append({"key": "Authorization", "value": f"Bearer {{{{{tok}}}}}"})
    request = {"method": method, "header": hdr, "url": "{{baseUrl}}" + path}
    if body is not None:
        hdr.append({"key": "Content-Type", "value": "application/json"})
        request["body"] = {"mode": "raw", "raw": json.dumps(body, ensure_ascii=False, indent=2),
                           "options": {"raw": {"language": "json"}}}
    if form is not None:
        request["body"] = {"mode": "formdata", "formdata": form}
    events = []
    if pre:
        events.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": [pre]}})
    if tests:
        events.append({"listen": "test", "script": {"type": "text/javascript", "exec": list(tests)}})
    return {"name": name, "event": events, "request": request}


def folder(name, items, desc=""):
    # ASCII id (f00, f01, ...) so runners can pick folders without typing Vietnamese names
    return {"id": "f" + name[:2], "name": name, "description": desc, "item": items}


def register(code, label):
    var = f"email{code}"
    return req(f"S - Đăng ký sinh viên {code} ({label})", "POST", "/auth/register",
               body={"name": f"Sinh viên {code}", "email": f"{{{{{var}}}}}", "password": "{{userPassword}}"},
               pre=f"pm.environment.set('{var}', 'sv_{code.lower()}_' + Date.now() + '@forum.test');",
               tests=[status(201), t("Có token và userId", "pm.expect(pm.response.json()).to.have.property('token'); pm.expect(pm.response.json()).to.have.property('userId');"),
                      save(f"TOKEN_{code}", j(".token")), save(f"ID_{code}", j(".userId"))])


def login(name, email, password, tests, save_as=None):
    tests = list(tests)
    if save_as:
        tests.append(save(save_as, j(".token")))
    return req(name, "POST", "/auth/login", body={"email": email, "password": password}, tests=tests)


no_email = t("Không lộ email/mật khẩu ra công khai",
             "const s = JSON.stringify(pm.response.json()); pm.expect(s).to.not.include('\"email\"'); pm.expect(s).to.not.include('\"password\"');")

# ---------------------------------------------------------------- 00 Setup
setup = folder("00. Chuẩn bị dữ liệu", [
    login("S - Admin đăng nhập", "{{adminEmail}}", "{{adminPassword}}",
          [status(200), t("Vai trò admin", "pm.expect(pm.response.json().role).to.eql('admin');"), save("ADMIN_ID", j(".userId"))],
          save_as="ADMIN_TOKEN"),
    register("A", "tác giả chính"), register("B", "người dùng thứ hai"), register("C", "khóa tài khoản"),
    register("D", "OTP mật khẩu ngắn"), register("E", "OTP hợp lệ"), register("F", "admin xóa"), register("G", "tự xóa"),
    req("S - Admin tạo chủ đề chính", "POST", "/topics/admin", tok="ADMIN_TOKEN",
        body={"name": "{{topicName}}", "description": "Chủ đề dùng cho bộ kiểm thử API"},
        pre="pm.environment.set('topicName', 'Kiểm thử API ' + Date.now());",
        tests=[status(201), t("Chủ đề ở trạng thái approved", "pm.expect(pm.response.json().status).to.eql('approved');"),
               save("TOPIC_ID", j(".topicId"))]),
])

# ---------------------------------------------------------------- 01 Auth
lock_tests = [status(401)]
auth = folder("01. Xác thực (Auth)", [
    req("A01 - Đăng ký trùng email", "POST", "/auth/register",
        body={"name": "Trùng", "email": "{{emailA}}", "password": "{{userPassword}}"}, tests=[status(409)]),
    req("A02 - Đăng ký thiếu trường", "POST", "/auth/register", body={"email": "thieu@forum.test"}, tests=[status(400)]),
    req("A03 - Mật khẩu 7 ký tự (dưới biên)", "POST", "/auth/register",
        body={"name": "Biên dưới", "email": "bien7_{{$timestamp}}@forum.test", "password": "Abc1234"},
        tests=[status(400), t("Thông báo nêu ngưỡng 8 ký tự", "pm.expect(pm.response.json().error).to.include('8');")]),
    req("A04 - Mật khẩu 8 ký tự (đúng biên)", "POST", "/auth/register",
        body={"name": "Biên đúng", "email": "bien8_{{$timestamp}}@forum.test", "password": "Abc12345"}, tests=[status(201)]),
    req("A05 - Email sai định dạng [BUG_17]", "POST", "/auth/register",
        body={"name": "Email sai", "email": "email_sai_dinh_dang_{{$timestamp}}", "password": "{{userPassword}}"}, tests=[status(400)]),
    login("A06 - Đăng nhập đúng", "{{emailA}}", "{{userPassword}}",
          [status(200), t("Có token", "pm.expect(pm.response.json().token).to.be.a('string');")]),
    login("A07 - Sai mật khẩu", "{{emailA}}", "SaiMatKhau999", [status(401)]),
    req("A08 - Thiếu mật khẩu", "POST", "/auth/login", body={"email": "{{emailA}}"}, tests=[status(400)]),
    login("A09 - Email không tồn tại", "khongco_{{$timestamp}}@forum.test", "{{userPassword}}", [status(401)]),
    *[login(f"A10.{i} - Brute-force: sai mật khẩu lần {i} (user C)", "{{emailC}}", f"SaiLan{i}xx", lock_tests) for i in range(1, 6)],
    login("A10.6 - Đúng mật khẩu sau 5 lần sai -> bị khóa", "{{emailC}}", "{{userPassword}}",
          [status(401), t("Thông báo tài khoản bị khóa tạm thời", "pm.expect(pm.response.json().error).to.include('locked');")]),
    req("A11 - Gửi OTP thiếu email", "POST", "/auth/sendOtp", body={}, tests=[status(400)]),
    req("A12 - Gửi OTP email không tồn tại", "POST", "/auth/sendOtp", body={"email": "khongco@forum.test"}, tests=[status(404)]),
    req("A13 - Gửi OTP cho user D", "POST", "/auth/sendOtp", body={"email": "{{emailD}}"},
        tests=[status(200), t("success = true", "pm.expect(pm.response.json().success).to.eql(true);")]),
    req("A14 - Gửi OTP cho user E", "POST", "/auth/sendOtp", body={"email": "{{emailE}}"}, tests=[status(200)]),
], "Sau thư mục này cần điền OTP_D và OTP_E (mã in ở console back-end hoặc Redis key otp:reset-password:<userId>).")

otp = folder("02. Đặt lại mật khẩu (OTP) & Đăng xuất", [
    req("R01 - OTP sai", "POST", "/auth/resetPassword",
        body={"email": "{{emailE}}", "otpCode": "000000", "newPassword": "{{newPassword}}"},
        tests=[status(400), t("Thông báo OTP không chính xác", "pm.expect(pm.response.json().error).to.include('OTP');")]),
    req("R02 - Thiếu otpCode", "POST", "/auth/resetPassword", body={"email": "{{emailE}}", "newPassword": "{{newPassword}}"}, tests=[status(400)]),
    req("R03 - Email không tồn tại", "POST", "/auth/resetPassword",
        body={"email": "khongco@forum.test", "otpCode": "123456", "newPassword": "{{newPassword}}"}, tests=[status(404)]),
    req("R04 - OTP đúng nhưng mật khẩu mới 3 ký tự", "POST", "/auth/resetPassword",
        body={"email": "{{emailD}}", "otpCode": "{{OTP_D}}", "newPassword": "123"}, tests=[status(400)]),
    req("R05 - OTP đúng, mật khẩu mới hợp lệ", "POST", "/auth/resetPassword",
        body={"email": "{{emailE}}", "otpCode": "{{OTP_E}}", "newPassword": "{{newPassword}}"}, tests=[status(200)]),
    login("R06 - Đăng nhập bằng mật khẩu mới", "{{emailE}}", "{{newPassword}}", [status(200)]),
    req("R07 - Dùng lại OTP đã dùng", "POST", "/auth/resetPassword",
        body={"email": "{{emailE}}", "otpCode": "{{OTP_E}}", "newPassword": "{{userPassword}}"}, tests=[status(400)]),
    login("R08 - Đăng nhập lấy token để đăng xuất", "{{emailA}}", "{{userPassword}}", [status(200)], save_as="LOGOUT_TOKEN"),
    req("R09 - Đăng xuất", "POST", "/auth/logout", tok="LOGOUT_TOKEN", tests=[status(200)]),
    req("R10 - Token đã đăng xuất gọi /users/me [BUG_16]", "GET", "/users/me", tok="LOGOUT_TOKEN", tests=[status(401)]),
    req("R11 - Đăng xuất không có token", "POST", "/auth/logout", tests=[status(401)]),
])

# ---------------------------------------------------------------- 03 Users
users = folder("03. Người dùng (Users)", [
    req("U01 - Xem hồ sơ của tôi", "GET", "/users/me", tok="TOKEN_A",
        tests=[status(200), t("Đúng email, không trả mật khẩu", "const b = pm.response.json(); pm.expect(b.email).to.eql(pm.environment.get('emailA')); pm.expect(b).to.not.have.property('password');")]),
    req("U02 - /users/me không có token", "GET", "/users/me", tests=[status(401)]),
    req("U03 - /users/me token giả", "GET", "/users/me", headers=[("Authorization", "Bearer abc.def.ghi")], tests=[status(401)]),
    req("U04 - Cập nhật tên", "PUT", "/users/profile", tok="TOKEN_A", body={"name": "Sinh viên A (cập nhật)"},
        tests=[status(200), t("Tên đã đổi", "pm.expect(pm.response.json().name).to.eql('Sinh viên A (cập nhật)');")]),
    req("U05 - Tải ảnh đại diện [cần Cloudinary]", "PUT", "/users/profile", tok="TOKEN_A",
        form=[{"key": "avatar", "type": "file", "src": "fixtures/avatar.png"}],
        tests=[status(200), t("Có URL ảnh", "pm.expect(pm.response.json().avatar).to.match(/^https?:/);")]),
    req("U06 - Đổi mật khẩu: sai mật khẩu cũ", "PUT", "/users/password", tok="TOKEN_A",
        body={"oldPassword": "SaiMatKhau999", "newPassword": "{{newPassword}}"}, tests=[status(401)]),
    req("U07 - Đổi mật khẩu: mới 7 ký tự", "PUT", "/users/password", tok="TOKEN_A",
        body={"oldPassword": "{{userPassword}}", "newPassword": "Abc1234"}, tests=[status(400)]),
    req("U08 - Đổi mật khẩu hợp lệ", "PUT", "/users/password", tok="TOKEN_A",
        body={"oldPassword": "{{userPassword}}", "newPassword": "{{newPassword}}"}, tests=[status(200)]),
    login("U09 - Đăng nhập bằng mật khẩu mới", "{{emailA}}", "{{newPassword}}", [status(200)]),
    req("U10 - Đổi lại mật khẩu cũ", "PUT", "/users/password", tok="TOKEN_A",
        body={"oldPassword": "{{newPassword}}", "newPassword": "{{userPassword}}"}, tests=[status(200)]),
    req("U11 - Đổi mật khẩu kiểu Android PUT /users/me/password [BUG_01]", "PUT", "/users/me/password", tok="TOKEN_A",
        body={"currentPassword": "{{userPassword}}", "newPassword": "{{userPassword}}"},
        tests=[t("Endpoint tồn tại (không 404)", "pm.expect(pm.response.code).to.not.eql(404);"), status(200)]),
    req("U12 - Danh sách thành viên công khai", "GET", "/users?page=1&limit=10",
        tests=[status(200), t("Có mảng users", "pm.expect(pm.response.json().users).to.be.an('array');"), no_email]),
    req("U13 - Hồ sơ công khai user B", "GET", "/users/{{ID_B}}", tests=[status(200), no_email]),
    req("U14 - Hồ sơ với ID sai định dạng", "GET", "/users/abc", tests=[status(400)]),
    req("U15 - Admin xem danh sách user", "GET", "/users/admin?page=1&limit=20", tok="ADMIN_TOKEN",
        tests=[status(200), t("Có mảng users", "pm.expect(pm.response.json().users).to.be.an('array');")]),
    req("U16 - Sinh viên gọi API admin", "GET", "/users/admin", tok="TOKEN_A", tests=[status(403)]),
    req("U17 - Admin xem chi tiết user B", "GET", "/users/admin/{{ID_B}}", tok="ADMIN_TOKEN",
        tests=[status(200), t("Đúng email user B", "pm.expect(pm.response.json().email).to.eql(pm.environment.get('emailB'));")]),
    req("U18 - Admin khóa (ban) user B", "PUT", "/users/admin/{{ID_B}}/status", tok="ADMIN_TOKEN",
        body={"status": "banned"}, tests=[status(200), t("Trạng thái banned", "pm.expect(pm.response.json().status).to.eql('banned');")]),
    login("U19 - User B bị ban đăng nhập", "{{emailB}}", "{{userPassword}}", [status(403)]),
    req("U20 - Token cũ của user B bị ban vẫn dùng được?", "GET", "/users/me", tok="TOKEN_B",
        tests=[one_of(401, 403)]),
    req("U21 - Admin mở khóa user B", "PUT", "/users/admin/{{ID_B}}/status", tok="ADMIN_TOKEN",
        body={"status": "active"}, tests=[status(200)]),
    req("U22 - Admin tự sửa chính mình", "PUT", "/users/admin/{{ADMIN_ID}}/status", tok="ADMIN_TOKEN",
        body={"status": "banned"}, tests=[status(403)]),
    req("U23 - Sinh viên gọi API đổi trạng thái", "PUT", "/users/admin/{{ID_B}}/status", tok="TOKEN_A",
        body={"status": "banned"}, tests=[status(403)]),
])

# ---------------------------------------------------------------- 04 Posts
new_post = {"title": "Bài viết kiểm thử API {{$timestamp}}", "content": "Nội dung bài viết dùng cho bộ kiểm thử API tự động.",
            "topicId": "{{TOPIC_ID}}", "tags": []}
posts = folder("04. Bài viết (Posts)", [
    req("P01 - Khách xem bảng tin", "GET", "/posts?page=1&limit=10",
        tests=[status(200), t("Chỉ có bài approved", "pm.response.json().posts.forEach(p => pm.expect(p.status).to.eql('approved'));")]),
    req("P02 - Tạo bài viết (có x-request-id)", "POST", "/posts", tok="TOKEN_A", body=new_post,
        headers=[("x-request-id", "{{REQ_ID}}")],
        pre="pm.environment.set('REQ_ID', 'req-' + Date.now());",
        tests=[status(201), t("Trạng thái pending, có postId", "pm.expect(pm.response.json().status).to.eql('pending'); pm.expect(pm.response.json().postId).to.be.a('string');"),
               save("POST_ID", j(".postId"))]),
    req("P03 - Gửi lại cùng x-request-id (Idempotency)", "POST", "/posts", tok="TOKEN_A", body=new_post,
        headers=[("x-request-id", "{{REQ_ID}}")],
        tests=[status(201), t("Trả lại đúng bài cũ", "pm.expect(pm.response.json().postId).to.eql(pm.environment.get('POST_ID'));")]),
    req("P04 - Tạo bài không có token", "POST", "/posts", body=new_post, tests=[status(401)]),
    req("P05 - Chủ đề không tồn tại", "POST", "/posts", tok="TOKEN_A", body={**new_post, "topicId": ZERO_ID}, tests=[status(404)]),
    req("P06 - Tiêu đề 3 ký tự (tối thiểu 5)", "POST", "/posts", tok="TOKEN_A", body={**new_post, "title": "abc"}, tests=[status(400)]),
    req("P07 - Thiếu nội dung", "POST", "/posts", tok="TOKEN_A", body={k: v for k, v in new_post.items() if k != "content"}, tests=[status(400)]),
    req("P08 - Tạo bài thứ 2 (để duyệt theo body mẫu)", "POST", "/posts", tok="TOKEN_A", body=new_post,
        tests=[status(201), save("POST2_ID", j(".postId"))]),
    req("P09 - Tạo bài thứ 3 (giữ pending)", "POST", "/posts", tok="TOKEN_A", body=new_post,
        tests=[status(201), save("POST3_ID", j(".postId"))]),
    req("P10 - Khách xem bài pending", "GET", "/posts/{{POST_ID}}", tests=[status(404)]),
    req("P11 - Tác giả xem bài pending của mình", "GET", "/posts/{{POST_ID}}", tok="TOKEN_A",
        tests=[status(200), t("Trạng thái pending", "pm.expect(pm.response.json().status).to.eql('pending');")]),
    req("P12 - Người khác xem bài pending", "GET", "/posts/{{POST_ID}}", tok="TOKEN_B", tests=[status(404)]),
    req("P13 - ID bài viết sai định dạng", "GET", "/posts/abc", tests=[status(400)]),
    req("P14 - Tác giả sửa bài", "PUT", "/posts/{{POST_ID}}", tok="TOKEN_A",
        body={"title": "Tiêu đề đã chỉnh sửa", "content": "Nội dung đã được chỉnh sửa bổ sung."},
        tests=[status(200), t("Tiêu đề mới", "pm.expect(pm.response.json().title).to.eql('Tiêu đề đã chỉnh sửa');")]),
    req("P15 - Người khác sửa bài", "PUT", "/posts/{{POST_ID}}", tok="TOKEN_B", body={"title": "Sửa trái phép"}, tests=[status(403)]),
    req("P16 - Admin xem bài mọi trạng thái", "GET", "/posts/admin/{{POST_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("P17 - Sinh viên gọi API xem bài của admin", "GET", "/posts/admin/{{POST_ID}}", tok="TOKEN_A", tests=[status(403)]),
    req("P18 - Sinh viên duyệt bài", "POST", "/posts/admin/approve/{{POST_ID}}", tok="TOKEN_A",
        body={"newPostStatus": "approved"}, tests=[status(403)]),
    req("P19 - Admin duyệt bài theo body trong file thiết kế (thiếu pendingTagActions)", "POST", "/posts/admin/approve/{{POST2_ID}}",
        tok="ADMIN_TOKEN", body={"newPostStatus": "approved", "reason": "Bài viết đạt tiêu chuẩn học thuật"},
        tests=[t("Không được lỗi 500 (trả 200 hoặc 400)", "pm.expect(pm.response.code).to.be.oneOf([200, 400]);")]),
    req("P20 - Admin duyệt bài (đủ trường)", "POST", "/posts/admin/approve/{{POST_ID}}", tok="ADMIN_TOKEN",
        body={"newPostStatus": "approved", "pendingTagActions": [], "reason": "Đạt"},
        tests=[status(200), t("Trạng thái approved", "pm.expect(pm.response.json().status).to.eql('approved');")]),
    req("P21 - Admin duyệt bài không tồn tại", "POST", f"/posts/admin/approve/{ZERO_ID}", tok="ADMIN_TOKEN",
        body={"newPostStatus": "approved", "pendingTagActions": []}, tests=[status(404)]),
    req("P22 - Khách xem bài đã duyệt", "GET", "/posts/{{POST_ID}}", tests=[status(200)]),
    req("P23 - Bảng tin có bài vừa duyệt", "GET", "/posts?page=1&limit=50&sortBy=latest",
        tests=[status(200), t("Có POST_ID", "pm.expect(pm.response.json().posts.map(p => p.postId)).to.include(pm.environment.get('POST_ID'));")]),
    req("P24 - Admin ghim bài", "PUT", "/posts/admin/sticky/{{POST_ID}}", tok="ADMIN_TOKEN", body={"is_sticky": True},
        tests=[status(200), t("is_sticky = true", "pm.expect(pm.response.json().is_sticky).to.eql(true);")]),
    req("P25 - Sinh viên ghim bài", "PUT", "/posts/admin/sticky/{{POST_ID}}", tok="TOKEN_A", body={"is_sticky": True}, tests=[status(403)]),
    req("P26 - Người khác xóa bài", "DELETE", "/posts/{{POST_ID}}", tok="TOKEN_B", tests=[status(403)]),
    req("P27 - Tác giả xóa bài 2", "DELETE", "/posts/{{POST2_ID}}", tok="TOKEN_A", tests=[status(200)]),
    req("P28 - Xem bài đã xóa", "GET", "/posts/{{POST2_ID}}", tok="TOKEN_A", tests=[status(404)]),
    req("P29 - Sinh viên khôi phục bài", "PUT", "/posts/admin/restore/{{POST2_ID}}", tok="TOKEN_A", tests=[status(403)]),
    req("P30 - Admin khôi phục bài", "PUT", "/posts/admin/restore/{{POST2_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
])

# ---------------------------------------------------------------- 05 Comments
comments = folder("05. Bình luận (Comments)", [
    req("C01 - Bình luận bài đã duyệt", "POST", "/comments", tok="TOKEN_A", body={"postId": "{{POST_ID}}", "content": "Bình luận kiểm thử."},
        tests=[status(201), t("Có commentId", "pm.expect(pm.response.json().commentId).to.be.a('string');"), save("COMMENT_ID", j(".commentId"))]),
    req("C02 - Thiếu nội dung", "POST", "/comments", tok="TOKEN_A", body={"postId": "{{POST_ID}}"}, tests=[status(400)]),
    req("C03 - Không có token", "POST", "/comments", body={"postId": "{{POST_ID}}", "content": "x"}, tests=[status(401)]),
    req("C04 - User B trả lời bình luận", "POST", "/comments", tok="TOKEN_B",
        body={"postId": "{{POST_ID}}", "parentId": "{{COMMENT_ID}}", "content": "Trả lời kiểm thử."},
        tests=[status(201), save("REPLY_ID", j(".commentId"))]),
    req("C05 - Bình luận vào bài pending", "POST", "/comments", tok="TOKEN_B", body={"postId": "{{POST3_ID}}", "content": "Không được phép."},
        tests=[one_of(403, 404)]),
    req("C06 - Bình luận vào bài không tồn tại", "POST", "/comments", tok="TOKEN_B", body={"postId": ZERO_ID, "content": "Không được phép."},
        tests=[status(404)]),
    req("C07 - postId sai định dạng", "POST", "/comments", tok="TOKEN_B", body={"postId": "abc", "content": "x"}, tests=[status(400)]),
    req("C08 - Lấy bình luận của bài", "GET", "/comments?postId={{POST_ID}}&page=1&limit=20",
        tests=[status(200), t("Có COMMENT_ID", "pm.expect(pm.response.json().comments.map(c => c.commentId)).to.include(pm.environment.get('COMMENT_ID'));")]),
    req("C09 - Tác giả sửa bình luận", "PUT", "/comments/{{COMMENT_ID}}", tok="TOKEN_A", body={"content": "Bình luận đã sửa."},
        tests=[status(200), t("Nội dung mới", "pm.expect(pm.response.json().content).to.eql('Bình luận đã sửa.');")]),
    req("C10 - Người khác sửa bình luận", "PUT", "/comments/{{COMMENT_ID}}", tok="TOKEN_B", body={"content": "Sửa trái phép"}, tests=[status(403)]),
    req("C11 - Sửa với nội dung rỗng", "PUT", "/comments/{{COMMENT_ID}}", tok="TOKEN_A", body={"content": "   "}, tests=[status(400)]),
    req("C12 - Người khác xóa bình luận", "DELETE", "/comments/{{COMMENT_ID}}", tok="TOKEN_B", tests=[status(403)]),
    req("C13 - Admin xem mọi bình luận", "GET", "/comments/admin?page=1&limit=20", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("C14 - Sinh viên gọi API admin bình luận", "GET", "/comments/admin", tok="TOKEN_A", tests=[status(403)]),
    req("C15 - Tác giả xóa trả lời", "DELETE", "/comments/{{REPLY_ID}}", tok="TOKEN_B", tests=[status(200)]),
    req("C16 - Sinh viên khôi phục bình luận", "PUT", "/comments/admin/restore/{{REPLY_ID}}", tok="TOKEN_A", tests=[status(403)]),
    req("C17 - Admin khôi phục bình luận", "PUT", "/comments/admin/restore/{{REPLY_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
])

# ---------------------------------------------------------------- 06 Likes
likes = folder("06. Lượt thích (Likes)", [
    req("L01 - Thích bài viết", "POST", "/likes/post/{{POST_ID}}", tok="TOKEN_B",
        tests=[status(200), t("isLiked = true", "pm.expect(pm.response.json().isLiked).to.eql(true);")]),
    req("L02 - Xem trạng thái thích", "GET", "/likes?targetType=post&targetId={{POST_ID}}", tok="TOKEN_B",
        tests=[status(200), t("isLiked = true", "pm.expect(pm.response.json().isLiked).to.eql(true);")]),
    req("L03 - Bỏ thích (toggle)", "POST", "/likes/post/{{POST_ID}}", tok="TOKEN_B",
        tests=[status(200), t("isLiked = false", "pm.expect(pm.response.json().isLiked).to.eql(false);")]),
    req("L04 - Thích lại (để tạo thông báo)", "POST", "/likes/post/{{POST_ID}}", tok="TOKEN_B", tests=[status(200)]),
    req("L05 - Thích bài pending", "POST", "/likes/post/{{POST3_ID}}", tok="TOKEN_B", tests=[status(404)]),
    req("L06 - targetType không hợp lệ", "POST", "/likes/abc/{{POST_ID}}", tok="TOKEN_B", tests=[status(400)]),
    req("L07 - Thích bình luận", "POST", "/likes/comment/{{COMMENT_ID}}", tok="TOKEN_B",
        tests=[status(200), t("isLiked = true", "pm.expect(pm.response.json().isLiked).to.eql(true);")]),
    req("L08 - Thích khi chưa đăng nhập", "POST", "/likes/post/{{POST_ID}}", tests=[status(401)]),
    req("L09 - Xem trạng thái thiếu targetType", "GET", "/likes?targetId={{POST_ID}}", tests=[status(400)]),
])

# ---------------------------------------------------------------- 07 Notifications
noti = folder("07. Thông báo (Notifications)", [
    req("N01 - Danh sách thông báo của A", "GET", "/notifications?page=1&limit=15", tok="TOKEN_A",
        tests=[status(200), t("Có ít nhất 1 thông báo", "pm.expect(pm.response.json().notifications.length).to.be.above(0);"),
               save("NOTI_ID", j(".notifications[0].notificationId"))]),
    req("N02 - Không có token", "GET", "/notifications", tests=[status(401)]),
    req("N03 - User B đánh dấu thông báo của A", "PATCH", "/notifications/{{NOTI_ID}}/read", tok="TOKEN_B", tests=[status(404)]),
    req("N04 - Đánh dấu 1 thông báo đã đọc", "PATCH", "/notifications/{{NOTI_ID}}/read", tok="TOKEN_A", tests=[status(200)]),
    req("N05 - Đánh dấu tất cả đã đọc", "PATCH", "/notifications/read-all", tok="TOKEN_A", tests=[status(200)]),
    req("N06 - Không còn thông báo chưa đọc", "GET", "/notifications?is_read=false", tok="TOKEN_A",
        tests=[status(200), t("unreadCount = 0", "pm.expect(pm.response.json().unreadCount).to.eql(0);")]),
    req("N07 - User B xóa thông báo của A", "DELETE", "/notifications/{{NOTI_ID}}", tok="TOKEN_B", tests=[status(404)]),
    req("N08 - Xóa thông báo", "DELETE", "/notifications/{{NOTI_ID}}", tok="TOKEN_A", tests=[status(200)]),
    req("N09 - Xóa lại thông báo đã xóa", "DELETE", "/notifications/{{NOTI_ID}}", tok="TOKEN_A", tests=[status(404)]),
    req("N10 - ID thông báo sai định dạng", "PATCH", "/notifications/abc/read", tok="TOKEN_A", tests=[one_of(400, 404)]),
])

# ---------------------------------------------------------------- 08 Topics
topics = folder("08. Chủ đề (Topics)", [
    req("T01 - Khách xem danh sách chủ đề", "GET", "/topics?page=1&limit=50",
        tests=[status(200), t("Có TOPIC_ID", "pm.expect(pm.response.json().topics.map(x => x.topicId)).to.include(pm.environment.get('TOPIC_ID'));")]),
    req("T02 - Admin xem danh sách", "GET", "/topics/admin?page=1&limit=20", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("T03 - Sinh viên gọi API admin", "GET", "/topics/admin", tok="TOKEN_A", tests=[status(403)]),
    req("T04 - Không có token", "GET", "/topics/admin", tests=[status(401)]),
    req("T05 - Tạo trùng tên", "POST", "/topics/admin", tok="ADMIN_TOKEN", body={"name": "{{topicName}}"}, tests=[status(400)]),
    req("T06 - Tạo tên rỗng", "POST", "/topics/admin", tok="ADMIN_TOKEN", body={"name": "  "}, tests=[status(400)]),
    req("T07 - Sinh viên tạo chủ đề", "POST", "/topics/admin", tok="TOKEN_A", body={"name": "Trái phép"}, tests=[status(403)]),
    req("T08 - Admin tạo chủ đề 2", "POST", "/topics/admin", tok="ADMIN_TOKEN",
        body={"name": "Chủ đề phụ {{$timestamp}}", "description": "Dùng để thử xóa/khôi phục"},
        tests=[status(201), save("TOPIC2_ID", j(".topicId"))]),
    req("T09 - Xem chi tiết chủ đề", "GET", "/topics/admin/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("T10 - ID chủ đề sai định dạng", "GET", "/topics/admin/abc", tok="ADMIN_TOKEN", tests=[status(400)]),
    req("T11 - Sửa mô tả", "PUT", "/topics/admin/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", body={"description": "Mô tả đã cập nhật"},
        tests=[status(200), t("Mô tả mới", "pm.expect(pm.response.json().description).to.eql('Mô tả đã cập nhật');")]),
    req("T12 - Sửa với body rỗng", "PUT", "/topics/admin/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", body={}, tests=[status(400)]),
    req("T13 - Xóa mềm chủ đề", "DELETE", "/topics/admin/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("T14 - Chủ đề đã xóa không còn trong danh sách", "GET", "/topics?page=1&limit=50",
        tests=[status(200), t("Không có TOPIC2_ID", "pm.expect(pm.response.json().topics.map(x => x.topicId)).to.not.include(pm.environment.get('TOPIC2_ID'));")]),
    req("T15 - Xóa lại chủ đề đã xóa", "DELETE", "/topics/admin/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", tests=[status(404)]),
    req("T16 - Khôi phục chủ đề", "PUT", "/topics/admin/restore/{{TOPIC2_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
])

# ---------------------------------------------------------------- 09 Tags
tags = folder("09. Thẻ (Tags)", [
    req("G01 - Khách xem danh sách thẻ", "GET", "/tags?page=1&limit=30", tests=[status(200)]),
    req("G02 - Admin tạo thẻ", "POST", "/tags/admin", tok="ADMIN_TOKEN", body={"name": "{{tagName}}", "topicId": "{{TOPIC_ID}}"},
        pre="pm.environment.set('tagName', 'postman-' + Date.now());",
        tests=[status(201), save("TAG_ID", j(".tagId"))]),
    req("G03 - Tạo trùng tên", "POST", "/tags/admin", tok="ADMIN_TOKEN", body={"name": "{{tagName}}"}, tests=[status(400)]),
    req("G04 - Thiếu tên", "POST", "/tags/admin", tok="ADMIN_TOKEN", body={}, tests=[status(400)]),
    req("G05 - Sinh viên tạo thẻ", "POST", "/tags/admin", tok="TOKEN_A", body={"name": "trai-phep"}, tests=[status(403)]),
    req("G06 - Admin xem danh sách thẻ", "GET", "/tags/admin?page=1&limit=30", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("G07 - Sinh viên gọi API admin", "GET", "/tags/admin", tok="TOKEN_A", tests=[status(403)]),
    req("G08 - Xem chi tiết thẻ", "GET", "/tags/admin/{{TAG_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("G09 - ID thẻ sai định dạng", "GET", "/tags/admin/abc", tok="ADMIN_TOKEN", tests=[status(400)]),
    req("G10 - Đổi tên thẻ", "PUT", "/tags/admin/{{TAG_ID}}", tok="ADMIN_TOKEN", body={"name": "{{tagName}}-upd"}, tests=[status(200)]),
    req("G11 - Sửa với body rỗng", "PUT", "/tags/admin/{{TAG_ID}}", tok="ADMIN_TOKEN", body={}, tests=[status(400)]),
    req("G12 - Duyệt hàng loạt", "PATCH", "/tags/admin/bulk", tok="ADMIN_TOKEN", body={"ids": ["{{TAG_ID}}"], "status": "approved"},
        tests=[status(200)]),
    req("G13 - Duyệt hàng loạt danh sách rỗng", "PATCH", "/tags/admin/bulk", tok="ADMIN_TOKEN", body={"ids": [], "status": "approved"},
        tests=[status(400)]),
    req("G14 - Xóa mềm thẻ", "DELETE", "/tags/admin/{{TAG_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    req("G15 - Xóa lại thẻ đã xóa", "DELETE", "/tags/admin/{{TAG_ID}}", tok="ADMIN_TOKEN", tests=[status(404)]),
    req("G16 - Khôi phục thẻ", "PUT", "/tags/admin/restore/{{TAG_ID}}", tok="ADMIN_TOKEN", tests=[status(200)]),
])

# ---------------------------------------------------------------- 10 Missing endpoints from the design file
missing = folder("10. API có trong thiết kế nhưng chưa có ở back-end", [
    req("X01 - POST /upload [BUG_02]", "POST", "/upload", tok="TOKEN_A",
        form=[{"key": "image", "type": "file", "src": "fixtures/avatar.png"}],
        tests=[t("Endpoint tồn tại (không 404)", "pm.expect(pm.response.code).to.not.eql(404);")]),
    req("X02 - GET /health [BUG_18]", "GET", "/health", tests=[status(200)]),
    req("X03 - GET /stats/dashboard [BUG_18]", "GET", "/stats/dashboard", tok="ADMIN_TOKEN", tests=[status(200)]),
])

# ---------------------------------------------------------------- 11 Destructive user flows (last)
destructive = folder("11. Người dùng – thao tác xóa/khóa (chạy cuối)", [
    req("D01 - API đổi trạng thái nhận cả trường password", "PUT", "/users/admin/{{ID_F}}/status", tok="ADMIN_TOKEN",
        body={"status": "active", "password": "plain-text-pass"}, tests=[one_of(200, 400)]),
    login("D02 - User F vẫn đăng nhập được bằng mật khẩu cũ", "{{emailF}}", "{{userPassword}}", [status(200)]),
    req("D03 - Sinh viên xóa user khác", "DELETE", "/users/admin/{{ID_F}}", tok="TOKEN_A", tests=[status(403)]),
    req("D04 - Admin xóa user F", "DELETE", "/users/admin/{{ID_F}}", tok="ADMIN_TOKEN", tests=[status(200)]),
    login("D05 - User F đã xóa đăng nhập", "{{emailF}}", "{{userPassword}}", [status(401)]),
    req("D06 - Admin xóa lại user F", "DELETE", "/users/admin/{{ID_F}}", tok="ADMIN_TOKEN", tests=[status(404)]),
    req("D07 - User G tự xóa tài khoản", "DELETE", "/users/me", tok="TOKEN_G", tests=[status(200)]),
    req("D08 - Token của tài khoản đã xóa gọi /users/me", "GET", "/users/me", tok="TOKEN_G", tests=[one_of(401, 404)]),
    req("D09 - Tài khoản đã xóa vẫn đăng bài?", "POST", "/posts", tok="TOKEN_G", body=new_post, tests=[one_of(401, 403)]),
])

collection = {
    "info": {
        "name": "Student Forum – Full API Test (51 endpoint + 4 API thiếu)",
        "description": "Kiểm thử toàn bộ 51 endpoint của back-end và 4 endpoint có trong file thiết kế nhưng chưa được cài đặt. "
                       "Chạy theo thứ tự thư mục. Sau thư mục 01 cần điền OTP_D, OTP_E (mã OTP in ở console back-end).",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "item": [setup, auth, otp, users, posts, comments, likes, noti, topics, tags, missing, destructive],
}

if __name__ == "__main__":
    OUT.write_text(json.dumps(collection, ensure_ascii=False, indent=2), encoding="utf-8")
    n = sum(len(f["item"]) for f in collection["item"])
    print(f"wrote {OUT.name}: {n} requests")
