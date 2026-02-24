from dataclasses import dataclass


@dataclass
class ModelConfig:
    name: str
    litellm_model: str
    color: str
    emoji: str


MODELS: dict[str, ModelConfig] = {
    "gpt": ModelConfig(
        name="GPT-4o",
        litellm_model="openai/gpt-4o",
        color="green",
        emoji="🟢",
    ),
    "claude": ModelConfig(
        name="Claude",
        litellm_model="anthropic/claude-sonnet-4-20250514",
        color="yellow",
        emoji="🟡",
    ),
    "gemini": ModelConfig(
        name="Gemini",
        litellm_model="gemini/gemini-2.0-flash",
        color="blue",
        emoji="🔵",
    ),
}

DEFAULT_ACTIVE_MODELS = list(MODELS.keys())
