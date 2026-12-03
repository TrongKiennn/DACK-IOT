from pydantic import BaseModel


class MessageOut(BaseModel):
    ok: bool = True
    message: str
