from typer.testing import CliRunner

from insighta_cli.app import app

runner = CliRunner()


def test_root_help_lists_expected_commands():
    result = runner.invoke(app, ["--help"])

    assert result.exit_code == 0
    assert "login" in result.stdout
    assert "profiles" in result.stdout


def test_profiles_help_lists_expected_commands():
    result = runner.invoke(app, ["profiles", "--help"])

    assert result.exit_code == 0
    assert "list" in result.stdout
    assert "search" in result.stdout
    assert "export" in result.stdout
