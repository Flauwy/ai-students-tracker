from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    message: str = Field(min_length=1, max_length=4000)
    discipline_id: int | None = Field(default=None, gt=0, strict=True)


class ChatResponse(BaseModel):
    answer: str
    confirmation_id: str | None = None


class ConfirmationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    confirmation_id: str = Field(min_length=1, max_length=128)
    confirmed: bool
