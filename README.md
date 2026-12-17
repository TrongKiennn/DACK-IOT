# Chậu cây thông minh – Nhóm 01

Hệ thống IoT gồm 3 phần (repo này chứa **backend**):

| Thành phần | Công nghệ | Thư mục |
|---|---|---|
| Mạch | ESP32 mô phỏng trên **Wokwi** (Arduino C++) | làm riêng trên Wokwi |
| Backend | **FastAPI** + MQTT (paho-mqtt) + **PostgreSQL** | `backend/` |
| Frontend | **Node-RED** + FlowFuse Dashboard 2 | làm riêng trên Node-RED |

MQTT broker: **HiveMQ public** (`broker.hivemq.com:1883`), prefix topic `smartpot/g01`.

## Tính năng đã làm

| ID | Tính năng | Ghi chú |
|---|---|---|
| 1 | Hiển thị độ ẩm không khí | ESP32 đọc DHT 1s/lần, publish trung bình 5 mẫu mỗi 5s → BE lưu PostgreSQL → FE gauge + biểu đồ |
| 2 | Tắt đèn LED cảnh báo | ESP32 bật LED khi độ ẩm KK < 40%, nút "Tắt cảnh báo" trên FE tắt LED qua MQTT |
| 3 | Hiển thị độ ẩm đất | ESP32 đọc 10s/lần, publish trung bình 1 phút/lần → BE lưu PostgreSQL → FE gauge + biểu đồ |
| 4 | Email nhắc tưới | BE nhận độ ẩm đất < 40% → gửi email qua SMTP (`smtplib`) tới các tài khoản đã đăng ký, nhắc lại mỗi 60 phút nếu đất vẫn khô |
| 5 | Đăng ký / đăng nhập | Email + mật khẩu, hash PBKDF2-SHA256 (có salt), lưu bảng `users` PostgreSQL, không dùng JWT |

## MQTT topics

| Topic | Chiều | Payload |
|---|---|---|
| `smartpot/g01/air/humidity` | ESP32 → BE | `{"humidity":55.2,"samples":5}` |
| `smartpot/g01/led/state` | ESP32 → BE (retained) | `{"led":"on","muted":false,"humidity":35.2,"threshold":40}` |
| `smartpot/g01/led/cmd` | BE → ESP32 | `{"action":"off"}` |
| `smartpot/g01/soil/moisture` | ESP32 → BE | `{"moisture":35.2,"adc":2650,"samples":6}` |

## API

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/health` | Trạng thái backend, MQTT |
| POST | `/api/auth/register` | `{"email","password","confirm_password"}` → 201 / 400 / 409 |
| POST | `/api/auth/login` | `{"email","password"}` → 200 `{"ok":true,"user":{...}}` / 401 |
| GET | `/api/air/latest` | Độ ẩm không khí mới nhất + trạng thái ("Không khí khô"...) |
| GET | `/api/air/history?limit=60` | Danh sách độ ẩm không khí gần nhất (tăng dần theo thời gian) |
| GET | `/api/led/status` | Trạng thái đèn LED mới nhất do ESP32 gửi lên |
| POST | `/api/led/off` | Publish lệnh tắt cảnh báo xuống ESP32 |
| GET | `/api/soil/latest` | Độ ẩm đất mới nhất + trạng thái ("Đất khô, cần tưới"...) |
| GET | `/api/soil/history?limit=60` | Danh sách độ ẩm đất gần nhất (tăng dần theo thời gian) |

Tài liệu Swagger: <http://localhost:8000/docs>

## Chạy hệ thống

### 0. MQTT Broker (HiveMQ public)

```
 ESP32 (Wokwi) ──MQTT──┐
 MQTTX ────────MQTT────┼──► broker.hivemq.com:1883 ◄──MQTT── FastAPI backend
```

Không cần cài broker. ESP32 (`firmware/sketch.ino`) và backend (`MQTT_HOST` trong `.env`) phải cùng trỏ tới `broker.hivemq.com`.
Broker công cộng: ai biết topic cũng publish/subscribe được, chỉ dùng cho demo.

**Test bằng MQTTX** (<https://mqttx.app>):
1. *New Connection* → Host `mqtt://broker.hivemq.com`, Port `1883`, không cần username/password.
2. *New Subscription* → `smartpot/g01/#` để thấy mọi message của hệ thống.
3. Publish giả lập ESP32 → topic `smartpot/g01/soil/moisture`, payload `{"moisture":35.2,"adc":2650,"samples":6}` → backend lưu DB, `GET /api/soil/latest` trả về giá trị mới.
4. Gọi `POST /api/led/off` trên Swagger → MQTTX nhận `{"action":"off"}` ở `smartpot/g01/led/cmd`.

**Backend FastAPI**: khởi động backend → `GET /api/health` phải trả `"mqtt_connected": true`; backend subscribe `led/state`, `soil/moisture` và publish lệnh vào `led/cmd`; backend subscribe `air/humidity`, `led/state`, `soil/moisture` và publish lệnh vào `led/cmd`.

### 1. Mạch (Wokwi)
Code ESP32 ở `firmware/sketch.ino`, chạy mô phỏng trên <https://wokwi.com>. ESP32 kết nối tới `broker.hivemq.com` (xem mục 0), publish/subscribe đúng các topic và payload ở bảng **MQTT topics**.

### 2. PostgreSQL
```bash
docker compose up -d postgres # tạo DB smartpot / user smartpot / pass smartpot ở cổng 5432
```
Hoặc dùng PostgreSQL có sẵn rồi sửa `DATABASE_URL` trong `backend/.env`. Bảng được tạo tự động từ các model SQLAlchemy (`backend/app/models.py`) khi backend khởi động.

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

### 4. Frontend (Node-RED)
Flow Node-RED làm riêng (không nằm trong repo), dùng node `http request` gọi các API ở bảng **API** tới `http://localhost:8000`. Body POST gửi dạng JSON.
