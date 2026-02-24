from __future__ import annotations

import asyncio

from rich.console import Console, Group
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.spinner import Spinner
from rich.text import Text

from config import MODELS
from llm_router import StreamBuffer

console = Console()


def print_welcome() -> None:
    console.print()
    console.print(
        Panel(
            "[bold]Multi-Agent Group Chat[/bold]\n\n"
            "Chat with multiple AI models simultaneously.\n"
            "They share context like a group chat.\n\n"
            "[dim]Commands:[/dim]\n"
            "  [cyan]@model[/cyan]  Direct a message to one model  (e.g. @claude how are you?)\n"
            "  [cyan]/verify[/cyan] Cross-verify the last response with other models\n"
            "  [cyan]/clear[/cyan]  Clear conversation history\n"
            "  [cyan]/models[/cyan] Show active models\n"
            "  [cyan]/help[/cyan]  Show this help\n"
            "  [cyan]/quit[/cyan]  Exit",
            title="[bold cyan]🤖 Welcome[/bold cyan]",
            border_style="cyan",
            expand=False,
            padding=(1, 2),
        )
    )
    console.print()


def print_models(active_keys: list[str]) -> None:
    for key, cfg in MODELS.items():
        status = "●" if key in active_keys else "○"
        console.print(f"  [{cfg.color}]{status} {cfg.emoji} {cfg.name}[/{cfg.color}]  [dim]({cfg.litellm_model})[/dim]")
    console.print()


def _build_panel(key: str, buf: StreamBuffer) -> Panel:
    cfg = MODELS[key]
    if buf.error:
        content = Text(f"Error: {buf.error}", style="red")
    elif not buf.chunks and not buf.done:
        content = Spinner("dots", text="thinking…", style=cfg.color)
    else:
        content = Markdown(buf.text or " ")

    title = f"{cfg.emoji} {cfg.name}"
    if buf.done and not buf.error:
        title += " ✓"

    return Panel(
        content,
        title=title,
        title_align="left",
        border_style=cfg.color,
        expand=True,
        padding=(0, 1),
    )


async def render_streaming(
    buffers: dict[str, StreamBuffer],
    update_event: asyncio.Event,
) -> None:
    """Live-render streaming panels until all models finish."""

    def _make_display():
        panels = [_build_panel(k, b) for k, b in buffers.items()]
        return Group(*panels)

    with Live(_make_display(), console=console, refresh_per_second=12, transient=False) as live:
        while not all(b.done for b in buffers.values()):
            update_event.clear()
            try:
                await asyncio.wait_for(update_event.wait(), timeout=0.15)
            except asyncio.TimeoutError:
                pass
            live.update(_make_display())
        live.update(_make_display())


def print_single_response(model_key: str, content: str) -> None:
    cfg = MODELS[model_key]
    console.print(
        Panel(
            Markdown(content),
            title=f"{cfg.emoji} {cfg.name}",
            title_align="left",
            border_style=cfg.color,
            expand=True,
            padding=(0, 1),
        )
    )


def print_system(message: str) -> None:
    console.print(f"  [dim italic]{message}[/dim italic]")


def print_error(message: str) -> None:
    console.print(f"  [red bold]✗[/red bold] [red]{message}[/red]")
