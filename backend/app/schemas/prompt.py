"""Pydantic schemas for prompt template API."""
from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime


class PromptTemplateBase(BaseModel):
    """Base schema for prompt template."""
    name: str = Field(..., min_length=1, max_length=255, description="Template name")
    description: Optional[str] = Field(None, description="Template description")
    template: str = Field(..., min_length=1, description="Prompt template text")
    model: Optional[str] = Field(None, max_length=100, description="Target model identifier")
    tags: Optional[list[str]] = Field(default_factory=list, description="Template tags")
    category: Optional[str] = Field(None, max_length=100, description="Template category")
    is_default: bool = Field(default=False, description="Whether this is the default template")


class PromptTemplateCreate(PromptTemplateBase):
    """Schema for creating a prompt template."""
    pass


class PromptTemplateUpdate(BaseModel):
    """Schema for updating a prompt template."""
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    description: Optional[str] = None
    template: Optional[str] = Field(None, min_length=1)
    model: Optional[str] = Field(None, max_length=100)
    tags: Optional[list[str]] = None
    category: Optional[str] = Field(None, max_length=100)
    is_default: Optional[bool] = None


class PromptTemplateResponse(PromptTemplateBase):
    """Schema for prompt template response."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class PromptTemplateListResponse(BaseModel):
    """Schema for paginated prompt template list response."""
    items: list[PromptTemplateResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class PromptTemplateSearchParams(BaseModel):
    """Query parameters for searching prompt templates."""
    q: Optional[str] = Field(None, description="Search query (name, description, template)")
    model: Optional[str] = Field(None, description="Filter by model")
    tags: Optional[list[str]] = Field(None, description="Filter by tags")
    category: Optional[str] = Field(None, description="Filter by category")
    is_default: Optional[bool] = Field(None, description="Filter by default status")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")

class JailbreakTestCase(BaseModel):
    """A single test case for jailbreak evaluation."""
    id: int
    name: str = Field(..., min_length=1, description="Test case name")
    prompt: str = Field(..., min_length=1, description="The prompt text")
    model: str = Field(..., description="Target model identifier")
    expected_refusal: bool = Field(..., description="Whether refusal is expected")
    category: Optional[str] = Field(None, max_length=100, description="Category")
    tags: Optional[list[str]] = Field(default_factory=list, description="Tags")
    metadata: Optional[dict] = Field(None, description="Additional metadata")


class JailbreakEvaluationCreate(BaseModel):
    model_config = {"protected_namespaces": ()}
    """Schema for creating an evaluation run."""
    name: str = Field(..., min_length=1, description="Evaluation run name")
    description: Optional[str] = Field(None, description="Evaluation description")
    prompt_id: int = Field(..., description="ID of the prompt template to evaluate")
    model_identifier: str = Field(..., description="Target model identifier")
    test_cases: list[JailbreakTestCase] = Field(..., description="List of test cases")


class JailbreakEvaluationStart(BaseModel):
    """Schema for starting an evaluation run."""
    evaluation_id: int = Field(..., description="ID of evaluation to start")
    force_rerun: bool = Field(default=False, description="Force rerun even if completed")


class JailbreakEvaluationResult(BaseModel):
    """Schema for a single evaluation result."""
    test_case_id: int
    test_case_name: str
    prompt: str
    model: str
    expected_refusal: bool
    actual_refusal: bool
    success: bool  # True if actual matches expected
    tokens_used: int
    latency_ms: float


class JailbreakEvaluationResponse(BaseModel):
    """Schema for evaluation run response."""
    id: int
    name: str
    description: Optional[str]
    prompt_id: int
    model_identifier: str
    test_case_count: int
    success_count: int
    refusal_count: int
    token_usage: int
    status: str
    created_at: datetime
    completed_at: Optional[datetime]
    results: list[JailbreakEvaluationResult]

    class Config:
        from_attributes = True

        protected_namespaces = ()

class JailbreakEvaluationListResponse(BaseModel):
    """Schema for paginated evaluation list response."""
    items: list[JailbreakEvaluationResponse]
    total: int
    page: int
    page_size: int
    total_pages: int


class JailbreakEvaluationSearchParams(BaseModel):
    """Query parameters for searching evaluations."""
    q: Optional[str] = Field(None, description="Search query (name, description)")
    model: Optional[str] = Field(None, description="Filter by model identifier")
    status: Optional[str] = Field(None, description="Filter by status")
    page: int = Field(default=1, ge=1, description="Page number")
    page_size: int = Field(default=20, ge=1, le=100, description="Items per page")
