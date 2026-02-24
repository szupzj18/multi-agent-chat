from __future__ import annotations

from dataclasses import dataclass, field

from config import MODELS


@dataclass
class Message:
    role: str  # "user" | "assistant" | "system"
    content: str
    name: str | None = None  # model key like "gpt", "claude", "gemini"


class ChatHistory:
    """
    Manages a unified group-chat context.

    Internally stores every message with an optional `name` tag so the
    conversation reads like a group chat. When building the messages list
    for a specific model call, we translate assistant messages from *other*
    models into clearly-attributed text so each model understands who said what.
    """

    def __init__(self, system_prompt: str | None = None):
        self._messages: list[Message] = []
        self._system_prompt = system_prompt or (
            "You are participating in a multi-model group chat. "
            "Other AI models may also respond. The user may ask you "
            "to evaluate or build upon another model's response. "
            "Be concise and direct."
        )

    @property
    def messages(self) -> list[Message]:
        return list(self._messages)

    @property
    def last_assistant_message(self) -> Message | None:
        for msg in reversed(self._messages):
            if msg.role == "assistant":
                return msg
        return None

    def add_user_message(self, content: str) -> None:
        self._messages.append(Message(role="user", content=content))

    def add_assistant_message(self, model_key: str, content: str) -> None:
        self._messages.append(
            Message(role="assistant", content=content, name=model_key)
        )

    def clear(self) -> None:
        self._messages.clear()

    def build_messages_for(self, target_model_key: str) -> list[dict]:
        """
        Produce the OpenAI-format messages list for a specific model.

        Messages from *other* models are re-attributed so the target
        model sees them clearly as "[ModelName] said: ...".
        """
        out: list[dict] = [{"role": "system", "content": self._system_prompt}]

        for msg in self._messages:
            if msg.role == "user":
                out.append({"role": "user", "content": msg.content})
            elif msg.role == "assistant":
                if msg.name == target_model_key:
                    out.append({"role": "assistant", "content": msg.content})
                else:
                    label = MODELS[msg.name].name if msg.name and msg.name in MODELS else msg.name
                    out.append({
                        "role": "user",
                        "content": f"[{label}] said:\n{msg.content}",
                    })
        return out
