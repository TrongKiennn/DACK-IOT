# Chậu cây thông minh – Nhóm 01

Hệ thống IoT gồm 3 phần (repo này chứa **backend**):

| Thành phần | Công nghệ | Thư mục |
|---|---|---|
| Mạch | ESP32 mô phỏng trên **Wokwi** (Arduino C++) | làm riêng trên Wokwi |
| Backend | **FastAPI** + MQTT (paho-mqtt) + **PostgreSQL** | `backend/` |
| Frontend | **Node-RED** + FlowFuse Dashboard 2 | làm riêng trên Node-RED |

MQTT broker: **Eclipse Mosquitto** chạy trên máy tính (`localhost:1883`, WebSocket `9001`), prefix topic `smartpot/g01`. Xem mục **MQTT Broker (Mosquitto)** bên dưới.

## Tính năng đã làm

| ID | Tính năng | Ghi chú |
|---|---|---|
| 2 | Tắt đèn LED cảnh báo | ESP32 bật LED khi độ ẩm KK < 40%, nút "Tắt cảnh báo" trên FE tắt LED qua MQTT |
| 3 | Hiển thị độ ẩm đất | ESP32 đọc 10s/lần, publish trung bình 1 phút/lần → BE lưu PostgreSQL → FE gauge + biểu đồ |
| 4 | Email nhắc tưới | BE nhận độ ẩm đất < 40% → gửi email qua SMTP (`smtplib`) tới các tài khoản đã đăng ký, nhắc lại mỗi 60 phút nếu đất vẫn khô |
| 5 | Đăng ký / đăng nhập | Email + mật khẩu, hash PBKDF2-SHA256 (có salt), lưu bảng `users` PostgreSQL, không dùng JWT |

## MQTT topics

| Topic | Chiều | Payload |
|---|---|---|
| `smartpot/g01/led/state` | ESP32 → BE (retained) | `{"led":"on","muted":false,"humidity":35.2,"threshold":40}` |
| `smartpot/g01/led/cmd` | BE → ESP32 | `{"action":"off"}` |
| `smartpot/g01/soil/moisture` | ESP32 → BE | `{"moisture":35.2,"adc":2650,"samples":6}` |

## API

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/health` | Trạng thái backend, MQTT |
| POST | `/api/auth/register` | `{"email","password","confirm_password"}` → 201 / 400 / 409 |
| POST | `/api/auth/login` | `{"email","password"}` → 200 `{"ok":true,"user":{...}}` / 401 |
| GET | `/api/led/status` | Trạng thái đèn LED mới nhất do ESP32 gửi lên |
| POST | `/api/led/off` | Publish lệnh tắt cảnh báo xuống ESP32 |
| GET | `/api/soil/latest` | Độ ẩm đất mới nhất + trạng thái ("Đất khô, cần tưới"...) |
| GET | `/api/soil/history?limit=60` | Danh sách độ ẩm đất gần nhất (tăng dần theo thời gian) |
| GET | `/api/email/latest` | Email nhắc tưới gửi gần nhất (thời gian, người nhận, kết quả) |
| POST | `/api/email/test` | Gửi email thử để kiểm tra cấu hình SMTP |

Tài liệu Swagger: <http://localhost:8000/docs>

## Chạy hệ thống

### 0. MQTT Broker (Eclipse Mosquitto)

```
 ESP32 (Wokwi) ──MQTT──┐
 MQTTX ────────MQTT────┼──► Mosquitto (máy tính :1883 / ws :9001) ◄──MQTT── FastAPI backend
                       │
```

**Chạy broker** (cấu hình ở `mosquitto/config/mosquitto.conf`):
```bash
docker compose up -d mosquitto          # cần Docker Desktop đang chạy
docker logs -f smartpot-mosquitto       # xem log kết nối / subscribe
```
Không dùng Docker: `winget install EclipseFoundation.Mosquitto`, rồi chạy
`"C:\Program Files\mosquitto\mosquitto.exe" -c mosquitto\config\mosquitto.conf -v`
(comment 2 dòng `persistence` trong file conf, và dừng service *Mosquitto Broker* mặc định nếu nó đang chiếm cổng 1883).

**Test bằng MQTTX** (<https://mqttx.app>):
1. *New Connection* → Host `mqtt://localhost`, Port `1883` (MQTTX Web: `ws://localhost`, Port `9001`, Path `/mqtt`), không cần username/password.
2. *New Subscription* → `smartpot/g01/#` để thấy mọi message của hệ thống.
3. Publish giả lập ESP32 → topic `smartpot/g01/soil/moisture`, payload `{"moisture":35.2,"adc":2650,"samples":6}` → backend lưu DB, `GET /api/soil/latest` trả về giá trị mới.
4. Gọi `POST /api/led/off` trên Swagger → MQTTX nhận `{"action":"off"}` ở `smartpot/g01/led/cmd`.

**Kết nối ESP32 trên Wokwi**: Wokwi chạy mô phỏng trên cloud nên **không thấy `localhost` của máy bạn**. Chọn 1 cách:

| Cách | Cấu hình trong code ESP32 |
|---|---|
| **Wokwi for VS Code** (khuyên dùng – có sẵn Private IoT Gateway) | `mqtt_server = "host.wokwi.internal"`, port `1883`, WiFi `Wokwi-GUEST` |
| **Wokwi trên trình duyệt + Private Gateway** (cần Wokwi Club): tải `wokwigw` tại <https://github.com/wokwi/wokwigw/releases>, chạy nó, trong Wokwi nhấn **F1 → Enable Private Wokwi IoT Gateway** | `mqtt_server = "host.wokwi.internal"`, port `1883` |
| **Wokwi trên trình duyệt + TCP tunnel** (miễn phí): `ssh -p 443 -R0:localhost:1883 tcp@a.pinggy.io` (hoặc `ngrok tcp 1883`) → lấy host:port công khai | `mqtt_server = "<host tunnel>"`, port `<port tunnel>` — nên đặt `allow_anonymous false` + `password_file` khi public broker |

Topic/payload trong code ESP32 giữ nguyên như bảng **MQTT topics**. Kiểm tra: log broker hiện `New client connected ... as <client-id ESP32>` và MQTTX (đang sub `smartpot/g01/#`) nhận được dữ liệu cảm biến.

**Backend FastAPI**: `backend/.env` đặt `MQTT_HOST=localhost`, `MQTT_PORT=1883` (mặc định trong `.env.example`). Khởi động backend → `GET /api/health` phải trả `"mqtt_connected": true`; backend subscribe `led/state`, `soil/moisture` và publish lệnh vào `led/cmd`.

### 1. Mạch (Wokwi)
Code ESP32 lập trình trực tiếp trên <https://wokwi.com> (không nằm trong repo). ESP32 kết nối tới Mosquitto (xem mục 0), publish/subscribe đúng các topic và payload ở bảng **MQTT topics**.

### 2. PostgreSQL
```bash
docker compose up -d postgres # tạo DB smartpot / user smartpot / pass smartpot ở cổng 5432
```
Hoặc dùng PostgreSQL có sẵn rồi sửa `DATABASE_URL` trong `backend/.env`. Bảng được tạo tự động từ `backend/schema.sql` khi backend khởi động.

### 3. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

**Cấu hình email (ID 4)** trong `backend/.env`:
- Gmail: bật xác minh 2 bước → tạo *App Password* tại <https://myaccount.google.com/apppasswords> → điền vào `SMTP_USER` / `SMTP_PASSWORD`.
- Email cảnh báo được gửi tới **tất cả tài khoản đã đăng ký**; `ALERT_EMAIL_TO` chỉ dùng khi chưa có tài khoản nào.
- Kiểm tra nhanh bằng nút **Gửi email thử** trên dashboard hoặc `POST /api/email/test`.

### 4. Frontend (Node-RED)
Flow Node-RED làm riêng (không nằm trong repo), dùng node `http request` gọi các API ở bảng **API** tới `http://localhost:8000`. Body POST gửi dạng JSON.
