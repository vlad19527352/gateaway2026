from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class CapabilityState(str, Enum):
    SUPPORTED = "supported"
    UNSUPPORTED = "unsupported"
    LIMITED = "limited"
    UNKNOWN = "unknown"


class CapabilityInfo(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    declared: bool | None = None
    verified: CapabilityState = CapabilityState.UNKNOWN
    note: str | None = None


class ModelCapabilities(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    provider: str = Field(min_length=1)
    model: str = Field(min_length=1)
    text_generation: CapabilityInfo
    structured_output: CapabilityInfo = Field(
        default_factory=CapabilityInfo
    )
    tools: CapabilityInfo = Field(default_factory=CapabilityInfo)
    streaming: CapabilityInfo = Field(default_factory=CapabilityInfo)


def build_capability_profile(provider, model, documentation, verification):
    features = ("text_generation", "structured_output", "tools", "streaming")
    outcomes = {
        "passed": "supported",
        "reproducible_rejection": "unsupported",
        "works_with_limits": "limited",
    }

    documentation = documentation or {}
    verification = verification or {}

    profile = {"provider": provider, "model": model}
    for feature in features:
        profile[feature] = {
            "declared": documentation.get(feature, None),
            "verified": outcomes.get(verification.get(feature), "unknown"),
        }
    return profile
