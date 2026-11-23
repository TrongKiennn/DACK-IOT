# Chậu cây thông minh – Nhóm 01

Hệ thống IoT gồm 3 phần (repo này chứa **backend**):

| Thành phần | Công nghệ | Thư mục |
|---|---|---|
| Mạch | ESP32 mô phỏng trên **Wokwi** (Arduino C++) | làm riêng trên Wokwi |
| Backend | **FastAPI** + MQTT (paho-mqtt) | `backend/` |
| Frontend | **Node-RED** + FlowFuse Dashboard 2 | làm riêng trên Node-RED |

MQTT broker mặc định: `broker.hivemq.com:1883` (Wokwi truy cập được), prefix topic `smartpot/g01`.

## Tính năng đã làm

| ID | Tính năng | Ghi chú |
|---|---|---|
| 2 | Tắt đèn LED cảnh báo | ESP32 bật LED khi độ ẩm KK < 40%, nút "Tắt cảnh báo" trên FE tắt LED qua MQTT |

## MQTT topics

| Topic | Chiều | Payload |
|---|---|---|
| `smartpot/g01/led/state` | ESP32 → BE (retained) | `{"led":"on","muted":false,"humidity":35.2,"threshold":40}` |
| `smartpot/g01/led/cmd` | BE → ESP32 | `{"action":"off"}` |

## API

| Method | Path | Mô tả |
|---|---|---|
| GET | `/api/health` | Trạng thái backend, MQTT |
| GET | `/api/led/status` | Trạng thái đèn LED mới nhất do ESP32 gửi lên |
| POST | `/api/led/off` | Publish lệnh tắt cảnh báo xuống ESP32 |

Tài liệu Swagger: <http://localhost:8000/docs>

## Chạy hệ thống

### 1. Mạch (Wokwi)
Code ESP32 lập trình trực tiếp trên <https://wokwi.com> (không nằm trong repo). ESP32 kết nối cùng MQTT broker, publish/subscribe đúng các topic và payload ở bảng **MQTT topics**.

### 2. Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\activate        # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env        # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend (Node-RED)
Flow Node-RED làm riêng (không nằm trong repo), dùng node `http request` gọi các API ở bảng **API** tới `http://localhost:8000`. Body POST gửi dạng JSON.
