from pydantic import BaseModel, Field
from typing import Literal

class ParsedRequest(BaseModel):
    role: str = Field(default="", description="Job title, empty if none was given")
    location: str = Field(default="", description="Place as written, empty if none")
    country: str = Field(default="", description="Two-letter country code, empty if not clear")
    seniority: str = Field(default="", description="Seniority if stated")
    remote: str = Field(default="", description="remote, on-site or hybrid if stated")
    is_clear: bool = Field(description="True only if the role and the country are specific enough to search")
    questions: list[str] = Field(default_factory=list, description="1 to 3 short questions, only when is_clear is false")

class PostingSkills(BaseModel):
    index: int = Field(description="Number of the posting, as shown in square brackets")
    skills: list[str] = Field(description="Skills, tools and technologies the posting asks for")


class SkillsBatch(BaseModel):
    items: list[PostingSkills]


class BriefText(BaseModel):
    summary: str
    suggested_title: str
    outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str


class Insight(BaseModel):
    text: str
    confidence: Literal["High", "Medium", "Low"]
    postings_behind: int


class Recommendations(BaseModel):
    job_title: str
    salary_band: str
    top_skills: list[str]


class Brief(BaseModel):
    role: str
    location: str
    summary: str
    insights: list[Insight]
    recommendations: Recommendations
    hiring_outlook: Literal["Favourable", "Competitive", "Hard to fill"]
    outlook_reason: str
    run_notes: list[str]