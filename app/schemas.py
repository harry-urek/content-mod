from pydantic import BaseModel, EmailStr


class TextModerationRequest(BaseModel):
    email: EmailStr
    text: str


class ImageModerationByUrlRequest(BaseModel):
    email: EmailStr
    image_url: str


class ImageModerationByFileRequest(BaseModel):
    email: EmailStr


class ModerationResponse(BaseModel):
    request_id: int
    user: EmailStr
    classification: str
    confidence: int
    reasoning: str
