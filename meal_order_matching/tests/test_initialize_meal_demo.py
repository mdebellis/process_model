"""Exercise the one-time loader without a live repository or real credentials."""
import importlib.util
from pathlib import Path
from unittest.mock import Mock, call

import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("initialize_meal_demo", ROOT / "initialize_meal_demo.py")
loader = importlib.util.module_from_spec(spec)
spec.loader.exec_module(loader)


@pytest.fixture
def client(monkeypatch):
    native = pytest.importorskip("franz.openrdf.connect")
    connect = Mock()
    monkeypatch.setattr(native, "ag_connect", connect)
    for key, value in {
        "HOST": "demo.invalid", "PORT": "10035", "PROTOCOL": "http",
        "CATALOG": "examples", "REPOSITORY": "alternate_demo",
        "USER": "loader", "PASSWORD": "test-only",
    }.items():
        monkeypatch.setenv("AGRAPH_" + key, value)
    return connect


def test_loads_working_file_once_into_configured_empty_repository(client, monkeypatch, tmp_path, capsys):
    from franz.openrdf.rio.rdfformat import RDFFormat

    monkeypatch.chdir(tmp_path)
    conn = client.return_value
    conn.size.side_effect = [0, 1234]
    assert loader.main([]) == 0
    client.assert_called_once_with(
        "alternate_demo", host="demo.invalid", port=10035, protocol="http", catalog="examples",
        user="loader", password="test-only", create=True, clear=False,
    )
    assert conn.method_calls == [
        call.openSession(autocommit=False),
        call.size(),
        call.addFile(str(ROOT / "ontologies/process_model_with_examples.rdf"),
                     format=RDFFormat.RDFXML, context=None, serverSide=False),
        call.size(), call.commit(), call.closeSession(), call.close(),
    ]
    assert capsys.readouterr().out == "Loaded 1,234 triples into alternate_demo.\n"


def test_nonempty_repository_is_left_alone(client, capsys):
    conn = client.return_value
    conn.size.return_value = 1
    assert loader.main([]) == 1
    conn.size.assert_called_once_with()
    conn.addFile.assert_not_called()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()
    assert "alternate_demo is not empty" in capsys.readouterr().err


def test_native_client_error_cannot_print_server_response(client, capsys):
    from franz.miniclient.request import RequestError

    def failure(*args, **kwargs):
        raise RequestError(403, "sensitive server response")

    client.side_effect = failure
    assert loader.main([]) == 2
    output = capsys.readouterr()
    assert "sensitive" not in output.out + output.err
    assert "permissions" in output.err


def test_zero_statement_load_rolls_back(client):
    conn = client.return_value
    conn.size.return_value = 0
    assert loader.main([]) == 2
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()


@pytest.mark.parametrize("mode", ["missing file", "missing repository", "blank repository", "help"])
def test_preflight_does_not_connect(client, monkeypatch, tmp_path, mode):
    if mode == "missing file":
        monkeypatch.setattr(loader, "ONTOLOGY", tmp_path / "missing.rdf")
    elif mode == "missing repository":
        monkeypatch.delenv("AGRAPH_REPOSITORY")
    elif mode == "blank repository":
        monkeypatch.setenv("AGRAPH_REPOSITORY", "  ")
    with pytest.raises(SystemExit) as error:
        loader.main(["--help"] if mode == "help" else [])
    assert error.value.code == (0 if mode == "help" else 2)
    client.assert_not_called()


@pytest.mark.parametrize("stage, message", [
    ("addFile", "before commit"),
    ("commit", "Commit status is unknown"),
    ("close", "import committed"),
])
def test_errors_distinguish_commit_status_and_hide_details(client, capsys, stage, message):
    conn = client.return_value
    conn.size.side_effect = [0, 2]
    getattr(conn, stage).side_effect = RuntimeError("sensitive server response")
    assert loader.main([]) == 2
    if stage == "addFile":
        conn.commit.assert_not_called()
    if stage == "close":
        conn.rollback.assert_not_called()
    else:
        conn.rollback.assert_called_once()
    conn.close.assert_called_once()
    output = capsys.readouterr()
    assert not output.out and message in output.err
    assert "sensitive" not in output.err
