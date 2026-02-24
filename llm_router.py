import asyncio
from dataclasses import dataclass, field

import litellm

from config import MODELS, ModelConfig

litellm.suppress_debug_info = True


@dataclass
class StreamBuffer:
    """Accumulates streamed chunks for a single model response."""

    model_key: str
    config: ModelConfig
    chunks: list[str] = field(default_factory=list)
    done: bool = False
    error: str | None = None

    @property
    def text(self) -> str:
        return "".join(self.chunks)


async def _stream_one(
    model_key: str,
    config: ModelConfig,
    messages: list[dict],
    buffer: StreamBuffer,
    on_chunk: asyncio.Event,
) -> None:
    """Call a single model with streaming and push chunks into its buffer."""
    try:
        response = await litellm.acompletion(
            model=config.litellm_model,
            messages=messages,
            stream=True,
        )
        async for chunk in response:
            delta = chunk.choices[0].delta.content
            if delta:
                buffer.chunks.append(delta)
                on_chunk.set()
    except Exception as e:
        buffer.error = str(e)
    finally:
        buffer.done = True
        on_chunk.set()


def start_streaming(
    messages_per_model: dict[str, list[dict]],
) -> tuple[dict[str, StreamBuffer], asyncio.Event]:
    """
    Fire off parallel streaming requests. Each model gets its own
    tailored messages list (for correct group-chat attribution).

    Returns (buffers_dict, shared_event) so the renderer can poll.
    Must be called from within a running event loop.
    """
    shared_event = asyncio.Event()
    buffers: dict[str, StreamBuffer] = {}

    for key, msgs in messages_per_model.items():
        cfg = MODELS[key]
        buf = StreamBuffer(model_key=key, config=cfg)
        buffers[key] = buf
        asyncio.create_task(
            _stream_one(key, cfg, msgs, buf, shared_event)
        )

    return buffers, shared_event
