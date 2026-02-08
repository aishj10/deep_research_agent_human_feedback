"""Pydantic models for structured data."""

from typing import Optional
from pydantic import BaseModel, Field


class ResearchBrief(BaseModel):
    """Structured research brief generated from user query."""

    topic: str = Field(description="Main research topic")
    scope: str = Field(description="Scope and boundaries of the research")
    key_questions: list[str] = Field(description="Key questions to answer")
    search_strategy: str = Field(description="Suggested approach for searching")


class SearchResult(BaseModel):
    """Single search result from Tavily."""

    title: str = Field(description="Title of the result")
    url: str = Field(description="URL of the source")
    content: str = Field(description="Snippet or content from the result")
    score: float = Field(default=0.0, description="Relevance score")


class ResearchFindings(BaseModel):
    """Accumulated research findings from the agent."""

    searches_performed: list[str] = Field(default_factory=list, description="List of search queries executed")
    results: list[SearchResult] = Field(default_factory=list, description="All search results collected")
    key_insights: list[str] = Field(default_factory=list, description="Key insights extracted")
    sources: list[str] = Field(default_factory=list, description="Unique source URLs")


class ReportSection(BaseModel):
    """A section of the final report."""

    title: str = Field(description="Section title")
    content: str = Field(description="Section content in markdown")


class FinalReport(BaseModel):
    """Final research report structure."""

    title: str = Field(description="Report title")
    executive_summary: str = Field(description="Brief executive summary")
    sections: list[ReportSection] = Field(description="Main content sections")
    conclusion: str = Field(description="Concluding remarks")
    sources: list[str] = Field(description="List of sources used")
