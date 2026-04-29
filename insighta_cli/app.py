import typer

from insighta_cli.commands import auth
from insighta_cli.commands.profiles import profiles_app
from insighta_cli.console import console
from insighta_cli.errors import CliError

app = typer.Typer(help="Insighta Labs+ command line client.")
app.add_typer(profiles_app, name="profiles")
auth.register(app)


def run() -> None:
    try:
        app()
    except CliError as exc:
        console.print(f"[red]Error:[/red] {exc}")
        raise typer.Exit(1) from exc
