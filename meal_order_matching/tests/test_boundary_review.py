"""Regression checks for CLI output and persistence boundaries."""

from contextlib import contextmanager
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from meal_order_matching import adapter
from meal_order_matching.__main__ import main
from meal_order_matching.graph_io import OfflineReader


ROOT = Path(__file__).resolve().parents[2]
ONTOLOGY = ROOT / "ontologies/process_model_with_examples.rdf"


def arguments(output, ontology=ONTOLOGY):
    return ["--ontology", str(ontology), "--snapshot", "Meal_Matching_Inputs_Round_2",
            "--run-name", "Boundary_Review", "--output", str(output)]


def test_cli_refuses_existing_result_path_without_overwrite(tmp_path, capsys):
    output = tmp_path / "existing.nt"
    original = b"Existing result must survive exactly.\n"
    output.write_bytes(original)
    assert main(arguments(output)) == 2
    assert output.read_bytes() == original
    error = json.loads(capsys.readouterr().err)
    assert error["status"] == "Evaluation_Error"
    assert error["persistence_status"] == "not_attempted"


def test_cli_refuses_ontology_as_output(tmp_path, capsys):
    # Protect the real authoritative source even if this regression recurs.
    ontology = tmp_path / "ontology_copy.rdf"
    original = ONTOLOGY.read_bytes()
    ontology.write_bytes(original)
    assert main(arguments(ontology, ontology)) == 2
    assert ontology.read_bytes() == original
    assert json.loads(capsys.readouterr().err)["persistence_status"] == "not_attempted"


def test_cli_output_failure_prevents_database_mutation(tmp_path, monkeypatch, capsys):
    connection = Mock()
    persist = Mock()

    @contextmanager
    def fake_connection():
        yield connection

    monkeypatch.setattr(adapter, "connect_from_environment", fake_connection)
    monkeypatch.setattr(adapter, "AllegroGraphReader", lambda _connection: OfflineReader(ONTOLOGY))
    monkeypatch.setattr(adapter, "persist_new_result", persist)
    # A parent component that is a regular file is reliably unwritable even
    # when tests run as a privileged user, unlike a permission-bit simulation.
    blocker = tmp_path / "not_a_directory"
    blocker.write_text("keep", encoding="utf-8")
    output = blocker / "result.nt"
    assert main(["--agraph", "--persist", "--snapshot", "Meal_Matching_Inputs_Round_2",
                 "--run-name", "Boundary_Review", "--output", str(output)]) == 2
    persist.assert_not_called()
    connection.addData.assert_not_called()
    connection.commit.assert_not_called()
    assert blocker.read_text(encoding="utf-8") == "keep"
    assert json.loads(capsys.readouterr().err)["persistence_status"] == "not_attempted"


def test_cli_refuses_existing_output_before_database_mutation(tmp_path, monkeypatch, capsys):
    persist = Mock()

    @contextmanager
    def fake_connection():
        yield Mock()

    monkeypatch.setattr(adapter, "connect_from_environment", fake_connection)
    monkeypatch.setattr(adapter, "AllegroGraphReader", lambda _connection: OfflineReader(ONTOLOGY))
    monkeypatch.setattr(adapter, "persist_new_result", persist)
    output = tmp_path / "existing.nt"
    output.write_text("preserve", encoding="utf-8")
    assert main(["--agraph", "--persist", "--snapshot", "Meal_Matching_Inputs_Round_2",
                 "--run-name", "Boundary_Review", "--output", str(output)]) == 2
    persist.assert_not_called()
    assert output.read_text(encoding="utf-8") == "preserve"
    assert json.loads(capsys.readouterr().err)["persistence_status"] == "not_attempted"


def test_cli_reports_uncertain_commit_without_destroying_prepared_artifact(tmp_path, monkeypatch, capsys):
    @contextmanager
    def fake_connection():
        yield Mock()

    monkeypatch.setattr(adapter, "connect_from_environment", fake_connection)
    monkeypatch.setattr(adapter, "AllegroGraphReader", lambda _connection: OfflineReader(ONTOLOGY))
    monkeypatch.setattr(adapter, "persist_new_result", Mock(side_effect=RuntimeError("sensitive server details")))
    output = tmp_path / "prepared.nt"
    assert main(["--agraph", "--persist", "--snapshot", "Meal_Matching_Inputs_Round_2",
                 "--run-name", "Boundary_Review", "--output", str(output)]) == 2
    error_text = capsys.readouterr().err
    error = json.loads(error_text)
    assert error["persistence_status"] == "commit_not_confirmed"
    assert error["output"] == str(output)
    assert output.exists()
    assert "sensitive server details" not in error_text


def test_cli_reports_committed_write_if_connection_cleanup_fails(tmp_path, monkeypatch, capsys):
    @contextmanager
    def fake_connection():
        try:
            yield Mock()
        finally:
            raise RuntimeError("cleanup failed after committed write")

    persist = Mock()
    monkeypatch.setattr(adapter, "connect_from_environment", fake_connection)
    monkeypatch.setattr(adapter, "AllegroGraphReader", lambda _connection: OfflineReader(ONTOLOGY))
    monkeypatch.setattr(adapter, "persist_new_result", persist)
    output = tmp_path / "committed.nt"
    assert main(["--agraph", "--persist", "--snapshot", "Meal_Matching_Inputs_Round_2",
                 "--run-name", "Boundary_Review", "--output", str(output)]) == 2
    error = json.loads(capsys.readouterr().err)
    assert error["persistence_status"] == "committed"
    assert error["output"] == str(output)
    persist.assert_called_once()
    assert output.exists()


def test_native_session_rolls_back_and_closes_on_failure(monkeypatch):
    client_connect = pytest.importorskip("franz.openrdf.connect")
    connection = Mock()
    connect = Mock(return_value=connection)
    monkeypatch.setattr(client_connect, "ag_connect", connect)
    monkeypatch.setenv("AGRAPH_REPOSITORY", "existing_demo_repository")
    with pytest.raises(RuntimeError, match="failure during assessment"):
        with adapter.connect_from_environment() as selected:
            assert selected is connection
            raise RuntimeError("failure during assessment")
    assert connect.call_args.kwargs["create"] is False
    assert connect.call_args.kwargs["clear"] is False
    connection.openSession.assert_called_once_with(autocommit=False)
    connection.rollback.assert_called_once()
    connection.closeSession.assert_called_once()
    connection.close.assert_called_once()
    connection.commit.assert_not_called()
