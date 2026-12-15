# Tests and verification

Run the local suite from the repository root:

```sh
python -m pip install -e "meal_order_matching[offline,test,agraph]"
python -m pytest meal_order_matching/tests
```

The native-client extra is needed for adapter contract tests using AllegroGraph RDF value objects. Those tests use controlled connections and do not contact a live server. Without the client extra, tests that explicitly require it may be skipped; a passing offline subset is not a claim of live AllegroGraph validation.

## Local test coverage

| Test area | What it checks |
|---|---|
| [test_matching.py](test_matching.py) | Both documented rounds; incompatible versus unknown evidence; exact capacity thresholds; provider limits; deterministic selection and integer allocation; time/freshness boundaries; invalid inputs; out-of-snapshot assignments; duplicate or overlapping provider capacity. |
| [test_graph_io.py](test_graph_io.py) | Reads the actual RDF/XML fixture; generates independent RDF result records; preserves input membership, IRIs, provenance and plan/assignment scope; checks CLI output and invalid-input behavior. |
| [test_adapter.py](test_adapter.py) | Uses native client query/result conversion with a controlled transport to check numeric timezone recovery, asserted default-graph reads, term preservation, subject caching, and equality of both complete input snapshots despite incorrect datetime offset text; checks coherent insertion/commit requests and refusal to overwrite existing result subjects. |
| [test_initialize_meal_demo.py](test_initialize_meal_demo.py) | Checks the configured target, refusal to load a nonempty repository, transactional RDF/XML import, rollback and error reporting with a simulated connection. |
| [test_timestamp_verification.py](test_timestamp_verification.py) | Checks coverage of the read-only timestamp verifier against the full RDF/XML parse and distinguishes equivalent timezone representations from changed instants. |
| [test_boundary_review.py](test_boundary_review.py) | Protects existing files, prepares output before database mutation, and reports uncertain or confirmed writes when subsequent operations fail. |
| [test_ontology.py](test_ontology.py) | Checks the new vocabulary, typed fixture values, explicit snapshot membership, evidence semantics, and local reference resolution. |
| BPMN checks | See the [BPMN README](../bpmn/README.md) for structural validation, explicit binding coverage, and its limits. |
| [test_presentation_queries.py](test_presentation_queries.py) | Retrieves the three reference Round 2 assignments and verifies that the Gruff CONSTRUCT view is a connected subgraph of asserted data without parallel links between the same pair of nodes. |
| [test_lifecycle.py](test_lifecycle.py) | Confirmation, reservation, separate approval and authorization, immutable approved mappings, stale/incorrect evidence, and synthetic readiness including missing, short, late and duplicate reports. |
| [test_lifecycle_io.py](test_lifecycle_io.py) | Scoped RDF loading, native-reader parity, synthetic record/Activity separation, CLI output and persistence failure boundaries. |
| Lifecycle ontology, generation and query tests | Protect the reviewed one-class/two-property schema, generated-block preservation, import additions that preserve old subjects, exact result queries and connected graph views. |
| [test_ui.py](test_ui.py) and [test_ui_graphtalker.py](test_ui_graphtalker.py) | Exercise the local replay, portable export and simulated GraphTalker requests. Check reader permissions, iteration limits, round selection, follow-ups, resets, expiry and handling of interrupted answers. |

The important result checks are:

- Round 1: 750 eligible capacity against a 990 threshold, with a deferred matching choice.
- Round 2: 1,050 eligible capacity and allocations of 300, 343, and 257, totaling 900.
- Exactly 990 satisfies the threshold; 989 does not.
- Missing registration or credential evidence remains `Unknown`.
- An expired credential record fails its own validity check without proving the provider has no other valid credential.
- Selected assignments refer to offers in the evaluated snapshot, the same providers as those offers, and Steps in the selected candidate plan.
- Historical input objects remain distinct from later offers and revisions.
- Matching does not create cooking or delivery execution records, reserve capacity, or assert provider confirmation.

Malformed mandatory inputs raise errors before selection. The CLI reports technical failure separately from a business outcome; it must not export a fabricated successful or deferred result for invalid inputs.

## Live AllegroGraph pilot and remaining checks

The user-operated Windows/AllegroGraph 9.1.0 pilot passed all 346 source timestamp assertions after the reader correction described in the [investigation](../docs/AllegroGraph_Timestamps.md). Both live matching rounds exactly match the reference business fields and all 67 assessments, and both CLI reports confirm successful persistence. See the [live check report](../../validation/meal_order_matching_live_checks.json). Separate database readback through the [pilot query](../../validation/meal_order_matching_live_results.rq) returned the expected four decision/assignment rows, confirmed by the user-supplied WebView screenshot. No server is directly available in this development environment.

The broader live integration coverage includes the following. Connectivity, both matching outcomes, source timestamp reading, normal CLI commit paths, and decision/assignment retrieval were exercised by the pilot; the remaining checks are not established by those successful reports. Use an explicitly configured disposable repository for failure-injection checks, retaining the same namespace and default graph.

The lifecycle increment also passed a user-operated AllegroGraph 9.1.0 run on 11 December 2026. Its complete CLI result, including all 42 review/readiness assessments, matches the reference after normalizing run identities and calculation metadata; the command reported successful persistence. The [exact-run query](../../validation/meal_order_lifecycle_live_results.rq) returned the expected four rows in Gruff, confirming review outcomes, approved allocations, ready quantities, authorization and readiness. See the [lifecycle live report](../../validation/meal_order_lifecycle_live_checks.json). This readback covers those selected records rather than every generated assertion. The [lifecycle instructions](../docs/Lifecycle_Implementation.md) describe adding its new resources without replacing the earlier example or live results.

1. The native client connects to the intended existing repository with the installed server/client versions.
2. Reading both snapshots produces the documented capacity and allocation results.
3. Read-only CLI use adds no result triples to the server.
4. `--persist` writes the complete new round, and the [inspection queries](../queries/README.md) can retrieve its inputs, assessments, decisions and assignments.
5. A deliberately failed write rolls back rather than leaving a partial result.
6. Reusing an existing output identity is rejected without changing that result. New unique run identities preserve prior history.
7. Datatypes, language tags, timestamps and default-graph placement survive the round trip.

The current unused-name check protects ordinary sequential use. It is not a distributed lock for concurrent submissions with the same run name. Concurrent execution and external capacity reservation require additional design.

Ontology changes also need the repository's applicable preservation, parsing and reasoning checks. Query parsing or RDFLib loading alone does not establish OWL consistency or preservation of tool-specific RDF/XML behavior. See the [implementation notes](../docs/Implementation_Notes.md) for the scope of this increment.

Check the generated reference records and report separately with `python meal_order_matching/tools/materialize_demo.py --check`. The command compares a fresh result/BPMN block with the canonical RDF/XML without rewriting it.
