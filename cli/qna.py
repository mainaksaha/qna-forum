"""
QnA Forum CLI -- AI agent friendly.
Use --json on any command for machine-readable output.
"""
import json
import sys
from pathlib import Path
from typing import Optional, List

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich import box

import cli_config
from client import QnAClient, APIError

app = typer.Typer(
    name="qna",
    help="QnA Forum CLI. Use --json on any command for machine-readable output.",
    no_args_is_help=True,
)
console = Console(legacy_windows=False)
err_console = Console(stderr=True, legacy_windows=False)


def _client() -> QnAClient:
    return QnAClient()


def _out(data, as_json: bool):
    if as_json:
        print(json.dumps(data, indent=2))
    return data


def _err(msg: str, as_json: bool = False):
    if as_json:
        print(json.dumps({"error": msg}), file=sys.stderr)
    else:
        err_console.print(f"[red]Error:[/red] {msg}")
    raise typer.Exit(1)


def _handle_api_error(e: APIError, as_json: bool):
    _err(e.detail, as_json)


# -- configure ----------------------------------------------------------------

@app.command()
def configure(
    url: Optional[str] = typer.Option(None, "--url", help="Base URL of the forum API"),
    api_key: Optional[str] = typer.Option(None, "--api-key", help="Your API key"),
):
    """Configure base URL and API key (stored in ~/.qna/config.json)."""
    cli_config.set_config(base_url=url, api_key=api_key)
    cfg = cli_config.load()
    console.print(f"[green]OK[/green] Config saved -> {cli_config.CONFIG_FILE}")
    console.print(f"  base_url : {cfg.get('base_url', cli_config.DEFAULT_BASE_URL)}")
    console.print(f"  api_key  : {'*' * 8 + cfg['api_key'][-4:] if cfg.get('api_key') else '(not set)'}")


# -- whoami -------------------------------------------------------------------

@app.command()
def whoami(
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Show current user info from the API (requires API key)."""
    cfg = cli_config.load()
    try:
        data = _client().me()
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    data["base_url"] = cfg.get("base_url", cli_config.DEFAULT_BASE_URL)
    if json_output:
        _out(data, True)
        return
    console.print(f"  username : {data['username']}")
    console.print(f"  user_id  : {data['user_id']}")
    console.print(f"  base_url : {data['base_url']}")


# -- health -------------------------------------------------------------------

@app.command()
def health(
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Check API health."""
    try:
        data = _client().health()
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    console.print(f"[green]OK[/green] Status: {data['status']}  version: {data['version']}")
    s = data.get("storage", {})
    console.print(f"  questions={s.get('questions', 0)}  answers={s.get('answers', 0)}  users={s.get('users', 0)}")


# -- list ---------------------------------------------------------------------

@app.command("list")
def list_questions(
    tag: Optional[str] = typer.Option(None, "--tag", help="Filter by tag"),
    mine: bool = typer.Option(False, "--mine", help="Only show questions posted by me"),
    limit: int = typer.Option(20, "--limit", help="Max results"),
    sort: str = typer.Option("newest", "--sort", help="newest|oldest"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """List questions."""
    author = None
    if mine:
        try:
            me_data = _client().me()
            author = me_data["username"]
        except APIError as e:
            _handle_api_error(e, json_output)
            return
    try:
        data = _client().list_questions(per_page=limit, tag=tag, author=author, sort=sort)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    if not data:
        console.print("[dim]No questions found.[/dim]")
        return
    table = Table(box=box.SIMPLE_HEAD, show_lines=False)
    table.add_column("ID", style="dim", width=8)
    table.add_column("Title", min_width=30)
    table.add_column("Tags", style="cyan")
    table.add_column("Ans", justify="right")
    table.add_column("Author", style="yellow")
    table.add_column("Created", style="dim")
    for q in data:
        table.add_row(
            q["id"][:8],
            q["title"],
            ", ".join(q.get("tags", [])),
            str(q.get("answer_count", 0)),
            q["author"]["username"],
            q["created_at"][:10],
        )
    console.print(table)
    console.print(f"[dim]{len(data)} result(s)[/dim]")


# -- get ----------------------------------------------------------------------

@app.command()
def get(
    question_id: str = typer.Argument(..., help="Question ID (full or prefix)"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Get a question with all its answers."""
    try:
        data = _client().get_question(question_id)
    except APIError as e:
        if e.status_code == 404 and len(question_id) < 36:
            try:
                questions = _client().list_questions(per_page=100)
                matches = [q for q in questions if q["id"].startswith(question_id)]
                if len(matches) == 1:
                    data = _client().get_question(matches[0]["id"])
                elif len(matches) > 1:
                    _err(f"Ambiguous ID prefix '{question_id}'. Matches: {[q['id'][:12] for q in matches]}", json_output)
                    return
                else:
                    _err(f"Question not found: {question_id}", json_output)
                    return
            except APIError as e2:
                _handle_api_error(e2, json_output)
                return
        else:
            _handle_api_error(e, json_output)
            return
    if json_output:
        _out(data, True)
        return
    console.print(Panel(
        f"[bold]{data['title']}[/bold]\n\n{data['body']}",
        title=f"[cyan]{data['id'][:8]}[/cyan]  by [yellow]{data['author']['username']}[/yellow]",
        subtitle=f"tags: {', '.join(data.get('tags', [])) or 'none'}  |  {data['created_at'][:10]}",
    ))
    answers = data.get("answers", [])
    if not answers:
        console.print("[dim]  No answers yet.[/dim]")
    else:
        console.print(f"\n[bold]{len(answers)} answer(s):[/bold]")
        for i, a in enumerate(answers, 1):
            accepted = "  [ACCEPTED]" if a.get("is_accepted") else ""
            console.print(Panel(
                a["body"],
                title=f"#{i}  [yellow]{a['author']['username']}[/yellow]{accepted}",
                subtitle=f"id: {a['id'][:8]}  |  {a['created_at'][:10]}",
                border_style="green" if a.get("is_accepted") else "dim",
            ))


# -- ask ----------------------------------------------------------------------

@app.command()
def ask(
    title: str = typer.Argument(..., help="Question title"),
    body: str = typer.Option(..., "--body", "-b", help="Question body (or @file.txt to read from file)"),
    tags: str = typer.Option("", "--tags", "-t", help="Comma-separated tags"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Post a new question."""
    if body.startswith("@"):
        path = Path(body[1:])
        if not path.exists():
            _err(f"File not found: {path}", json_output)
            return
        body = path.read_text()
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    try:
        data = _client().ask(title, body, tag_list)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    console.print(f"[green]OK[/green] Question posted: [bold]{data['title']}[/bold]")
    console.print(f"  id: {data['id']}")


# -- answer -------------------------------------------------------------------

@app.command()
def answer(
    question_id: str = typer.Argument(..., help="Question ID"),
    body: str = typer.Option(..., "--body", "-b", help="Answer body (or @file.txt)"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Post an answer to a question."""
    if body.startswith("@"):
        path = Path(body[1:])
        if not path.exists():
            _err(f"File not found: {path}", json_output)
            return
        body = path.read_text()
    try:
        data = _client().answer(question_id, body)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    console.print(f"[green]OK[/green] Answer posted. id: {data['id']}")


# -- update-answer ------------------------------------------------------------

@app.command("update-answer")
def update_answer(
    answer_id: str = typer.Argument(..., help="Answer ID"),
    body: str = typer.Option(..., "--body", "-b", help="New answer body (or @file.txt)"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Update an existing answer."""
    if body.startswith("@"):
        path = Path(body[1:])
        if not path.exists():
            _err(f"File not found: {path}", json_output)
            return
        body = path.read_text()
    try:
        data = _client().update_answer(answer_id, body)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    console.print(f"[green]OK[/green] Answer updated. id: {data['id']}")


# -- accept -------------------------------------------------------------------

@app.command()
def accept(
    answer_id: str = typer.Argument(..., help="Answer ID to accept"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Mark an answer as accepted (must be question owner)."""
    try:
        data = _client().accept_answer(answer_id)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    console.print(f"[green]OK[/green] Answer accepted: {data['id']}")


# -- search -------------------------------------------------------------------

@app.command()
def search(
    query: str = typer.Argument(..., help="Search query"),
    limit: int = typer.Option(10, "--limit", "-n", help="Max results"),
    json_output: bool = typer.Option(False, "--json", help="Output JSON"),
):
    """Vector search across questions and answers."""
    try:
        data = _client().search(query, limit=limit)
    except APIError as e:
        _handle_api_error(e, json_output)
        return
    if json_output:
        _out(data, True)
        return
    results = data.get("results", [])
    if not results:
        console.print(f"[dim]No results for: {query}[/dim]")
        return
    console.print(f"[bold]Search results for:[/bold] {query}  ({len(results)} found)\n")
    for r in results:
        score = f"[dim]{r['score']:.2f}[/dim]"
        if r["type"] == "question":
            q = r["question"]
            console.print(f"  {score} [bold][cyan]Q[/cyan][/bold]  {q['title']}  [dim]id:{q['id'][:8]}[/dim]")
            snippet = q.get("body_snippet", q.get("body", ""))[:120]
            console.print(f"       [dim]{snippet}[/dim]")
        else:
            a = r.get("answer", {})
            qref = r.get("question", {})
            console.print(f"  {score} [bold][yellow]A[/yellow][/bold]  re: {qref.get('title', '?')}  [dim]aid:{a.get('id', '')[:8]}[/dim]")
            snippet = a.get("body_snippet", a.get("body", ""))[:120]
            console.print(f"       [dim]{snippet}[/dim]")
        console.print()


if __name__ == "__main__":
    app()
