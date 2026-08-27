"""Manage Critique designed APIs with no third-party runtime dependencies."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import __version__


DEFAULT_BASE_URL = "https://api.critique-labs.ai"


def json_argument(value: str) -> Any:
    if value.startswith("@"):
        value = Path(value[1:]).read_text(encoding="utf-8")
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        raise argparse.ArgumentTypeError(f"invalid JSON: {exc}") from exc


def request_json(method: str, path: str, body: Any = None) -> Any:
    api_key = os.getenv("CRITIQUE_API_KEY")
    if not api_key:
        raise RuntimeError("CRITIQUE_API_KEY is not set")
    base_url = os.getenv("CRITIQUE_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    data = None if body is None else json.dumps(body).encode("utf-8")
    request = Request(
        f"{base_url}{path}",
        data=data,
        method=method,
        headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": f"critique-api-cli/{__version__}",
            "X-API-Key": api_key,
        },
    )
    try:
        with urlopen(request, timeout=130) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        try:
            detail = json.loads(raw)
            message = detail.get("error") or detail.get("detail") or raw
        except json.JSONDecodeError:
            message = raw
        raise RuntimeError(f"Critique API returned {exc.code}: {message}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach Critique API: {exc.reason}") from exc


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Create and use Critique API endpoints")
    parser.add_argument("--version", action="version", version=__version__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    create = subparsers.add_parser("create", help="Create an endpoint from a prompt")
    create.add_argument("--prompt", required=True)

    subparsers.add_parser("list", help="List designed endpoints")

    get = subparsers.add_parser("get", help="Inspect one designed endpoint")
    get.add_argument("id", type=int)

    update = subparsers.add_parser("update", help="Modify a designed endpoint")
    update.add_argument("id", type=int)
    update.add_argument("--name", dest="api_name")
    update.add_argument("--stub")
    update.add_argument("--original-prompt")
    update.add_argument("--instructions", dest="template_prompt")
    update.add_argument("--inputs", type=json_argument)
    update.add_argument("--output", dest="output_format", type=json_argument)
    update.add_argument("--nodes", type=json_argument)
    update.add_argument("--edges", type=json_argument)

    delete = subparsers.add_parser("delete", help="Delete a designed endpoint")
    delete.add_argument("id", type=int)
    delete.add_argument("--yes", action="store_true", help="Confirm permanent deletion")

    run = subparsers.add_parser("run", help="Invoke a designed endpoint")
    run.add_argument("stub")
    run.add_argument("--data", required=True, type=json_argument)

    return parser


def execute(args: argparse.Namespace) -> Any:
    if args.command == "create":
        return request_json("POST", "/v1/design-api", {"original_prompt": args.prompt})
    if args.command == "list":
        return request_json("GET", "/v1/design-api")
    if args.command == "get":
        return request_json("GET", f"/v1/design-api/{args.id}")
    if args.command == "update":
        fields = {
            key: value
            for key, value in vars(args).items()
            if key not in {"command", "id"} and value is not None
        }
        if not fields:
            raise RuntimeError("provide at least one field to update")
        if ("nodes" in fields) != ("edges" in fields):
            raise RuntimeError("--nodes and --edges must be provided together")
        return request_json("PATCH", f"/v1/design-api/{args.id}", fields)
    if args.command == "delete":
        if not args.yes:
            raise RuntimeError("deletion requires --yes")
        return request_json("DELETE", f"/v1/design-api/{args.id}")
    if args.command == "run":
        return request_json("POST", f"/v1/user-defined-service/{args.stub}", args.data)
    raise RuntimeError(f"unsupported command: {args.command}")


def main() -> int:
    try:
        result = execute(build_parser().parse_args())
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except (RuntimeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
