import uuid
from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


class Element(BaseModel):
    id: str = Field(...)
    selector: str = Field(...)

    def to_dict(self):
        return {
            "id": self.id,
            "selector": self.selector
        }


class OperationStatus(str, Enum):
    """Enum for operation execution status."""
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    TIMEOUT = "timeout"
    VALIDATION_ERROR = "validation_error"


class ErrorType(str, Enum):
    """Enum for categorizing types of errors."""
    ELEMENT_NOT_FOUND = "element_not_found"
    TIMEOUT = "timeout"
    NETWORK_ERROR = "network_error"
    VALIDATION_ERROR = "validation_error"
    JAVASCRIPT_ERROR = "javascript_error"
    UNKNOWN = "unknown"


class RequestSchema(BaseModel):
    """Schema representing a single operation request."""
    request_id: uuid.UUID = Field(...)
    method: str = Field(...)
    kwargs: Dict[str, Any] = Field(default_factory=dict)
    ignore_errors: bool = Field(default=False)
    description: Optional[str] = Field(None)
    retry_count: int = Field(default=0)
    retry_delay: float = Field(default=1.0)

    @field_validator("method")
    def validate_method(cls, v: str) -> str:
        allowed_methods = [
            "goto", "find", "exists", "wait_for_page",
            "get_attr", "get_text", "type", "click",
            "click_xpath", "run_js", "current_url", "run_js_on_element", "scroll_to",
            "select_option", "get_shadow_root", "drag_and_drop_to"
        ]
        if v not in allowed_methods:
            raise ValueError(f"Method '{v}' not allowed. Allowed methods: {allowed_methods}")
        return v

    class Config:
        extra = "forbid"
        use_enum_values = True


class BatchRequestSchema(BaseModel):
    """Schema for a batch of multiple operation requests."""
    batch_id: uuid.UUID = Field(default_factory=uuid.uuid4)
    operations: List[RequestSchema] = Field(..., min_items=1)
    stop_on_error: bool = Field(default=True)
    description: Optional[str] = Field(None)

    @field_validator("operations")
    def validate_operations(cls, v: List[RequestSchema]) -> List[RequestSchema]:
        if len(v) > 100:
            raise ValueError("Batch size cannot exceed 100 operations")
        return v

    class Config:
        extra = "forbid"
        use_enum_values = True


class ErrorDetail(BaseModel):
    """Schema containing detailed error information."""
    # error_type: ErrorType = Field(default=ErrorType.UNKNOWN)
    error_message: str = Field(...)
    stack_trace: Optional[str] = Field(None)


class Response(BaseModel):
    """Schema representing a single operation response."""
    status: bool = Field(...)
    request_id: Optional[uuid.UUID] = Field(None)
    operation_status: OperationStatus = Field(default=OperationStatus.SUCCESS)
    message: Optional[str] = Field(None)
    data: Optional[Union[Dict[str, Any], List[Dict[str, Any]], Element, List[Element]]] = Field(
        None
    )
    optional: bool = Field(default=False)
    skipped: bool = Field(default=False)
    error_detail: Optional[ErrorDetail] = Field(None)
    retry_attempt: int = Field(default=0)
    method: Optional[str] = Field(None)
    description: Optional[str] = Field(None)

    def to_dict(self) -> Dict[str, Any]:
        """Convert response object into a clean serializable dictionary."""
        if isinstance(self.data, Element):
            data = self.data.model_dump()
        elif isinstance(self.data, list):
            data = [
                item.model_dump() if isinstance(item, Element) else item
                for item in self.data
            ]
        elif isinstance(self.data, dict):
            data = self.data
        else:
            data = None

        return {
            "status": self.status,
            "request_id": str(self.request_id) if self.request_id else None,
            "operation_status": self.operation_status,
            "message": self.message,
            "data": data,
            "optional": self.optional,
            "skipped": self.skipped,
            "error_detail": self.error_detail.model_dump() if self.error_detail else None,
            "retry_attempt": self.retry_attempt,
            "method": self.method,
            "description": self.description,
        }

    class Config:
        extra = "forbid"
        use_enum_values = True


class BatchResponse(BaseModel):
    """Schema representing the response for a batch of operations."""
    status: bool = Field(...)
    batch_id: uuid.UUID = Field(...)
    message: Optional[str] = Field(None)
    results: List[Response] = Field(default_factory=list)
    completed: int = Field(default=0)
    failed: int = Field(default=0)
    optional_failed: int = Field(default=0)
    skipped: int = Field(default=0)

    def to_dict(self) -> Dict[str, Any]:
        """Convert batch response into a clean serializable dictionary."""
        return {
            "status": self.status,
            "batch_id": str(self.batch_id),
            "message": self.message,
            "results": [r.to_dict() for r in self.results],
            "completed": self.completed,
            "failed": self.failed,
            "optional_failed": self.optional_failed,
            "skipped": self.skipped
        }

    def get_summary(self) -> str:
        """Return a human-readable summary of batch execution."""
        total = len(self.results)
        return (
            f"Batch {self.batch_id} completed, "
            f"{self.completed}/{total} succeeded, "
            f"{self.failed} required failed, "
            f"{self.optional_failed} optional failed, "
            f"{self.skipped} skipped"
        )

    class Config:
        extra = "forbid"
        use_enum_values = True
