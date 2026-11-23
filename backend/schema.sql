-- Schema PostgreSQL cho Chậu cây thông minh (chạy tự động khi backend khởi động)

-- [ID 5] Tài khoản người dùng (mật khẩu lưu dạng hash PBKDF2-SHA256)
CREATE TABLE IF NOT EXISTS users (
    id             BIGSERIAL PRIMARY KEY,
    email          VARCHAR(255) NOT NULL UNIQUE,
    password_hash  TEXT         NOT NULL,
    created_at     TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

-- [ID 3] Độ ẩm đất do ESP32 gửi lên mỗi phút
CREATE TABLE IF NOT EXISTS soil_moisture (
    id          BIGSERIAL PRIMARY KEY,
    moisture    REAL        NOT NULL CHECK (moisture BETWEEN 0 AND 100),
    adc         INTEGER,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_soil_moisture_created_at ON soil_moisture (created_at DESC);

-- [ID 4] Lịch sử gửi email nhắc tưới
CREATE TABLE IF NOT EXISTS email_logs (
    id          BIGSERIAL PRIMARY KEY,
    kind        VARCHAR(16) NOT NULL DEFAULT 'alert',  -- alert | test
    recipients  TEXT        NOT NULL,
    subject     TEXT        NOT NULL,
    moisture    REAL,
    status      VARCHAR(16) NOT NULL,                  -- sent | failed
    error       TEXT,
    sent_at     TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_email_logs_sent_at ON email_logs (sent_at DESC);
