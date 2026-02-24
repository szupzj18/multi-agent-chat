#!/usr/bin/env python3
"""Multi-Agent Group Chat CLI — chat with multiple LLMs simultaneously."""

from __future__ import annotations

import asyncio
import re

from dotenv import load_dotenv
from prompt_toolkit import PromptSession
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.formatted_text import HTML

from chat_history import ChatHistory
from config import DEFAULT_ACTIVE_MODELS, MODELS
from llm_router import start_streaming
from ui_renderer import (
    console,
    print_error,
    print_models,
    print_system,
    print_welcome,
    render_streaming,
)

load_dotenv()

MENTION_RE = re.compile(r"^@(\w+)\s+(.+)$", re.DOTALL)

history = ChatHistory()
active_models: list[str] = list(DEFAULT_ACTIVE_MODELS)


def build_completer() -> WordCompleter:
    words = ["/verify", "/clear", "/models", "/help", "/quit"]
    words += [f"@{k}" for k in MODELS]
    return WordCompleter(words, sentence=True)


def parse_input(raw: str) -> tuple[str, str | None]:
    """
    Returns (message_text, target_model_key | None).
    target is None for broadcast; a model key for @-mentions.
    """
    m = MENTION_RE.match(raw)
    if m:
        target, body = m.group(1).lower(), m.group(2).strip()
        if target in MODELS:
            return body, target
    return raw, None


async def handle_broadcast(user_text: str) -> None:
    """Send the user's message to all active models concurrently."""
    history.add_user_message(user_text)

    messages_per_model = {
        key: history.build_messages_for(key) for key in active_models
    }

    buffers, event = start_streaming(messages_per_model)
    await render_streaming(buffers, event)

    for key, buf in buffers.items():
        if not buf.error:
            history.add_assistant_message(key, buf.text)


async def handle_mention(user_text: str, target: str) -> None:
    """Send the user's message to a single targeted model."""
    history.add_user_message(user_text)
    messages = {target: history.build_messages_for(target)}

    buffers, event = start_streaming(messages)
    await render_streaming(buffers, event)

    buf = buffers[target]
    if not buf.error:
        history.add_assistant_message(target, buf.text)


async def handle_verify() -> None:
    """Cross-verify the last assistant response with the other models."""
    last = history.last_assistant_message
    if not last:
        print_error("No previous response to verify.")
        return

    source_key = last.name
    source_name = (
        MODELS[source_key].name
        if source_key and source_key in MODELS
        else source_key
    )
    verifiers = [k for k in active_models if k != source_key]

    if not verifiers:
        print_error("Need at least two active models to cross-verify.")
        return

    print_system(
        f"Cross-verifying {source_name}'s response with "
        f"{', '.join(MODELS[k].name for k in verifiers)}…"
    )

    verify_prompt = (
        f"The following response was given by {source_name}. "
        "Please carefully review it for accuracy, completeness, "
        "and potential issues. Point out any errors or improvements.\n\n"
        f"---\n{last.content}\n---"
    )
    history.add_user_message(verify_prompt)

    messages_per_model = {
        key: history.build_messages_for(key) for key in verifiers
    }

    buffers, event = start_streaming(messages_per_model)
    await render_streaming(buffers, event)

    for key, buf in buffers.items():
        if not buf.error:
            history.add_assistant_message(key, buf.text)


async def main_loop() -> None:
    session: PromptSession = PromptSession(
        completer=build_completer(),
        complete_while_typing=False,
    )

    print_welcome()
    print_models(active_models)

    while True:
        try:
            raw = await asyncio.to_thread(
                session.prompt,
                HTML("<cyan><b>You &gt;</b></cyan> "),
            )
        except (EOFError, KeyboardInterrupt):
            print_system("Goodbye!")
            break

        text = raw.strip()
        if not text:
            continue

        if text.lower() in ("/quit", "/exit", "/q"):
            print_system("Goodbye!")
            break

        if text.lower() == "/help":
            print_welcome()
            continue

        if text.lower() == "/clear":
            history.clear()
            print_system("History cleared.")
            continue

        if text.lower() == "/models":
            print_models(active_models)
            continue

        if text.lower() == "/verify":
            await handle_verify()
            continue

        message, target = parse_input(text)

        if target:
            await handle_mention(message, target)
        else:
            await handle_broadcast(message)

        console.print()


def main() -> None:
    try:
        asyncio.run(main_loop())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
