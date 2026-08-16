from pydantic import BaseModel, EmailStr, Field


class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=6)


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class ProfileIn(BaseModel):
    age: int | None = Field(default=None, ge=0, le=120)
    gender: str | None = None
    state: str | None = None
    district: str | None = None
    city: str | None = None
    tehsil: str | None = None
    pincode: str | None = None
    category: str | None = None
    annual_income: int | None = Field(default=None, ge=0)
    occupation: str | None = None
    education_level: str | None = None
    is_student: bool = False
    is_farmer: bool = False
    disability_percent: int | None = Field(default=None, ge=0, le=100)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=1000)
    language: str = "en"


class NotificationPreferenceIn(BaseModel):
    email_enabled: bool = True
    sms_enabled: bool = False
    phone: str | None = None
class FamilyMemberIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    relation: str
    age: int | None = Field(default=None, ge=0, le=120)
    occupation: str | None = None
    income: int | None = Field(default=None, ge=0)


class ApplicationTrackIn(BaseModel):
    scheme_id: int
    status: str = "Pending"
    reference_number: str | None = Field(default=None, max_length=120)
