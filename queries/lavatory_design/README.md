# Lavatory design walkthrough queries

These queries connect the five collaboration-design operators to a synthetic design session and then to the existing lavatory operational evidence. Load the full updated `ontologies/process_model_with_examples.rdf`, or import `ontologies/additions/lavatory_design_example.ttl` into the prior ontology. Importing the addition alone omits required existing goals, agents, assignments and operational evidence.

All examples use the default graph and the existing `https://in2use.com/process_model/` namespace. The dates and completed design session are synthetic. Supplier selection is a recorded manual choice; no capability-matching algorithm or live process execution is claimed.

| Query | Question | Expected asserted-graph result |
|---|---|---|
| [01_design_execution.rq](01_design_execution.rq) | Which design steps occurred, and what did they produce? | Six rows: five Activities; T5 produced a specification version and a deferral decision. All finish in February 2027, before the existing March operations. |
| [02_process_selection.rq](02_process_selection.rq) | Which supplier and process were selected, for which goal, and what supplier-selection rationale was recorded? | One row: `Lavatory_Frame_Manufactured`, `Exec_Co`, `Exec_Co_Process_2`, the selection record, the consulted requirements/profile, and a manual rationale. |
| [03_process_2_graph.rq](03_process_2_graph.rq) | What is the reusable Process 2 decomposition? | Eighteen triples: the process, four steps, three explicit transition objects, and their labels/links. No execution Activities are created for these four steps. |
| [04_deferral_history.rq](04_deferral_history.rq) | When was the deferred frame-delivery choice resolved? | Three rows, detailed below. |
| [05_design_evidence_graph.rq](05_design_evidence_graph.rq) | How do methodology, project design, Activities and versioned records connect? | Eighty-one asserted triples. The graph queries return actual predicates, rather than invented shortcuts through property paths. |

The history query uses three cutoffs:

| As of | Recorded history |
|---|---|
| 2027-02-24 12:00 UTC | Deferral recorded; no qualifying resolution recorded by the cutoff. |
| 2027-03-03 09:00 UTC | Deferral recorded; no qualifying resolution recorded by the cutoff. |
| 2027-03-03 10:00 UTC | Resolution recorded: existing `Lavatory_Frame_Transfer_Decision_01`, produced by existing `Lavatory_Coordinate_Frame_Transfer_Execution`. |

The earlier decision keeps its `Deferred` outcome. The later `Approved` decision is a separate entity, linked by `has_resolving_decision`. The query checks its generation time, producing Activity, completion time and subject proposal. A resolution link alone must not make earlier answers appear resolved. No recorded resolution is a statement about the available evidence, not proof that an unrecorded decision never occurred. An approved transfer decision also does not establish physical receipt or assembly readiness; the existing operational state tests handle those questions.

Query 03 deliberately displays explicit transition objects because materialized planned precedence can include transitive relations. Counts above describe the asserted baseline plus this addition; other materialized predicates can expand a graph view, particularly query 05.

Run the bounded semantic validation with RDFLib installed:

```sh
python validation/validate_lavatory_design.py path/to/prior_ontology.rdf ontologies/additions/lavatory_design_example.ttl
```

An optional `--combined ontologies/process_model_with_examples.rdf` checks that named baseline/addition assertions survive integration. This validator checks the queries, provenance times, project-variable correspondence, domain/range usage, explicit distinctness, preserved operational records, and negative history probes. It does not run SWRL or replace the full ontology consistency check.

## Graphs from Queries
### Query 1 Design Execution

<img width="1900" height="601" alt="image" src="https://github.com/user-attachments/assets/b8514529-93f2-4ac0-bd7b-2a8189061e55" />

### Query 2 Process Selection

<img width="698" height="749" alt="image" src="https://github.com/user-attachments/assets/24067bce-115f-4e9e-b778-9f76667567aa" />

### Query 3 Process 2 Graph

<img width="1094" height="631" alt="image" src="https://github.com/user-attachments/assets/8ac9cf78-4d8f-4c28-b9b2-49e245b16a4b" />

### Query 4 Deferral History

<img width="882" height="707" alt="image" src="https://github.com/user-attachments/assets/786ddaac-5ef8-4a68-9d4b-7603c500be51" />

### Query 5 Design Evidence Graph

<img width="1884" height="866" alt="image" src="https://github.com/user-attachments/assets/d58ef6e5-3490-4a18-aa98-43be728ac223" />



