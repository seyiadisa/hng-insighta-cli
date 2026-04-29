# Insighta CLI

Insighta CLI is the command line interface for the Insighta Labs+ Profile Intelligence platform. It talks to the Stage 3 backend API, authenticates requests, lists and searches profiles, creates profiles for admins, and exports profile data as CSV.

## Features

- GitHub OAuth PKCE login flow for CLI users
- Development token import for local backend testing
- Local credential storage at `~/.insighta/credentials.json`
- Automatic access-token refresh when the backend returns `401`
- Profile list, detail, natural-language search, create, and CSV export commands
- Rich terminal tables and loading states
- Required `X-API-Version: 1` header on all profile API requests

## Requirements

- Python `3.14+`
- `uv`
- A running Insighta backend API

The CLI uses the package manager implied by this repository's lockfile: `uv`.

## Installation

Install dependencies:

```powershell
uv sync
```

Install the CLI package in editable mode:

```powershell
uv pip install -e .
```

Verify the command:

```powershell
insighta --help
```

If you only want to run it from the repository without installing the console script:

```powershell
uv run python main.py --help
```

## Configuration

Set the backend URL with:

```powershell
$env:INSIGHTA_API_URL = "http://127.0.0.1:8000"
```

If `INSIGHTA_API_URL` is not set, the CLI defaults to:

```text
http://127.0.0.1:8000
```

For the OAuth browser flow, also set:

```powershell
$env:INSIGHTA_GITHUB_CLIENT_ID = "<github-oauth-client-id>"
```

Credentials are stored locally at:

```text
~/.insighta/credentials.json
```

Do not commit this credentials file.

## Authentication

### OAuth Login

The Stage 3 TRD requires the CLI to authenticate with GitHub OAuth and PKCE.

When you run:

```powershell
insighta login
```

The CLI:

1. Generates a `state`, `code_verifier`, and `code_challenge`.
2. Starts a temporary callback server on `127.0.0.1`.
3. Opens the GitHub OAuth page in your browser.
4. Captures the GitHub callback.
5. Sends `code`, `state`, `code_verifier`, and callback metadata to the backend.
6. Stores the returned tokens locally.

Expected backend behavior for CLI clients:

- Return an `access_token`
- Return a `refresh_token`
- Optionally return a `csrf_token` and `username`

### Development Token Import

The current backend implementation may still be browser-cookie oriented during development. To test protected profile commands without the full CLI OAuth exchange, import tokens manually:

```powershell
insighta login --access-token "<access-token>" --refresh-token "<refresh-token>" --csrf-token "<csrf-token>"
```

`--refresh-token` and `--csrf-token` are optional, but commands that require CSRF or refresh behavior need them.

### Logout

```powershell
insighta logout
```

The CLI attempts to invalidate the refresh token on the backend, then removes local credentials.

### Session Info

```powershell
insighta whoami
```

This prints the configured API URL and decoded token metadata available locally.

## Command Reference

### Auth

```powershell
insighta login
insighta logout
insighta whoami
```

### List Profiles

```powershell
insighta profiles list
```

Supported filters:

```powershell
insighta profiles list --gender male
insighta profiles list --country NG
insighta profiles list --age-group adult
insighta profiles list --min-age 25 --max-age 40
```

Sorting and pagination:

```powershell
insighta profiles list --sort-by age --order desc
insighta profiles list --page 2 --limit 20
```

Supported `--sort-by` values depend on the backend, currently:

```text
age
created_at
gender_probability
```

Supported `--order` values:

```text
asc
desc
```

### Get One Profile

```powershell
insighta profiles get <profile-id>
```

### Natural Language Search

```powershell
insighta profiles search "young males from nigeria"
```

Pagination is also supported:

```powershell
insighta profiles search "adult females from kenya" --page 1 --limit 10
```

### Create Profile

Admin role required:

```powershell
insighta profiles create --name "Harriet Tubman"
```

### Export Profiles

```powershell
insighta profiles export --format csv
```

With filters:

```powershell
insighta profiles export --format csv --gender male --country NG
```

The CSV is saved to the current working directory. The CLI uses the backend's `Content-Disposition` filename when present.

## Backend Contract

The CLI expects the backend to expose:

```text
GET    /auth/github
GET    /auth/github/callback
POST   /auth/refresh
POST   /auth/logout
GET    /api/profiles
POST   /api/profiles
GET    /api/profiles/search
GET    /api/profiles/export
GET    /api/profiles/{profile_id}
DELETE /api/profiles/{profile_id}
```

Profile API requests include:

```text
X-API-Version: 1
Authorization: Bearer <access-token>
```

Requests that require CSRF also include:

```text
X-CSRF-Token: <csrf-token>
Cookie: csrf_token=<csrf-token>; refresh_token=<refresh-token>; access_token=<access-token>
```

## Token Handling

The CLI stores tokens locally in JSON. On API calls:

1. It sends the access token as a bearer token.
2. If the backend returns `401` and a refresh token is available, it calls `/auth/refresh`.
3. If refresh succeeds, it updates the local credentials file and retries the original request once.
4. If refresh fails, the user should run `insighta login` again.

## Project Structure

```text
.
|-- main.py
|-- pyproject.toml
|-- uv.lock
|-- README.md
`-- insighta_cli
    |-- app.py
    |-- client.py
    |-- config.py
    |-- console.py
    |-- errors.py
    |-- oauth.py
    |-- rendering.py
    |-- storage.py
    |-- tokens.py
    `-- commands
        |-- auth.py
        `-- profiles.py
```

## Development

Run syntax checks:

```powershell
uv run python -m compileall main.py insighta_cli
```

Run command smoke checks:

```powershell
uv run python main.py --help
uv run python main.py profiles --help
```

Reinstall the editable console script after changing `pyproject.toml`:

```powershell
uv pip install -e .
```

## CI/CD

GitHub Actions runs on pushes and pull requests targeting `main`.

The workflow is defined in:

```text
.github/workflows/ci.yml
```

It runs:

```powershell
uv sync --all-groups
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

## Troubleshooting

### `Error: You are not logged in`

Run:

```powershell
insighta login
```

or import development tokens:

```powershell
insighta login --access-token "<access-token>"
```

### `API version header required`

The CLI sends `X-API-Version: 1` automatically for profile routes. If you still see this, confirm you are running the latest installed editable package:

```powershell
uv pip install -e .
```

### `The backend did not return an access token`

The backend OAuth callback is not yet returning CLI tokens. Update the backend callback/exchange endpoint to return token JSON for CLI clients, or use development token import while testing.

### `Could not reach API`

Confirm the backend is running and `INSIGHTA_API_URL` points to it:

```powershell
$env:INSIGHTA_API_URL = "http://127.0.0.1:8000"
```

## Notes

- `analyst` users can read and search profiles.
- `admin` users can create and delete profiles.
- The CLI currently implements profile create/export/list/get/search. Delete support can be added if the product requirements expose it as a CLI command.
