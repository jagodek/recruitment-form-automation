from pydantic import BaseModel, EmailStr, ConfigDict
from typing import Optional
from pydantic import Field


class WorkExperience(BaseModel):
    company: str
    job_title: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    currently_working: bool = False
    description: Optional[str] = None


class Education(BaseModel):
    institution: str
    degree: Optional[str] = None
    field_of_study: Optional[str] = None
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    description: Optional[str] = None


class LanguageProficiency(BaseModel):
    language: str
    reading: str
    speaking: str
    writing: str

class UserProfile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    phone_device_type: Optional[str] = None
    address_line_1: Optional[str] = None
    address_line_2: Optional[str] = None
    city: Optional[str] = None
    region: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    linkedin_url: Optional[str] = None
    website_url: Optional[str] = None
    work_experience: list[WorkExperience] = Field(
        default_factory=list
    )

    education: list[Education] = Field(
        default_factory=list
    )

    languages: list[LanguageProficiency] = Field(
        default_factory=list
    )


class MappingItem(BaseModel):
    field_id: str
    profile_key: Optional[str]
    confidence: float
    reason: str = ""


class MappingResponse(BaseModel):
    mappings: list[MappingItem]


