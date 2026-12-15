# Inspection queries

These SPARQL queries inspect the example in the existing default graph. Load the updated working ontology before running them in AllegroGraph or another compatible query environment. The ontology includes stable example inputs and reference results; newly exported result files become visible to repository queries only after import or explicit CLI persistence.

| Query | Purpose |
|---|---|
| [01_inputs.rq](01_inputs.rq) | Show the exact offer members of each input snapshot, their capacities/specifications/windows, and graph-supplied requirements. |
| [02_assessments_and_evidence.rq](02_assessments_and_evidence.rq) | Show the assessments used by a decision, applied tests, result categories, explanations and evidence. An assessment with several evidence objects has several rows. |
| [03_decisions_and_allocations.rq](03_decisions_and_allocations.rq) | Show deferred or proposed decisions and any candidate-plan assignments. The deferred first round remains visible with allocation columns unbound. |
| [04_round_2_requirements_and_satisfiers.rq](04_round_2_requirements_and_satisfiers.rq) | Show the complete Round 2 requirement-to-assignment path as three table rows, including the decision, input snapshot, plan, providers, selected offers, and quantities. |
| [05_round_2_connected_graph.rq](05_round_2_connected_graph.rq) | Construct one connected Round 2 view for Gruff using asserted links, with no parallel predicates between the same pair of displayed nodes. |
| [06_lifecycle_trace.rq](06_lifecycle_trace.rq) | Follow the synthetic revision through matching, provider responses, reservation evidence, review, a distinct approved plan, cooking authorization and pickup readiness. |
| [07_revised_approved_connected_graph.rq](07_revised_approved_connected_graph.rq) | Connect the revised Round 3 requirements and matching inputs to the candidate, exact provider evidence, review decision, approved plan and allocations. |
| [08_context_graph.rq](08_context_graph.rq) | Follow the decisions from the initial shortfall through rejection, revision, approval and synthetic pickup readiness in one cumulative Gruff view. |

The [demo](../docs/Interactive_Demo.md) uses query 08 for **Context Graph**. It copies a standalone query with the first one, two or three reference decisions in `VALUES ?decision`. The file as written includes all three. To run an earlier view by hand, remove later decisions from that block. Use the asserted default graph with the complete reference example. Each view is connected and preserves every triple of the preceding view.

| Through | Triples | What the view adds |
|---|---:|---|
| Round 1 | 16 | Order, buffer, deferred decision, unsuccessful coalition check and the two offers counted toward capacity. |
| Round 2 | 38 | Rasoi’s offer, three proposed allocations, Rasoi’s refusal and the coordinator’s rejection. |
| Round 3 | 72 | Revised offer and assignments, approval, separate approved plan, cooking authorization, kitchen reports and readiness result. |

These views select existing links for readability. Query 01 shows all candidate offers, including those that could not count. Queries 06 and 07 provide more detail on confirmations and reservations.

Queries 01–03 contain a `VALUES ?snapshot` block for the two example inputs. Edit that block to inspect one snapshot or another explicitly identified input set. Multiple runs over the same snapshot can produce separate decisions; retain the decision identifier when comparing their results.

Queries 04–05 instead select `Meal_Matching_Decision_Round_2`, the stable reference result materialized in the working ontology. They do not select the timestamped decisions created by live CLI runs. To inspect a live result, replace the decision IRI in the `VALUES ?decision` block with that run's decision IRI.

For the Gruff view, run query 05 as a `CONSTRUCT` and display its result as a graph. The view includes the input snapshot, decision, candidate plan, assignments, requirements, order line, providers, and selected offers, plus quantities and the shared item/process specifications. It deliberately omits additional evidence, type, and provenance links to keep the display readable; the complete assertions remain in the repository. `CONSTRUCT` returns a graph without modifying the repository. The reference result has 35 triples and 24 nodes in one connected component, with no parallel links between any pair of nodes.

Queries 06–07 inspect the canonical synthetic lifecycle fixture whose output IRIs end in `Lifecycle_Reference`. Load that fixture before running them; the original two matching rounds alone do not contain the required approval and readiness records. Replace the exact IRIs in their `VALUES` blocks to inspect another lifecycle run. Query 06 returns 16 rows for the reference fixture, with one row per displayed record; blank cells indicate a column that does not apply to that record type. It distinguishes the coordinator's explicit decision from the software's review evaluation. `provider` identifies the assigned kitchen and `issuer` identifies the record's stated issuer. Its reservation rows are evidence records, not proof that this demonstration booked real kitchen capacity.

Query 07 is the larger Gruff view for the revised approved plan. Provider responses and reservation records still identify the reviewed candidate assignments. Each approved assignment links back to its corresponding candidate assignment with `prov:wasRevisionOf`; the approval code checks that their terms agree. The query includes these mappings, rather than suggesting that old evidence automatically covers changed allocation quantities. It displays selected asserted links and omits the individual assessment records for readability. The reference view has 64 triples and 41 nodes in one connected component, with no parallel predicates between the same displayed node pair.

The input query inspects all supplied offers, including unsuitable and unverified ones. The assessment query explains their eligibility. Missing evidence remains `Unknown` in the recorded assessments; it must not be interpreted as proof that the provider does not exist.

The allocation query restricts assignments to a plan documented by the selected decision, verifies the Step's plan membership, and joins the selected offer to the same provider. It does not aggregate every assignment or future offer in the shared graph.

These are inspection queries, not the coalition-selection algorithm. They support SPARQL/GraphTalker demonstrations after the data have been loaded. No query invokes a provider, reserves capacity, or starts an operation.

See the [main README](../README.md) for two-round expectations and the [implementation notes](../docs/Implementation_Notes.md) for provenance and scope.
