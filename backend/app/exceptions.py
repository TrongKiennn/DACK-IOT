"""Lỗi nghiệp vụ: service raise, main.py chuyển thành HTTP response."""


class AppError(Exception):
    status_code = 400

    def __init__(self, detail: str, status_code: int | None = None) -> None:
        super().__init__(detail)
        self.detail = detail
        if status_code is not None:
            self.status_code = status_code
