import uuid
from datetime import datetime
from pydantic import BaseModel, ConfigDict


class ChatBase(BaseModel):
    source: str
    source_id: str
    title: str | None = None


class ChatCreate(ChatBase):
    pass


class ChatRead(ChatBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    created_at: datetime