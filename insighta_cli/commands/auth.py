import secrets
import urllib.parse
import webbrowser
from typing import Annotated

import typer
from rich.table import Table

from insighta_cli.client import request_json, update_credentials_from_response
from insighta_cli.config import api_base_url, github_client_id
from insighta_cli.console import console
from insighta_cli.errors import CliError
from insighta_cli.oauth import code_challenge, free_port, wait_for_oauth_callback
from insighta_cli.rendering import with_loader
from insighta_cli.storage import (
    clear_credentials,
    load_credentials,
    require_credentials,
    save_credentials,
)
from insighta_cli.tokens import decode_jwt_payload


def register(app: typer.Typer) -> None:
    app.command()(login)
    app.command()(logout)
    app.command()(whoami)


def login(
    access_token: Annotated[
        str | None,
        typer.Option(
            "--access-token",
            help="Store an existing access token instead of starting OAuth.",
        ),
    ] = None,
    refresh_token: Annotated[
        str | None,
        typer.Option("--refresh-token", help="Store an existing refresh token."),
    ] = None,
    csrf_token: Annotated[
        str | None,
        typer.Option("--csrf-token", help="Store an existing CSRF token."),
    ] = None,
    timeout: Annotated[int, typer.Option(help="OAuth callback timeout in seconds.")] = 180,
) -> None:
    """Authenticate with GitHub OAuth or import development tokens."""
    if access_token:
        credentials = {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "csrf_token": csrf_token,
            "api_url": api_base_url(),
        }
        payload = decode_jwt_payload(access_token)
        if payload.get("sub"):
            credentials["user_id"] = payload["sub"]
        save_credentials(credentials)
        console.print("[green]Credentials saved.[/green]")
        return

    client_id = github_client_id()
    if not client_id:
        raise CliError(
            "Set INSIGHTA_GITHUB_CLIENT_ID, or import tokens with "
            "`insighta login --access-token <token>`."
        )

    state = secrets.token_urlsafe(32)
    verifier = secrets.token_urlsafe(64)
    port = free_port()
    redirect_uri = f"http://127.0.0.1:{port}/callback"
    auth_url = "https://github.com/login/oauth/authorize?" + urllib.parse.urlencode(
        {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "scope": "read:user user:email",
            "state": state,
            "code_challenge": code_challenge(verifier),
            "code_challenge_method": "S256",
        }
    )

    console.print("[dim]Opening GitHub OAuth in your browser...[/dim]")
    webbrowser.open(auth_url)
    callback = wait_for_oauth_callback(port, state, timeout)

    def exchange():
        return request_json(
            "GET",
            "/auth/github/callback",
            query={
                "code": callback["code"],
                "state": callback["state"],
                "code_verifier": verifier,
                "redirect_uri": redirect_uri,
                "client": "cli",
            },
            credentials={},
            retry_refresh=False,
        )

    _, data, response = with_loader("Finishing login...", exchange)
    credentials = update_credentials_from_response(
        {"api_url": api_base_url(), "csrf_token": data.get("csrf_token")},
        response,
        data,
    )
    if not credentials.get("access_token"):
        raise CliError(
            "The backend did not return an access token. The CLI OAuth flow needs "
            "the backend callback to return access_token and refresh_token for CLI clients."
        )
    save_credentials(credentials)
    username = credentials.get("username") or decode_jwt_payload(credentials["access_token"]).get(
        "sub"
    )
    console.print(f"[green]Logged in as {username}[/green]")


def logout() -> None:
    """Invalidate the current session and remove local credentials."""
    credentials = load_credentials()
    if credentials.get("refresh_token"):
        try:
            with_loader(
                "Logging out...",
                lambda: request_json(
                    "POST",
                    "/auth/logout",
                    body={"refresh_token": credentials.get("refresh_token")},
                    credentials=credentials,
                    csrf=True,
                    retry_refresh=False,
                ),
            )
        except CliError as exc:
            console.print(f"[yellow]Remote logout failed: {exc}[/yellow]")
    clear_credentials()
    console.print("[green]Logged out.[/green]")


def whoami() -> None:
    """Show the current local session."""
    credentials = require_credentials()
    payload = decode_jwt_payload(credentials["access_token"])
    table = Table(show_header=False)
    table.add_column("key", style="bold")
    table.add_column("value")
    table.add_row("api_url", credentials.get("api_url", api_base_url()))
    table.add_row("username", str(credentials.get("username", "")))
    table.add_row("user_id", str(credentials.get("user_id") or payload.get("sub", "")))
    table.add_row("token_type", str(payload.get("type", "access")))
    table.add_row("expires_at", str(payload.get("exp", "")))
    console.print(table)
