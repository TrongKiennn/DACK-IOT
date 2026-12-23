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
| 6 | Che nắng tự động | ESP32 chạy độc lập (không qua BE/FE): LDR (GPIO35) đọc 2s/lần, trung bình 5 mẫu; > 2400 ADC thì che, < 2100 thì mở, nằm giữa giữ nguyên; phải vượt ngưỡng liên tục 20s mới quay servo (GPIO19) |
| 7 | Còi báo tưới nước | ESP32 bật còi (GPIO18) khi độ ẩm đất < 40%, tắt khi > 50%, gửi trạng thái 3s/lần; nút "Tắt còi" trên FE tạm tắt còi 10 giây qua MQTT, hết giờ mà đất vẫn khô thì còi kêu lại |
| 8 | Lưu dữ liệu lên ThingSpeak | ESP32 gửi thẳng (không qua BE/FE) bằng HTTP POST 30s/lần lên channel "Pot IoT": field1 độ ẩm KK, field2 ánh sáng (ADC), field3 độ ẩm đất; entry ID > 0 là ghi thành công |

## MQTT topics

| Topic | Chiều | Payload |
|---|---|---|
| `smartpot/g01/air/humidity` | ESP32 → BE | `{"humidity":55.2,"samples":5}` |
| `smartpot/g01/led/state` | ESP32 → BE (retained) | `{"led":"on","muted":false,"humidity":35.2,"threshold":40}` |
| `smartpot/g01/led/cmd` | BE → ESP32 | `{"action":"off"}` |
| `smartpot/g01/soil/moisture` | ESP32 → BE | `{"moisture":35.2,"adc":2650,"samples":6}` |
| `smartpot/g01/buzzer/state` | ESP32 → BE (3s/lần) | `{"buzzer":"off","muted":true,"remaining":7,"moisture":35.2}` |
| `smartpot/g01/buzzer/cmd` | BE → ESP32 | `{"action":"mute","seconds":10}` |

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
| GET | `/api/buzzer/status` | Trạng thái còi mới nhất do ESP32 gửi lên + nhãn ("Đang kêu", "Tạm tắt, còn 7 giây", "Tắt") |
| POST | `/api/buzzer/mute` | Publish lệnh tạm tắt còi `BUZZER_MUTE_SECONDS` giây xuống ESP32 |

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
5. Gọi `POST /api/buzzer/mute` trên Swagger → MQTTX nhận `{"action":"mute","seconds":10}` ở `smartpot/g01/buzzer/cmd`.

**Backend FastAPI**: khởi động backend → `GET /api/health` phải trả `"mqtt_connected": true`; backend subscribe `air/humidity`, `led/state`, `soil/moisture`, `buzzer/state` và publish lệnh vào `led/cmd`, `buzzer/cmd`.

### 1. Mạch (Wokwi)
Mô phỏng ESP32 trên Wokwi, kết nối tới `broker.hivemq.com` (xem mục 0), publish/subscribe đúng các topic và payload ở bảng **MQTT topics**.

| Bản | Link |
|---|---|
| Bản đầy đủ (ID 1, 2, 3, 6, 7, 8) | <https://wokwi.com/projects/483641769380315137> |

Cách chạy: mở link, bấm ▶ và để tab Wokwi hiển thị (tab bị ẩn chạy rất chậm). Nếu kẹt ở "Dang ket noi WiFi", bấm ↻ Restart.
Với ThingSpeak (ID 8), điền Write API Key của channel "Pot IoT" vào `THINGSPEAK_API_KEY` trong sketch. Không đưa key lên GitHub.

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

**Thời gian tạm tắt còi (ID 7)**: `BUZZER_MUTE_SECONDS` trong `backend/.env` (mặc định 10 giây).

### 4. Frontend (Node-RED)
Flow Node-RED dùng node `http request` gọi các API ở bảng **API** tới `http://localhost:8000`.

1. Cài Node-RED và Dashboard 2.0: `npm install -g node-red` rồi cài palette `@flowfuse/node-red-dashboard` (Menu → Manage palette).
2. Chạy: `node-red smartpot.json` (file flow đặt trong thư mục `node-red/` của repo).
3. Mở editor: <http://localhost:1880>
4. Mở website: <http://localhost:1880/dashboard/login>

Thứ tự bật hệ thống: Docker (PostgreSQL) → Backend → Wokwi → Node-RED.
