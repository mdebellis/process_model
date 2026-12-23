"""Offline checks against the actual forms, BPMN, and example inputs."""
import json
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

import rag_stubs as stub


class CorpusTest(unittest.TestCase):
    def setUp(self):
        self.v = stub.inputs("pass")
        self.v["approved_documents"] = ["DOC_001", "DOC_002", "DOC_003", "DOC_005"]

    def test_model_contract(self):
        model = ET.parse(stub.HERE / "Update_RAG_Corpus.bpmn").find("{*}process")
        self.assertEqual(model.get("id"), stub.PROCESS_ID)
        expected = set(stub.HANDLERS)
        start = model.find("{*}startEvent").get("id")
        select = model.find("{*}userTask[@name='Select and Approve Documents']").get("id")
        edges = [(f.get("sourceRef"), f.get("targetRef")) for f in model.findall("{*}sequenceFlow")]
        first, = [b for a, b in edges if a == start]
        if first == select:
            # Original BPMN is still supported via the Python launcher.
            expected.remove(stub.INITIALIZE)
        else:
            init = model.find(f"{{*}}serviceTask[@id='{first}']")
            self.assertIsNotNone(init)
            self.assertEqual(init.find(".//{*}taskDefinition").get("type"), stub.INITIALIZE)
            self.assertEqual([a for a, b in edges if b == first], [start])
            self.assertEqual([b for a, b in edges if a == first], [select])
        self.assertCountEqual([x.get("type") for x in model.iterfind(".//{*}taskDefinition")],
                              expected)
        forms = {}
        for name in ["Select_Documents", "Review_Evaluation", "Repair_Data_Errors"]:
            form = json.loads((stub.HERE / (name + ".form")).read_text(encoding="utf-8"))
            forms[name] = form
            self.assertEqual(form["id"], name + "_Form")
        tasks = {t.get("name"): t.find(".//{*}formDefinition").get("formId")
                 for t in model.findall("{*}userTask")}
        self.assertEqual(tasks, {
            "Select and Approve Documents": "Select_Documents_Form",
            "Review evaluation results and approve publication": "Review_Evaluation_Form",
            "Repair Data Errors": "Repair_Data_Errors_Form",
        })
        fields = {c.get("key"): c for c in forms["Select_Documents"]["components"]}
        options = fields["approved_documents"]
        self.assertEqual(options["type"], "checklist")
        self.assertTrue(options["validate"]["required"])
        self.assertEqual(options["valuesKey"], "candidate_documents")
        self.assertEqual(fields["selection_comments"]["type"], "textarea")
        self.assertTrue(all(d["label"] for d in self.v[options["valuesKey"]]))

    @patch("rag_stubs.post")
    def test_play_without_variables(self, post):
        stub.handle(dict(jobKey="123", processDefinitionId=stub.PROCESS_ID,
                         type=stub.INITIALIZE, variables={}, processInstanceKey="456"))
        post.assert_called_once_with("jobs/123/completion", {"variables": stub.inputs("pass")})

    def test_launcher_inputs_preserved(self):
        for scenario in stub.SCENARIOS:
            v = stub.inputs(scenario)
            self.assertEqual(stub.initialize_corpus_update(v), {})
            partial = {"test_scenario": scenario}
            partial.update(stub.initialize_corpus_update(partial))
            self.assertEqual(partial, v)

    @patch("rag_stubs.post")
    def test_initializer_guard(self, post):
        for process, v in [("other", {}), (stub.PROCESS_ID, {"rag_stub": False})]:
            with self.assertRaises(RuntimeError):
                stub.handle(dict(jobKey="123", processDefinitionId=process,
                                 type=stub.INITIALIZE, variables=v))
        post.assert_not_called()

    def test_pass(self):
        for handler in stub.HANDLERS.values():
            self.v.update(handler(self.v))
        self.assertEqual(self.v["document_count"], 4)
        self.assertEqual(self.v["vector_count"], 48)
        self.assertIs(self.v["tests_passed"], True)
        self.assertIs(self.v["publication_approved"], False)

    def test_invalid_selection(self):
        for ids in [[], ["unknown"], ["DOC_001"] * 2, "DOC_001"]:
            with self.assertRaises(ValueError):
                stub.scrape(dict(self.v, approved_documents=ids))

    def test_repairs(self):
        for scenario in ("minor", "major"):
            v = dict(self.v, test_scenario=scenario)
            v.update(stub.evaluate(v))
            self.assertIs(v["tests_passed"], False)
            v.update(publication_approved=True, repair_scope=scenario,
                     minor_errors=scenario == "minor", corrective_actions="Fixed")
            if scenario == "major":
                v["approved_documents"] = ["DOC_002"]
                for fn in (stub.scrape, stub.recognize, stub.materialize, stub.vectorize):
                    v.update(fn(v))
                self.assertEqual(v["vector_count"], 12)
            v.update(stub.evaluate(v))
            self.assertIs(v["tests_passed"], True)
            self.assertEqual(v["evaluation_round"], 2)
            self.assertIs(v["publication_approved"], False)
            self.assertIsNone(v["repair_scope"])

    def test_reviewer_can_decline_passing_tests(self):
        v = stub.evaluate(dict(self.v, test_scenario="reject"))
        self.assertTrue(v["tests_passed"])
        self.assertFalse(v["publication_approved"])

    @patch("rag_stubs.post")
    def test_retry(self, post):
        v = dict(self.v, test_scenario="retry", chunk_count=48)
        job = dict(jobKey="123", processDefinitionId=stub.PROCESS_ID,
                   type="generate_vectors", variables=v, retries=3, processInstanceKey="456")
        stub.handle(job)
        path, payload = post.call_args.args
        self.assertEqual(path, "jobs/123/failure")
        self.assertEqual(payload["retries"], 2)
        v.update(payload["variables"])
        job["retries"] = 2
        stub.handle(job)
        post.assert_called_with("jobs/123/completion", {"variables": {"vector_count": 48}})

    @patch("rag_stubs.post")
    def test_unrelated_job(self, post):
        with self.assertRaises(RuntimeError):
            stub.handle(dict(jobKey="123", processDefinitionId=stub.PROCESS_ID,
                             type="generate_vectors", variables={}))
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
