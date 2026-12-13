from pydantic import BaseModel, Field


class ParsedRequest(BaseModel):
    role: str = Field(default="", description="Job title, empty if none was given")
    location: str = Field(default="", description="Place as written, empty if none")
    country: str = Field(default="", description="Two-letter country code, empty if not clear")
    seniority: str = Field(default="", description="Seniority if stated")
    remote: str = Field(default="", description="remote, on-site or hybrid if stated")
    is_clear: bool = Field(description="True only if the role and the country are specific enough to search")
    questions: list[str] = Field(default_factory=list, description="1 to 3 short questions, only when is_clear is false")