"""Diff and review helper to display changes for Human-in-the-Loop approval."""
from typing import List
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from src.schemas import TailoredResume, BulletPointUpdate

console = Console()


def display_review_summary(tailored_resume: TailoredResume, fit_score: int = 0):
    """Renders an educational terminal view of the resume changes."""
    console.print(f"\n[bold green]═══ AI Tailored Resume Review (Fit Score: {fit_score}/100) ═══[/bold green]\n")

    # Headline & Summary
    console.print(Panel(
        f"[bold cyan]Headline:[/bold cyan] {tailored_resume.headline}\n\n"
        f"[bold cyan]Summary:[/bold cyan] {tailored_resume.tailored_summary}",
        title="[bold]Profile & Headline Update[/bold]",
        border_style="cyan"
    ))

    # Bullet point changes table
    if tailored_resume.bullet_updates:
        table = Table(title="[bold yellow]Targeted Bullet Point Rewrites (STAR Method)[/bold yellow]")
        table.add_column("Section", style="dim", width=18)
        table.add_column("Original Bullet", style="red")
        table.add_column("AI Tailored (STAR + ATS)", style="green")
        table.add_column("Rationale", style="magenta", width=24)

        for update in tailored_resume.bullet_updates:
            table.add_row(
                update.section,
                update.original_text,
                update.tailored_text,
                update.rationale
            )

        console.print(table)
    console.print("\n")
