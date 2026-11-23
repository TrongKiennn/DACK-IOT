-- Schema PostgreSQL cho Chậu cây thông minh (chạy tự động khi backend khởi động)

-- [ID 3] Độ ẩm đất do ESP32 gửi lên mỗi phút
CREATE TABLE IF NOT EXISTS soil_moisture (
    id          BIGSERIAL PRIMARY KEY,
    moisture    REAL        NOT NULL CHECK (moisture BETWEEN 0 AND 100),
    adc         INTEGER,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_soil_moisture_created_at ON soil_moisture (created_at DESC);
