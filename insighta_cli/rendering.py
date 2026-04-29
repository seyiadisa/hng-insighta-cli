from collections.abc import Callable
from typing import Any

from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table

from insighta_cli.console import console


def with_loader[T](message: str, func: Callable[[], T]) -> T:
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        transient=True,
        console=console,
    ) as progress:
        progress.add_task(message, total=None)
        return func()


def profile_table(rows: list[dict[str, Any]]) -> Table:
    table = Table(show_header=True, header_style="bold")
    for column in (
        "id",
        "name",
        "gender",
        "age",
        "age_group",
        "country_id",
        "country_probability",
        "created_at",
    ):
        table.add_column(column)
    for row in rows:
        table.add_row(
            str(row.get("id", "")),
            str(row.get("name", "")),
            str(row.get("gender", "")),
            str(row.get("age", "")),
            str(row.get("age_group", "")),
            str(row.get("country_id", "")),
            str(row.get("country_probability", "")),
            str(row.get("created_at", "")),
        )
    return table


def print_profiles_response(data: dict[str, Any]) -> None:
    rows = data.get("data", [])
    if isinstance(rows, dict):
        rows = [rows]
    if not rows:
        console.print("[yellow]No profiles found.[/yellow]")
        return
    console.print(profile_table(rows))
    if "page" in data:
        total = data.get("total", "?")
        page = data.get("page", "?")
        limit = data.get("limit", "?")
        total_pages = data.get("total_pages")
        if total_pages is None and isinstance(total, int) and isinstance(limit, int):
            total_pages = max(1, (total + limit - 1) // limit)
        console.print(
            f"[dim]page {page} | limit {limit} | total {total} | total_pages {total_pages}[/dim]"
        )
