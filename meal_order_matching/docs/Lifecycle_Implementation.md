# Confirmation, approval, revision and pickup readiness

The meal example now includes the agreed pre-approval revision and an explicitly synthetic trace through **900 meals ready for pickup**. It keeps matching, provider acceptance, reservation evidence, coordinator approval, authorization and execution evidence separate. The original two matching rounds remain intact.

## What the demonstration shows

| Stage | Recorded result |
| --- | --- |
| Round 1 matching | `Deferred`: eligible capacity 750 is below the 990 threshold. |
| Round 2 matching | `Proposed`: allocations Spice Garden 300, Udupi Kitchen 343, Rasoi Collective 257. This historical decision is unchanged. |
| Round 2 review | `Rejected`: Rasoi explicitly rejects its 257-meal request after reducing its offer to 250. No approved Round 2 plan or reservation is created in this trace. |
| Round 3 matching | A new offer version, registry snapshot and matching snapshot produce a new candidate: **315 / 360 / 225**. Eligible capacity is 1,000. |
| Round 3 provider evidence | All three exact requests are accepted, with separate reservation records totaling **900**. The remaining 100 units of declared capacity are unreserved. |
| Round 3 review | Explicit coordinator acceptance and passing evidence checks produce a **distinct approved Plan**, with new Steps and assignments linked to their unchanged candidate counterparts. |
| Authorization | A separate fictional authorization record applies to that approved Plan. Approval alone does not authorize or start cooking. |
| Synthetic completion | Three depicted cooking executions and ready reports supply exactly 900 specified meals before 18:00. The aggregate readiness assessment is `Satisfied`. |

All scenario events are on **10 March 2027, UTC+05:30**. The Round 3 matching snapshot is at 12:45; review is at 12:50; authorization is at 13:00. All three depicted cooking executions start at 15:00. Spice Garden is ready at 17:50, Udupi at 17:52 and Rasoi at 17:54. The final readiness check uses an as-of time of 18:00. Actual calculation timestamps are recorded separately.

The source's original two rounds supply the starting example. The capacity reduction, evidence records, approval authority and fictional completion trace are explicit implementation extensions. They are not observations of real kitchens, external bookings or executed Camunda workflows. Delivery, physical pickup and buyer handover remain outside scope.

## Ontology and history

The approved addition is one primitive class, `Capacity_Reservation_Record`, and two object properties, `has_record_issuer` and `has_reserved_interval`. It reuses the existing decision, document, plan, assignment, state-test and evaluation vocabulary. See the [approved design](Confirmation_Approval_Revision_Proposal.md) and [fixture contract](../lifecycle/README.md) for definitions and exact membership rules.

Provider responses apply to individual assignment requests; their `Approved` outcomes do not approve the whole collaboration. The coordinator decision and the evaluator's checks are separately represented. Candidate and approved plans have separate identities. Their assignments are mapped one-to-one with unchanged provider, offer, role, specification, quantity and production interval.

Execution evidence records are `Document_Version` objects. Separate `Step_Execution` objects depict the fictional occurrences and carry start/end times. Assessments cite the records; they do not misclassify Activities as documentary evidence. Generated decisions, plans, evaluations, execution records and Activities are explicitly marked as synthetic.

Missing or inapplicable evidence leaves the relevant condition `Unknown`. Applicable explicit refusals and demonstrated failures remain distinct. A stale or wrong-issuer record does not prove that the provider rejected the request. An applicable final shortfall or missed deadline prevents a successful readiness result even when another report is missing.

All resources use `https://in2use.com/process_model/` in the existing default graph. The working RDF/XML contains the stable inputs and reference results. The dated backup and earlier matching records are preserved.

## Run locally

Use the existing project environment, with the optional offline dependency installed. From the repository root:

```sh
python -m meal_order_matching.lifecycle_demo --ontology ontologies/process_model_with_examples.rdf --output meal_order_matching/output/lifecycle_run_1.ttl
```

The command prints the two review outcomes, approved assignments, authorization and readiness results, and exports new run-specific RDF records. Use a fresh output filename for each run. `--run-name` and `--evaluated-at` support controlled reproduction; existing output files are never replaced.

The [reference generator](../tools/materialize_lifecycle_demo.py) runs the existing matcher to build Round 3 and then generates the lifecycle reference. The runtime CLI checks the already-loaded candidates against the matcher before evaluating the scoped review evidence. It does not listen for provider events or automatically acquire new offers. Inputs and event handling remain explicit in this bounded example.

## Use the existing AllegroGraph repository

The native AllegroGraph client remains the runtime interface. The new lifecycle code needs the new input and reference resources in the database before it can run.

For a repository containing the earlier meal example, import [lifecycle_additions.nt](../lifecycle/lifecycle_additions.nt) into its **default graph** using WebView's data import. This file contains only newly introduced named resources and leaves earlier subjects and live results unchanged. It is generated from the reviewed Git baseline and tested by running the full trace against that baseline plus the addition. It does not refresh the two older BPMN source-digest metadata values; the working RDF/XML contains those updated digests.

For a fresh repository, load the complete working RDF/XML instead. After loading the source or addition, use the existing environment variables and run:

```sh
python -m meal_order_matching.lifecycle_demo --agraph --output meal_order_matching/output/lifecycle_agraph_1.ttl
```

Add `--persist` to write that new synthetic run to the database. Without it, the command reads the repository and exports a local result only. Persistence reuses the existing transaction and identity-collision checks; it does not overwrite earlier results or perform any external reservation. The local output file is prepared before database writes. Inspect the reported persistence status before retrying a failed write.

The new lifecycle passed a user-operated run on Michael's Windows/AllegroGraph 9.1.0 environment on **11 December 2026**. After importing 2,759 lifecycle assertions, the native-client command produced the expected Round 2 rejection, Round 3 approval, 315/360/225 allocations and 900-meal synthetic readiness. The complete CLI result, including all 42 assessments, matches the reference after normalizing run identities and calculation metadata. The CLI reported successful persistence. A separate Gruff query retrieved four expected rows for the exact live run: the rejected Round 2 review and three approved Round 3 allocations with equal ready quantities, approved authorization and satisfied readiness.

See the [live check report](../../validation/meal_order_lifecycle_live_checks.json), [exact-run readback query](../../validation/meal_order_lifecycle_live_results.rq), and [exact-run connected graph query](../../validation/meal_order_lifecycle_live_connected_graph.rq). The connected graph query has local topology checks; its live layout has not been reviewed. The readback confirms the selected decision, assignment, ready-report, authorization and readiness values; it does not constitute an exhaustive database export comparison. Live failure-injection, rollback and concurrent-write testing remain outside this pilot.

## Inspect and reproduce

- [Lifecycle BPMN](../bpmn/Meal_Order_Lifecycle.bpmn), with [PNG](../bpmn/previews/Meal_Order_Lifecycle.png) and [SVG](../bpmn/previews/Meal_Order_Lifecycle.svg) previews.
- [Lifecycle result report](Lifecycle_Results.json), including every recorded assessment.
- [Query 06](../queries/06_lifecycle_trace.rq): 16 rows covering matching, responses, reservations, decisions, approval, authorization and readiness.
- [Query 07](../queries/07_revised_approved_connected_graph.rq): a connected Gruff view with 64 asserted triples, 41 nodes and no parallel links between the same pair.
- [Reasoning report](../../validation/meal_order_lifecycle_reasoning.json) and [increment checks](../../validation/meal_order_lifecycle_checks.json).

The inspection queries select the stable `Lifecycle_Reference` results. Their [instructions](../queries/README.md) explain substituting the identity of a live run.

Contributors can reproduce the generated blocks without rewriting unrelated RDF/XML:

```sh
python meal_order_matching/tools/materialize_lifecycle_inputs.py --check
python meal_order_matching/tools/materialize_demo.py --check
python meal_order_matching/tools/materialize_lifecycle_demo.py --check
python meal_order_matching/tools/export_lifecycle_increment.py --check
python -m pytest meal_order_matching/tests
```

The three descriptive BPMN files have schema, binding and bpmn-js import/visual checks. With the lifecycle pilot and selected-record readback complete, the scoped example is ready to support paper-section drafting. Native Camunda Implement configuration, simulation and engine testing remain the subsequent learning exercise.
