from importlib.metadata import version
from unittest.mock import patch

import pytest

from critique_api_cli import cli
from critique_api_cli import __version__


def test_runtime_version_matches_package_metadata():
    assert __version__ == version("critique-api-cli")


def test_cli_requires_api_key(monkeypatch):
    monkeypatch.delenv("CRITIQUE_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="CRITIQUE_API_KEY is not set"):
        cli.request_json("GET", "/v1/design-api")


def test_cli_builds_authenticated_json_request(monkeypatch):
    monkeypatch.setenv("CRITIQUE_API_KEY", "secret-test-key")
    monkeypatch.setenv("CRITIQUE_BASE_URL", "https://api.example.test/")

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return b'{"response":{"id":42}}'

    with patch.object(cli, "urlopen", return_value=FakeResponse()) as request:
        result = cli.request_json(
            "POST",
            "/v1/design-api",
            {"original_prompt": "Create an endpoint"},
        )

    outgoing = request.call_args.args[0]
    assert outgoing.full_url == "https://api.example.test/v1/design-api"
    assert outgoing.method == "POST"
    assert outgoing.get_header("X-api-key") == "secret-test-key"
    assert outgoing.get_header("User-agent") == "critique-api-cli/0.1.1"
    assert outgoing.data == b'{"original_prompt": "Create an endpoint"}'
    assert result == {"response": {"id": 42}}


def test_cli_accepts_json_from_a_file(tmp_path):
    fixture = tmp_path / "request.json"
    fixture.write_text('{"company":"OpenAI"}', encoding="utf-8")
    assert cli.json_argument(f"@{fixture}") == {"company": "OpenAI"}


def test_cli_requires_explicit_delete_confirmation():
    args = cli.build_parser().parse_args(["delete", "42"])
    with pytest.raises(RuntimeError, match="deletion requires --yes"):
        cli.execute(args)


def test_cli_requires_nodes_and_edges_together():
    args = cli.build_parser().parse_args(
        ["update", "42", "--nodes", '[{"name":"research"}]']
    )
    with pytest.raises(RuntimeError, match="--nodes and --edges"):
        cli.execute(args)
