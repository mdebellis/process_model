"""Local Camunda 8.10 exercise. Python 3.11+, standard library only.

Deploy the three .form files and then Update_RAG_Corpus.bpmn in Desktop
Modeler to c8run (local). In separate terminals in this directory run
    python rag_stubs.py work
    python rag_stubs.py start minor
With initialize_corpus_update after the start event, Desktop Modeler Play
can replace the start command for a pass run. Keep the worker running.
Use Tasklist for human steps. Watch the worker console for simulated results.
Stop the worker with Ctrl+C. To resume polling use work, not start (which
creates a new instance). Run python -m unittest -v test_rag_stubs offline.

Scenarios: pass, minor, major, reject, retry. For reject, manually decline
the first review. For minor/major, select the matching repair in Tasklist.
The human choice controls routing. Tests pass on the second evaluation.
Retry fails the first vector job delivery once and uses a Camunda retry.

Use an isolated local cluster with no competing workers for these job types.
Activation leases jobs by type. Unrelated jobs are left to expire. This demo
never edits documents, calls a graph, generates embeddings or publishes.
"""
import argparse
import json
import time
from http.client import HTTPConnection, HTTPException
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROCESS_ID = "Process_1fc6fna"
SCENARIOS = ("pass", "minor", "major", "reject", "retry")


def inputs(scenario):
    data = json.loads((HERE / "input_documents_test_data.json").read_text(encoding="utf-8-sig"))
    options = data["candidate_documents"]
    ids = [item["value"] for item in options]
    if not ids or len(set(ids)) != len(ids) or not all(ids):
        raise ValueError("Expected unique, nonempty candidate IDs")
    return dict(data, rag_stub=True, test_scenario=scenario, evaluation_round=0)


INITIALIZE = "initialize_corpus_update"


def initialize_corpus_update(v):
    """Supply defaults for Play and keep any explicit launcher inputs."""
    scenario = v.get("test_scenario", "pass")
    if scenario not in SCENARIOS:
        raise ValueError("Unknown test scenario")
    return {k: value for k, value in inputs(scenario).items() if k not in v}


def scrape(v):
    approved = v.get("approved_documents")
    valid = {item["value"] for item in v["candidate_documents"]}
    if not isinstance(approved, list) or not approved or not all(
        isinstance(doc, str) and doc in valid for doc in approved
    ) or len(set(approved)) != len(approved):
        raise ValueError("Select one or more distinct candidate IDs")
    return {"document_count": len(approved), "chunk_count": 12 * len(approved)}


def recognize(v):
    return {"author_count": 3 * v["document_count"]}


def materialize(v):
    return {"inferred_triples": 5 * v["author_count"]}


def vectorize(v):
    return {"vector_count": v["chunk_count"]}


def evaluate(v):
    number = v["evaluation_round"] + 1
    issue = {
        "minor": "Three authors expected, two linked. Correct author metadata and retest.",
        "major": "PDF text is incomplete. Revisit document selection and rebuild.",
    }.get(v["test_scenario"]) if number == 1 else None
    if issue:
        issue = f"{v['approved_documents'][0]}: {issue}"
    return {
        "evaluation_round": number,
        "tests_passed": issue is None,
        "test_summary": issue or "All simulated checks passed.",
        # Every evaluation needs a fresh decision, even after a repair.
        "publication_approved": False,
        "review_comments": "",
        "corrective_actions": "",
        "repair_scope": None,
        "minor_errors": None,
    }


HANDLERS = {
    INITIALIZE: initialize_corpus_update,
    "use_python_libraries_for_doc_scraping": scrape,
    "use_python_libraries_for_entity_recognition": recognize,
    "run_materializer": materialize,
    "generate_vectors": vectorize,
    "run_automated_tests": evaluate,
}


def post(path, payload):
    connection = HTTPConnection("localhost", 8080, timeout=10)
    try:
        connection.request("POST", "/v2/" + path, json.dumps(payload),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        body = response.read()
        if not 200 <= response.status < 300:
            raise RuntimeError(f"{path}: HTTP {response.status} {body[:500]!r}")
        return json.loads(body) if body else {}
    finally:
        connection.close()


def handle(job):
    key, kind, v = job["jobKey"], job["type"], job["variables"]
    # Only the initialization task may opt an unmarked Play instance into the demo.
    bootstrap = kind == INITIALIZE and "rag_stub" not in v
    if job["processDefinitionId"] != PROCESS_ID or (not bootstrap and v.get("rag_stub") is not True):
        raise RuntimeError(f"Unrelated job {key}. Leaving its lease to expire.")
    prefix = f"jobs/{key}/"
    print(job["processInstanceKey"], kind, flush=True)
    if (kind == "generate_vectors" and v["test_scenario"] == "retry"
            and not v.get("retry_simulated") and job["retries"] > 1):
        print("Simulating one transient vector failure.", flush=True)
        post(prefix + "failure", {"retries": job["retries"] - 1,
                                 "errorMessage": "Simulated timeout",
                                 "variables": {"retry_simulated": True}})
        return
    try:
        output = HANDLERS[kind](v)
    except (KeyError, ValueError, TypeError, OSError) as error:
        post(prefix + "failure", {"retries": 0, "errorMessage": str(error)})
        raise
    post(prefix + "completion", {"variables": output})
    print(json.dumps(output), flush=True)
    if kind == "run_automated_tests" and v["test_scenario"] == "reject" and output["evaluation_round"] == 1:
        print("For this scenario leave approval unchecked, then choose minor repair.", flush=True)


def work():
    print(f"Polling local Camunda for {len(HANDLERS)} RAG job types. Ctrl+C stops polling.")
    while True:
        for kind in HANDLERS:
            result = post("jobs/activation", {
                "type": kind, "worker": "rag-stubs", "timeout": 30000,
                "maxJobsToActivate": 1, "requestTimeout": -1,
            })
            for job in result.get("jobs", []):
                handle(job)
        time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("work")
    start = actions.add_parser("start")
    start.add_argument("scenario", choices=SCENARIOS)
    args = parser.parse_args()
    if args.action == "work":
        work()
    else:
        result = post("process-instances", {
            "processDefinitionId": PROCESS_ID, "variables": inputs(args.scenario)
        })
        print("Started", result["processInstanceKey"], "Open http://localhost:8080/tasklist")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
    except (OSError, HTTPException, RuntimeError) as exc:
        raise SystemExit(f"Check c8run and deployment in Operate: {exc}") from exc
