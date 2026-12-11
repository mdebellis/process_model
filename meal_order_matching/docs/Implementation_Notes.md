# Example 2 implementation notes

This increment implements the meal-order matching example using the shared process ontology and ordinary Python matching functions, with native AllegroGraph access separated from the algorithm. The [original proposal](Example_2_Ontology_Proposal.md) remains the historical design draft. Run commands are in the [main README](../README.md).

These notes describe the original matching increment. The subsequent [lifecycle implementation](Lifecycle_Implementation.md) adds confirmations, reservation evidence, distinct plan approval, the Round 3 capacity revision and an explicitly synthetic completion trace. The original two matching rounds and their live-pilot evidence remain unchanged.

## Implemented scope

The example has one order line for 900 meals, one required meal specification, one required cook-batch process specification, a required kitchen window, a 10 percent capacity buffer, and a limit of three providers. Each input snapshot includes at most one offer per provider. The matching procedure consumes the graph's requirements; these quantities and limits are not hidden as algorithm constants.

The authoritative file is [ontologies/process_model_with_examples.rdf](../../ontologies/process_model_with_examples.rdf). The addition uses six primitive classes, nineteen properties, controlled individuals, immutable demonstration inputs, and reference result records. Local terms and individuals use `https://in2use.com/process_model/`; all assertions remain in the existing default graph. Existing RDF/XML and SWRL structures are preserved by focused integration rather than whole-file reserialization.

The new classes are `Capacity_Offer`, `Matching_Requirements`, `Matching_Input_Snapshot`, `Credential_Record`, `Credential_Type`, and `Registry_Snapshot`. Existing orders, item specifications, task Steps, planned assignments, state tests, state evaluations, document versions, and decision results are reused.

## Completed validation

The complete local suite passed **95 tests**. The [check report](../../validation/meal_order_matching_checks.json) records the input/output, adapter-contract, ontology, BPMN, and preservation checks. Both BPMN files pass the official XML schema and import through bpmn-moddle 10.4.0 with zero warnings; this is not a visual review in a modeler.

The [reasoning report](../../validation/meal_order_matching_reasoning.json) records a consistent complete ontology under Pellet 2.3.1 / OWLAPI 3.4.3, with no unsatisfiable named classes, new identity merges, or specification/execution overlap. All ten pre-existing SWRL rules are unchanged and parse successfully. The pre-existing RDF/XML bytes are preserved, and the full graph is isomorphic to the baseline plus the intended additions. These checks do not substitute for live AllegroGraph or Protégé validation, and no inferred-axiom export was generated.

## Demonstration data

The synthetic production interval is **10 March 2027, 15:00–18:00 UTC+05:30**. The two matching snapshots have as-of times 12:00 and 12:30, each with its own registry snapshot. These dates are added demonstration assumptions. Registration and credentials are illustrative records, not live service responses or verification of real businesses.

| Provider | Offer | Declared capacity | Supplied evidence and compatibility |
|---|---|---:|---|
| Spice Garden | `Spice_Garden_Offer_V1` | 350 | Compatible specification/window and acceptable supplied registry/credential evidence. |
| Trattoria | `Trattoria_Offer_V1` | 300 | `Pasta_V2` conflicts with the required `Standard_Vegetarian_Thali_V1`. |
| Udupi Kitchen | `Udupi_Kitchen_Offer_V1` | 400 | Compatible specification/window and acceptable supplied registry/credential evidence. |
| Cloud Kitchen | `Cloud_Kitchen_Offer_V1` | 600 | Required credential evidence is missing. |
| Ghost Kitchen | `Ghost_Kitchen_Offer_V1` | 900 | Positive registry and required credential evidence are missing. |
| Rasoi Collective | `Rasoi_Collective_Offer_V1` | 300 | Eligible offer supplied in Round 2 only. |

`Meal_Matching_Inputs_Round_1` includes the first five offers. Its eligible capacity is 750, below the 990 threshold, so the matching decision is `Deferred`.

`Meal_Matching_Inputs_Round_2` includes Rasoi's offer as well. Eligible capacity becomes 1,050, and the selected allocations are Spice Garden 300, Udupi Kitchen 343, and Rasoi Collective 257. The outcome is `Proposed`. All meals use the same required specification. The 150 unallocated portions are declared capacity headroom, not a reservation or production order.

The original document alternates between pickup and arrival deadlines. This implementation claims capacity matching for meals ready for pickup. Transport routes, arrival synchronization, physical handover, provider commitments and resource reservations require additional modeling and are not established by this result.

## Evidence interpretation

The registry snapshots have partial-world scope. A listed provider satisfies the stipulated active-registration criterion at the applicable as-of time. An absent provider is `Unknown`, not nonexistent. The current fixture uses registry evidence at the matching as-of time; use of older evidence requires an explicit freshness policy.

Credential records identify the holder, credential type and stated validity interval. The fixture's source-acceptance and revocation assumptions are explicit application policy. An applicable accepted record can satisfy the credential requirement. An expired record fails its own validity check, but does not prove that the provider lacks another valid credential. With insufficient coverage, the provider-level result remains `Unknown`.

The source prototype comments that Cloud Kitchen's licence has lapsed, but its data only supply an empty credential set. The fixture retains the evidence actually supplied: Cloud Kitchen is unverified for the required credential. A separately identified expired-record test checks that distinction without inventing expiry evidence for the source example.

Known specification or interval incompatibility can be `Unsatisfied`. Missing evidence remains `Unknown`. Malformed required inputs and unsupported structural conditions raise validation errors before coalition selection; they do not become false business conclusions or fabricated deferrals. A technical failure must be reported as an error, not as evidence that a provider cannot do the work.

## Deterministic selection

For a requested quantity `q` and buffer fraction `b`, required aggregate capacity is `ceil(q * (1 + b))`, computed with exact decimal arithmetic. A capacity of exactly 990 passes the 900-meal example; a binary floating-point artifact must not raise the effective threshold.

The matcher considers only eligible offers from the chosen input snapshot. It prefers the fewest distinct providers, then the lowest total capacity meeting the threshold, then a deterministic offer-IRI ordering. Quantities are allocated proportionally using integer floors and the largest fractional remainders, with a deterministic tie-break. The resulting allocations must be positive, total the order quantity, and remain within the selected offers' capacities.

The first fixture permits one active offer per provider. Multiple versions or overlapping offers from the same provider are not silently summed. A general capacity-pooling or reservation model is subsequent work.

This is a small exhaustive coalition search with a bounded provider count. It demonstrates the specified matching policy; it does not establish cost optimality, scalable scheduling across a market, or general process synthesis.

## Inputs, outputs and identities

A `Matching_Input_Snapshot` names the exact requirements, offers, registry snapshot and credential records considered. Referenced order lines, specifications, intervals and their endpoints are immutable input objects. Changes receive new identities or versions. Reading all currently stored offers without snapshot membership would invalidate the historical demonstration.

Result records include:

- `State_Evaluation` objects with the checked entity, applied test, result, explanation, evidence, evaluator identifier and evaluation time.
- A `Decision_Result` derived from the exact input snapshot and its assessments.
- For a successful match, a candidate `Collaboration_Plan`, plan-specific cooking `Task_Step` objects, and `Planned_Assignment` objects linking their provider, Step, selected offer and allocated quantity.

Decision identities follow `Meal_Matching_Decision_<run_name>`; candidate-plan identities follow `Meal_Order_Candidate_Plan_<run_name>`. The checked-in reference rounds use distinct run names. The CLI generates a unique run identity by default; an explicit `--run-name` is appropriate when a caller deliberately manages that identity. Reusing an identity must not overwrite a different historical result.

An assignment must use an offer included in the assessed input snapshot. Its assigned agent must equal the offer's provider, and its Step must belong to the candidate plan under assessment. Quantities are aggregated only for that plan's assignments.

The decision report documents the plan and assignments through `has_documented_specification`; assessments use `has_evidence`. The latter is not attached directly to offers, because its declared domain is `State_Evaluation`. Existing PROV derivation records connect decisions and assessments to their exact inputs.

The input as-of time, assessment time and artifact-generation time have different meanings. The input date is part of a synthetic scenario; the matcher can assess that scenario at the actual current time. `--evaluated-at` supports an explicitly controlled reproduction without changing the input's as-of time.

The [reference report](Example_2_Results.json) stores the assessment timestamp used to generate the stable example output. With the offline and test dependencies installed, `python meal_order_matching/tools/materialize_demo.py --check` reproduces the report and the marked result/BPMN block without writing changes. Running that contributor utility without `--check` regenerates those outputs, preserving the remaining source bytes. Supporting BPMN RDF fragments are generation inputs; the canonical RDF/XML remains the authoritative ontology.

A matching computation can be recorded as an Activity if its provenance is required. That does not create cooking or delivery Activities. `Proposed` is distinct from `Approved`, provider confirmation and execution.

## AllegroGraph and local execution

The matcher consumes typed Python objects. The native AllegroGraph adapter and the offline RDF reader produce those objects; the matching algorithm is shared. RDFLib provides local RDF access and output inspection, while the primary runtime database interface is the AllegroGraph Python client.

The CLI exports generated results in N-Triples syntax (also valid Turtle) and prints a JSON summary. It does not rewrite the authoritative RDF/XML. AllegroGraph mode is read-only unless `--persist` is supplied. Persistence targets the existing default graph and groups a round's records coherently; it does not clear the repository, import the ontology automatically, or reserve any external capacity.

The CLI exclusively creates a new output file before attempting persistence. Existing paths are rejected. Error reports retain the prepared file's path and distinguish an unattempted write, an unconfirmed commit and a confirmed commit. Inspect that state before retrying a failed database operation; a failed connection cleanup does not undo a confirmed commit.

Local tests of an adapter with a controlled connection establish its request and serialization contract. The user-operated Windows/AllegroGraph 9.1.0 pilot separately confirmed connectivity and successful CLI commits. It initially exposed a discrepancy in returned timezone text. The adapter now obtains numeric timezone values through a prepared native-client query and uses them to reconstruct xsd:dateTime offsets, with an explicit unnamed-graph dataset and inferred triples disabled. The corrected live reader passed all 346 source timestamp checks. Both subsequent matching reports exactly match the reference business fields, allocations and all 67 assessments, including explanations and evidence IRIs. A separate WebView query retrieved the expected four decision/assignment rows for those exact run identities. Failure/rollback and concurrent-write behavior were not exercised by this pilot. See the [live check report](../../validation/meal_order_matching_live_checks.json), [timestamp investigation](AllegroGraph_Timestamps.md), and remaining integration checks in [tests/](../tests/README.md).

The [inspection queries](../queries/README.md) retrieve exact snapshot members, recorded assessment evidence, and candidate allocations. Exported local results become visible to those repository queries only after import or explicit persistence. The stable reference records in the working ontology can be inspected after the updated ontology is loaded.

## BPMN and converter roadmap

Two descriptive BPMN views accompany the example: the matching/design process and the candidate kitchen collaboration. Their [README and binding information](../bpmn/README.md) state the exact coverage. Diagram bindings use explicit IRIs and element IDs; matching labels alone is not a semantic mapping.

These diagrams are specifications. They do not prove that a workflow is executable in Camunda, that kitchens have accepted assignments, or that the full process method has been converted automatically.

After this example is implemented and inspected, develop deterministic BPMN import/export in bounded increments. Start with constructs actually used by the examples, document their mappings, and add support when a concrete new case requires it. Validate preservation of identities, task and plan references, connections, conditions and relevant data associations before expanding coverage. Unsupported constructs should be reported rather than silently treated as supported.

The converter work precedes GUI development. A web interface can later call the same application functions and display their results; no GUI is part of this increment.
