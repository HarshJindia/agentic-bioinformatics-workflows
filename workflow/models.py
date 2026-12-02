from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field

ToolName = Literal['inspect_table', 'summarize_groups', 'summarize_distribution', 'paired_comparison', 'finish']


class Request(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    dataset: Literal['complete', 'missing', 'duplicate'] = 'complete'
    task: Literal['qc', 'summary', 'paired'] = 'paired'
    approve_comparison: bool = False
    max_steps: int = Field(default=6, ge=1, le=8)


class Action(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    tool: ToolName
    arguments: dict[str, Any] = Field(default_factory=dict)


class Event(BaseModel):
    step: int
    tool: str
    outcome: Literal['ok', 'denied', 'error']
    result: dict[str, Any] = Field(default_factory=dict)


class RunState(BaseModel):
    request: Request
    provider: str
    status: Literal['running', 'completed', 'approval_required', 'blocked_qc', 'policy_violation', 'provider_error', 'step_limit'] = 'running'
    events: list[Event] = Field(default_factory=list)
    outputs: dict[str, dict[str, Any]] = Field(default_factory=dict)
    message: str = ''
