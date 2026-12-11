"""The import addition must preserve old subjects and supply a runnable fixture."""
from datetime import datetime, timezone
from pathlib import Path
import subprocess

from rdflib import Graph

from meal_order_matching.graph_io import OfflineReader
from meal_order_matching.lifecycle_demo import evaluate_lifecycle

ROOT = Path(__file__).resolve().parents[2]
BASELINE = "440753c81d788d0a6bb6e0848df7ed4bf5abab47"
SOURCE = "ontologies/process_model_with_examples.rdf"


def test_import_addition_preserves_old_resources_and_runs_complete_trace(tmp_path):
    previous = subprocess.run(["git", "show", f"{BASELINE}:{SOURCE}"], cwd=ROOT,
                              capture_output=True, check=True).stdout
    baseline_path = tmp_path / "baseline.rdf"
    baseline_path.write_bytes(previous)
    reader = OfflineReader(baseline_path)
    old_subjects = set(reader.graph.subjects())
    additions = Graph().parse(ROOT / "meal_order_matching/lifecycle/lifecycle_additions.nt",
                             format="nt")
    assert not old_subjects.intersection(additions.subjects())
    canonical = Graph().parse(ROOT / SOURCE)
    assert all(triple in canonical for triple in additions)
    reader.graph += additions
    report, output = evaluate_lifecycle(reader, "Increment_Test",
                                       datetime(2026, 12, 11, tzinfo=timezone.utc))
    assert [r["outcome"] for r in report["reviews"]] == ["Rejected", "Approved"]
    assert report["readiness"]["result"] == "Satisfied"
    assert report["readiness"]["ready_quantity"] == 900
    assert not {str(subject) for subject in old_subjects}.intersection(output.subjects)
