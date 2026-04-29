import urllib.parse
from pathlib import Path
from typing import Annotated, Any

import typer

from insighta_cli.client import request_bytes, request_json
from insighta_cli.console import console
from insighta_cli.errors import CliError
from insighta_cli.rendering import print_profiles_response, with_loader
from insighta_cli.storage import require_credentials

profiles_app = typer.Typer(help="Work with profiles.")


def query_filters(
    gender: str | None,
    country: str | None,
    age_group: str | None,
    min_age: int | None,
    max_age: int | None,
    sort_by: str | None,
    order: str | None,
    page: int,
    limit: int,
) -> dict[str, Any]:
    return {
        "gender": gender,
        "country_id": country.upper() if country else None,
        "age_group": age_group,
        "min_age": min_age,
        "max_age": max_age,
        "sort_by": sort_by,
        "order": order,
        "page": page,
        "limit": limit,
    }


@profiles_app.command("list")
def list_profiles(
    gender: Annotated[str | None, typer.Option("--gender")] = None,
    country: Annotated[str | None, typer.Option("--country")] = None,
    age_group: Annotated[str | None, typer.Option("--age-group")] = None,
    min_age: Annotated[int | None, typer.Option("--min-age")] = None,
    max_age: Annotated[int | None, typer.Option("--max-age")] = None,
    sort_by: Annotated[str | None, typer.Option("--sort-by")] = None,
    order: Annotated[str | None, typer.Option("--order")] = None,
    page: Annotated[int, typer.Option("--page", min=1)] = 1,
    limit: Annotated[int, typer.Option("--limit", min=1, max=50)] = 10,
) -> None:
    """List profiles with filters, sorting, and pagination."""
    credentials = require_credentials()
    query = query_filters(
        gender,
        country,
        age_group,
        min_age,
        max_age,
        sort_by,
        order,
        page,
        limit,
    )
    _, data, _ = with_loader(
        "Fetching profiles...",
        lambda: request_json("GET", "/api/profiles", query=query, credentials=credentials),
    )
    print_profiles_response(data)


@profiles_app.command("get")
def get_profile(profile_id: Annotated[str, typer.Argument()]) -> None:
    """Fetch one profile by id."""
    credentials = require_credentials()
    _, data, _ = with_loader(
        "Fetching profile...",
        lambda: request_json("GET", f"/api/profiles/{profile_id}", credentials=credentials),
    )
    print_profiles_response(data)


@profiles_app.command("search")
def search_profiles(
    query_text: Annotated[str, typer.Argument(help="Natural language query.")],
    page: Annotated[int, typer.Option("--page", min=1)] = 1,
    limit: Annotated[int, typer.Option("--limit", min=1, max=50)] = 10,
) -> None:
    """Search profiles with natural language."""
    credentials = require_credentials()
    _, data, _ = with_loader(
        "Searching profiles...",
        lambda: request_json(
            "GET",
            "/api/profiles/search",
            query={"q": query_text, "page": page, "limit": limit},
            credentials=credentials,
            csrf=True,
        ),
    )
    print_profiles_response(data)


@profiles_app.command("create")
def create_profile(name: Annotated[str, typer.Option("--name", help="Profile name.")]) -> None:
    """Create a profile. Requires admin role."""
    credentials = require_credentials()
    _, data, _ = with_loader(
        "Creating profile...",
        lambda: request_json(
            "POST",
            "/api/profiles",
            body={"name": name},
            credentials=credentials,
            csrf=True,
        ),
    )
    print_profiles_response(data)


@profiles_app.command("export")
def export_profiles(
    export_format: Annotated[str, typer.Option("--format", help="Export format.")] = "csv",
    gender: Annotated[str | None, typer.Option("--gender")] = None,
    country: Annotated[str | None, typer.Option("--country")] = None,
    age_group: Annotated[str | None, typer.Option("--age-group")] = None,
    min_age: Annotated[int | None, typer.Option("--min-age")] = None,
    max_age: Annotated[int | None, typer.Option("--max-age")] = None,
    sort_by: Annotated[str | None, typer.Option("--sort-by")] = None,
    order: Annotated[str | None, typer.Option("--order")] = None,
    page: Annotated[int, typer.Option("--page", min=1)] = 1,
    limit: Annotated[int, typer.Option("--limit", min=1, max=50)] = 50,
) -> None:
    """Export profiles to CSV in the current working directory."""
    if export_format != "csv":
        raise CliError("Only csv export is supported.")
    credentials = require_credentials()
    query = query_filters(
        gender,
        country,
        age_group,
        min_age,
        max_age,
        sort_by,
        order,
        page,
        limit,
    )
    query["format"] = export_format
    content, response = with_loader(
        "Exporting profiles...",
        lambda: request_bytes(
            "GET",
            "/api/profiles/export",
            query=query,
            credentials=credentials,
        ),
    )
    disposition = response.headers.get("Content-Disposition", "")
    match = urllib.parse.unquote(disposition)
    filename = "profiles_export.csv"
    if "filename=" in match:
        filename = match.split("filename=", 1)[1].strip().strip('"')
    filename = filename.replace(":", "-")
    output = Path.cwd() / filename
    output.write_bytes(content)
    console.print(f"[green]Saved CSV to {output}[/green]")
