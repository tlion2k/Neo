"""
NEOSPEAK — Real-time speech-to-text module for the NEO system.

Usage:
  python main.py                          # auto-detect language
  python main.py --lang es                # force Spanish
  python main.py --model small            # larger model = more accurate
  python main.py --device 2              # select microphone by ID
  python main.py --export session_id      # export a past session to .txt
  python main.py --sessions               # list all saved sessions
  python main.py --learnings              # show all saved learnings
"""

import argparse
import datetime
import msvcrt
import signal
import sys

from recorder import Recorder
from transcriber import Transcriber
from memory import TranscriptionMemory
from dialog import (
    console,
    has_learning_trigger,
    learning_dialog,
    print_learning_saved,
    print_session_header,
    print_stopped,
    print_transcription,
)


def make_session_id() -> str:
    return datetime.datetime.now().strftime("session_%Y%m%d_%H%M%S")


def _check_manual_learn_key() -> bool:
    """Returns True if 'l' was pressed (non-blocking, Windows only)."""
    if msvcrt.kbhit():
        key = msvcrt.getwch()
        if key.lower() == "l":
            return True
    return False


def run_live(model_size: str, language: str | None, session: str, device):
    recorder = Recorder(device=device)
    transcriber = Transcriber(model_size=model_size, language=language)
    memory = TranscriptionMemory()

    print_session_header(session, model_size, language)

    _stop = False

    def handle_exit(sig, frame):
        nonlocal _stop
        _stop = True
        recorder.stop()

    signal.signal(signal.SIGINT, handle_exit)

    segment_index = 0

    try:
        for audio_segment in recorder.stream():
            if _stop:
                break

            text = transcriber.transcribe(audio_segment)
            if not text:
                continue

            segment_index += 1
            ts = datetime.datetime.now().strftime("%H:%M:%S")

            # Show transcription in log
            print_transcription(text, ts, segment_index)
            memory.save(text, session)

            # Determine if learning dialog should appear
            manual = _check_manual_learn_key()
            triggered = has_learning_trigger(text)

            if triggered or manual:
                if triggered:
                    console.print(
                        f"[bold yellow]  ⚡ Palabra clave de aprendizaje detectada[/bold yellow]"
                    )
                note = learning_dialog(text, session)
                if note is not None or triggered or manual:
                    # note=None means "save without note", returned only when user confirmed
                    # Re-check: learning_dialog returns None on skip too — use a flag
                    pass

                # learning_dialog returns None on skip OR on save-without-note.
                # Use Confirm result indirectly: if note is "" we saved, if it returns
                # the sentinel _SKIP we skipped. Refactored below cleanly:

            # Cleaner: inline the decision
            if triggered or manual:
                note_result = _run_learning_dialog(text, session, memory)
                if note_result is not False:
                    print_learning_saved(note_result)

    except Exception as e:
        console.print(f"[red][NEOSPEAK] Error: {e}[/red]", file=sys.stderr)
    finally:
        memory.close()
        print_stopped(session)


_SKIP = object()  # sentinel for "user said no"


def _run_learning_dialog(text: str, session: str, memory: TranscriptionMemory):
    """
    Shows the learning dialog. Returns the note (str or None) if saved, False if skipped.
    """
    from rich.prompt import Confirm, Prompt

    console.print()
    from rich.panel import Panel
    console.print(
        Panel(
            f"[yellow]{text}[/yellow]",
            title="[bold cyan] NEOSPEAK · ¿Aprender esto? [/bold cyan]",
            border_style="cyan",
            padding=(1, 2),
        )
    )

    save = Confirm.ask(
        "[cyan]¿Guardar como conocimiento?[/cyan]",
        default=False,
    )

    if not save:
        console.print("[dim]  → Ignorado[/dim]")
        return False

    note = Prompt.ask(
        "[cyan]Agrega una nota[/cyan] [dim](Enter para guardar sin nota)[/dim]",
        default="",
    )
    note_val = note.strip() if note.strip() else None
    memory.save_learning(text, session, note_val)
    return note_val


def export_session(session_id: str):
    from pathlib import Path
    memory = TranscriptionMemory()
    out = Path(f"{session_id}.txt")
    count = memory.export_session(session_id, out)
    memory.close()
    if count:
        console.print(f"[green]{count} fragmentos exportados → {out}[/green]")
    else:
        console.print(f"[yellow]Sesión '{session_id}' no encontrada.[/yellow]")


def list_sessions():
    memory = TranscriptionMemory()
    sessions = memory.list_sessions()
    memory.close()
    if not sessions:
        console.print("[dim]No hay sesiones guardadas.[/dim]")
    else:
        console.print("[bold]Sesiones guardadas:[/bold]")
        for s in sessions:
            console.print(f"  [cyan]•[/cyan] {s}")


def list_learnings():
    from rich.table import Table
    memory = TranscriptionMemory()
    rows = memory.get_learnings()
    memory.close()

    if not rows:
        console.print("[dim]No hay aprendizajes guardados.[/dim]")
        return

    table = Table(title="NEOSPEAK · Aprendizajes guardados", border_style="cyan")
    table.add_column("Timestamp", style="dim cyan", no_wrap=True)
    table.add_column("Texto", style="white")
    table.add_column("Nota", style="yellow")

    for ts, text, note in rows:
        table.add_row(ts, text, note or "—")

    console.print(table)


def main():
    parser = argparse.ArgumentParser(
        description="NEOSPEAK — Transcripción de voz en tiempo real"
    )
    parser.add_argument(
        "--model",
        default="base",
        choices=["tiny", "base", "small", "medium", "large"],
        help="Tamaño del modelo Whisper (default: base)",
    )
    parser.add_argument(
        "--lang",
        default=None,
        help="Código de idioma (ej: 'es', 'en'). Por defecto: auto-detectar",
    )
    parser.add_argument(
        "--device",
        default=None,
        type=int,
        help="ID del dispositivo de audio (ver --list-devices)",
    )
    parser.add_argument(
        "--export",
        metavar="SESSION_ID",
        help="Exportar una sesión guardada a .txt",
    )
    parser.add_argument(
        "--sessions",
        action="store_true",
        help="Listar todas las sesiones guardadas",
    )
    parser.add_argument(
        "--learnings",
        action="store_true",
        help="Mostrar todos los aprendizajes guardados",
    )

    args = parser.parse_args()

    if args.sessions:
        list_sessions()
    elif args.export:
        export_session(args.export)
    elif args.learnings:
        list_learnings()
    else:
        session = make_session_id()
        run_live(
            model_size=args.model,
            language=args.lang,
            session=session,
            device=args.device,
        )


if __name__ == "__main__":
    main()
