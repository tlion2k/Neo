"""
Learning dialog system for NEOSPEAK.
Detects trigger keywords and prompts the user to save knowledge fragments.
"""

import re
from typing import Optional
from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.text import Text

console = Console()

# Words that trigger the learning dialog automatically
LEARNING_TRIGGERS = [
    r"\brecuerda\b", r"\brecorda\b", r"\baprende\b", r"\baprend[eé]\b",
    r"\bimportante\b", r"\bno olvides\b", r"\bguarda\b", r"\bmemoriza\b",
    r"\bten en cuenta\b", r"\bnota\b", r"\banota\b", r"\btoma nota\b",
    r"\bremember\b", r"\blearn\b", r"\bimportant\b", r"\bsave this\b",
    r"\bnecesito que sepas\b", r"\bnecesito que recuerdes\b",
]

_trigger_pattern = re.compile("|".join(LEARNING_TRIGGERS), re.IGNORECASE)


def has_learning_trigger(text: str) -> bool:
    return bool(_trigger_pattern.search(text))


def print_transcription(text: str, timestamp: str, index: int):
    """Prints a transcription segment to the console with rich formatting."""
    label = Text(f" #{index:03d} ", style="bold white on blue")
    ts_text = Text(f" {timestamp} ", style="dim cyan")
    header = Text.assemble(label, " ", ts_text)

    console.print()
    console.print(header)
    console.print(f"  [bold white]{text}[/bold white]")


def learning_dialog(text: str, session: str) -> Optional[str]:
    """
    Shows a dialog asking if the user wants to save this fragment as a learning.
    Returns the note string if saved, None if skipped.
    """
    console.print()
    console.print(
        Panel(
            f"[yellow]{text}[/yellow]",
            title="[bold cyan] NEOSPEAK · Aprendizaje detectado [/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    save = Confirm.ask(
        "[cyan]¿Quieres guardar esto como conocimiento?[/cyan]",
        default=False,
    )

    if not save:
        console.print("[dim]  → Ignorado[/dim]")
        return None

    note = Prompt.ask(
        "[cyan]Agrega una nota[/cyan] [dim](Enter para guardar sin nota)[/dim]",
        default="",
    )

    return note if note.strip() else None


def print_learning_saved(note: Optional[str]):
    msg = f"Guardado como aprendizaje{f' · {note}' if note else ''}"
    console.print(f"[bold green]  ✓ {msg}[/bold green]")


def print_session_header(session: str, model: str, language: str):
    console.print()
    console.print(
        Panel(
            f"[bold]Sesión:[/bold] [cyan]{session}[/cyan]\n"
            f"[bold]Modelo:[/bold] [cyan]{model}[/cyan]   "
            f"[bold]Idioma:[/bold] [cyan]{language or 'auto'}[/cyan]\n\n"
            f"[dim]Presiona [bold]Ctrl+C[/bold] para detener   "
            f"[bold]l[/bold] + Enter entre fragmentos para forzar aprendizaje[/dim]",
            title="[bold magenta] NEOSPEAK [/bold magenta]",
            border_style="magenta",
        )
    )


def print_stopped(session: str):
    console.print()
    console.print(
        Panel(
            f"[dim]Sesión [cyan]{session}[/cyan] guardada en memoria.[/dim]",
            border_style="dim",
        )
    )
