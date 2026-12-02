// Chạy: npm test (dùng Redis giả lập, không cần Redis thật)
import assert from "node:assert/strict";
import { once } from "node:events";
import net from "node:net";
import { test } from "node:test";

test("Redis treo hoặc mất kết nối không làm treo request", async () => {
  let frozen = false;
  let received = "";
  const sockets = new Set<net.Socket>();
  const server = net.createServer((socket) => {
    sockets.add(socket);
    socket.on("error", () => {});
    socket.on("data", (data) => {
      received += data;
      if (frozen) return;
      // Mỗi lệnh Redis bắt đầu bằng "*<số phần tử>", trả lời OK cho từng lệnh
      const commands = data.toString().match(/^\*\d+\r$/gm) ?? [];
      socket.write("+OK\r\n".repeat(commands.length));
    });
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  const { port } = server.address() as net.AddressInfo;
  process.env.REDIS_URL = `redis://127.0.0.1:${port}`;

  // Phải nạp sau khi đặt REDIS_URL vì module kết nối ngay khi được import
  const redis =
    require("../src/services/common/redis") as typeof import("../src/services/common/redis");
  const client = redis.default;
  if (!client.isReady) await once(client, "ready");

  // TTL = 0 phải xóa key, không gọi SETEX
  received = "";
  await redis.cacheUser("u1", null, 0);
  assert.match(received, /DEL\r\n/);
  assert.doesNotMatch(received, /SETEX/);

  // Redis treo nhưng kết nối chưa đứt: lệnh đang chờ phải được giải phóng
  frozen = true;
  const start = Date.now();
  assert.equal(await redis.checkRateLimit("rate:test", 1, 60), true);
  assert.ok(Date.now() - start < 5000, "request bị treo quá lâu");

  // Đã phát hiện sự cố: các lệnh sau phải trả về giá trị dự phòng ngay
  const next = Date.now();
  assert.equal(await redis.getCache("any"), null);
  assert.equal(await redis.isAccountLockedOut("a@b.c"), false);
  assert.equal(await redis.saveIdempotencyResult("id", 200, "{}"), false);
  await redis.incrementPostView("p1");
  assert.ok(Date.now() - next < 200, "lệnh không báo lỗi ngay");

  // Chức năng bảo mật phải báo lỗi, không được giả vờ thành công
  await assert.rejects(redis.addRevokedToken("token", 60));
  await assert.rejects(redis.getOTP("u1"));

  // Redis hoạt động lại: tự kết nối lại
  frozen = false;
  const ready = once(client, "ready");
  sockets.forEach((socket) => socket.destroy());
  await ready;

  client.destroy();
  server.close();
});
