# Provider confirmation, plan approval and one revision

**Status: design approved by Michael on 11 December 2026 and implemented.** This document preserves the reviewed design. See the [implementation and run instructions](Lifecycle_Implementation.md) for the completed behavior and validation boundaries. Paper drafting remains deferred.

The endpoint remains **900 specified meals ready for pickup** within the production window. Pickup, transport, arrival and buyer handover are outside this increment. Camunda execution configuration is subsequent work; a descriptive BPMN model alone does not establish an execution.

## What this increment adds

The current example selects a candidate but deliberately leaves provider confirmation, reservation and approval unestablished. The proposed increment adds evidence for those separate decisions, creates a distinct approved plan only on acceptance, and shows a capacity change requiring a new candidate before approval. Historical offers, snapshots, assessments and plans remain intact.

The main demonstration would follow the revision path: Round 2 candidate → explicit provider rejection following a capacity reduction → Round 3 matching → confirmation and reservation evidence → accepted review → distinct approved plan. A separate positive test would show that the unchanged Round 2 candidate can also pass review when the required evidence is supplied. These are alternative fixture cases, not two simultaneous bookings for the same order.

All new entities use `https://in2use.com/process_model/` in the existing default graph. `ontologies/process_model_with_examples.rdf` remains the working ontology; the dated backup is not changed.

## Reuse before additions

The prefixes below identify exact existing IRIs:

- `pm:` = `https://in2use.com/process_model/`
- `pp:` = `http://purl.org/net/p-plan#`
- `prov:` = `http://www.w3.org/ns/prov#`
- `time:` = `http://www.w3.org/2006/time#`
- `xsd:` = `http://www.w3.org/2001/XMLSchema#`

| Existing term | Proposed use and boundary |
| --- | --- |
| `pm:Collaboration_Plan`, `pm:Task_Step`, `pm:Planned_Assignment` | Distinct candidate and approved specifications, with plan-specific steps and assignments. These are planned work, not operational activities. |
| `pm:Document_Version`, `pm:Document_Series` | Immutable candidate-description, provider-request, response, review-input and approved-description records. A record documents a plan; it is not automatically the plan itself. |
| `pm:Decision_Result` | Provider responses and the coordinator's plan review. A response record is explicitly both `Decision_Result` and `Document_Version`; no new response class is necessary. |
| `pm:has_outcome`, `pm:Approved`, `pm:Rejected`, `pm:Deferred` | Outcomes of the particular response or review decision. A provider's `Approved` means acceptance of its identified request; it does not approve the whole collaboration plan. No outcome is attached directly to a plan. |
| `pm:has_subject_version` | Decision → exact document version reviewed. For a provider response this is its assignment-request record; for plan approval it is the candidate-description record. |
| `pm:has_documented_specification` | Record → exact plan or assignment described. Provider request records identify the assignment, whose provider, offer and quantity are explicit. |
| `pm:has_document_series`, `pm:has_previous_version` | Series and revision links for document records and offer versions. These properties are not used directly to version plan objects. |
| `prov:wasRevisionOf`, `prov:wasDerivedFrom` | Plan-to-plan revision/derivation and evidence provenance. The approved plan is a distinct specification derived as a revision of the reviewed candidate; approval does not edit the candidate in place. |
| `pm:has_assigned_step`, `pm:has_assigned_agent`, `pm:has_assigned_role`, `pm:has_selected_offer`, `pm:has_quantity` | Existing assignment structure, including the exact offer version and number of meals to produce. |
| `pm:State_Description`, `pm:State_Test`, `pm:State_Evaluation` | Separate confirmation, reservation, approval and pickup-readiness conditions, procedures and assessment records. |
| `pm:has_evidence`, `pm:has_evaluated_entity`, `pm:has_applied_state_test`, `pm:has_evaluation_result` | Assessment → evidence, subject, test and result. Reuse `pm:Satisfied`, `pm:Unsatisfied`, `pm:Unknown` and `pm:Evaluation_Error` with their existing meanings. |
| `pm:Matching_Input_Snapshot`, `pm:Registry_Snapshot`, `pm:Capacity_Offer` | New immutable Round 3 matching inputs and the revised Rasoi offer; no change to earlier memberships or assessments. |
| `pm:Meal_Provider_Commitments_Confirmed` | Existing condition requiring both provider confirmation and reservation evidence. It remains a condition specification, not a claim that every candidate meets it. |

`has_subject_version` has range `Document_Version`; `has_previous_version` has both domain and range `Document_Version`. Using either directly on a `Collaboration_Plan` would infer document typing that the current distinction was introduced to avoid. Use the separate description record and the broader PROV revision relation instead.

Similarly, `has_evidence` is specifically an assessment relation. `has_assigned_agent` describes an assignment, and `has_responsible_agent` describes a goal's responsible agent. None is a suitable substitute for the issuer of an evidence record.

## Minimal proposed schema addition

These are primitive declarations, with no disjointness, cardinality or automatic satisfaction axioms. Application validation checks the required fields and their agreement.

| New term | Kind; parent or domain/range | Proposed definition |
| --- | --- | --- |
| `pm:Capacity_Reservation_Record` | Class; subclass of `pm:Document_Version` | An immutable record of an identified issuer's assertion that a stated quantity of capacity has been reserved for an exact planned assignment over an identified interval. It supplies evidence about a reservation; creating or storing the record does not itself reserve external capacity, prove authenticity, or establish that a reservation remains effective at a later time. |
| `pm:has_record_issuer` | Object property; domain `pm:Document_Version`, range `prov:Agent` | Identifies the agent presented as issuing the record and taking responsibility for its assertion or decision. The link does not authenticate the issuer or establish that the issuer has the authority required by an application policy. |
| `pm:has_reserved_interval` | Object property; domain `pm:Capacity_Reservation_Record`, range `time:ProperInterval` | Identifies the interval for which the record asserts that its stated capacity quantity is reserved for its documented assignment. This is the production-capacity interval, not the record's creation time or an automatic guarantee that the record remains current. |

A reservation record also uses existing `has_documented_specification` for its assignment, `has_quantity` for the reserved meal-equivalent capacity, `prov:generatedAtTime` for record creation, and `prov:wasDerivedFrom` for the candidate-description, request or supporting evidence. The assignment leads to its exact offer, provider, item specification and production quantity. No separate reserved-quantity property is required for this increment because a reservation record has one scoped quantity. A reservation record is not a `Decision_Result`; therefore it does not use `has_subject_version`, whose domain would infer that additional type.

Do not reuse `has_availability_interval` or `has_validity_interval` here: their existing domains are `Capacity_Offer` and `Credential_Record`, respectively. Also, `prov:wasAttributedTo` is currently declared as an annotation property in this ontology. The proposed issuer property provides an explicit object-property relation without silently changing that imported declaration.

## Reservation and evidence policy

**Reserve exactly the 900 assigned meals.** The 10% matching threshold remains a requirement for declared eligible capacity; its extra capacity is not reserved or guaranteed. This preserves the current matching policy and keeps production quantities and reservations straightforward.

| Candidate | Provider | Declared capacity | Production allocation | Proposed reserved capacity |
| --- | --- | ---: | ---: | ---: |
| Round 2 | Spice Garden | 350 | 300 | 300 |
| Round 2 | Udupi Kitchen | 400 | 343 | 343 |
| Round 2 | Rasoi Collective | 300 | 257 | 257 |
| **Round 2 total** | | **1,050** | **900** | **900** |
| Round 3 | Spice Garden | 350 | 315 | 315 |
| Round 3 | Udupi Kitchen | 400 | 360 | 360 |
| Round 3 | Rasoi Collective | 250 | 225 | 225 |
| **Round 3 total** | | **1,000** | **900** | **900** |

Round 2 therefore has 150 units of unreserved declared headroom; Round 3 has 100. Both meet the existing 990-capacity threshold. A later policy could require reserved contingency capacity, but that would be a separately reviewed extension.

The fixture must explicitly state that its providers, responses and reservation records are synthetic; identified provider issuers are accepted for this demonstration only; records apply at the specified review as-of time and production interval; and no outside capacity contention or intervening withdrawal is represented in that bounded case. This is an evidence acceptance assumption, not external authentication or a general reservation system.

An existing reservation record alone is insufficient to conclude that capacity is held now. The review must identify the exact record, assignment, issuer, quantity, interval and applicable as-of evidence. An obsolete, conflicting or withdrawn record must not be silently treated as an active reservation. The proposed revision occurs before reservation and final approval, so it does not need release, cancellation or replacement-booking behavior in this increment.

## Review contract and distinct approval version

1. Create a candidate-description `Document_Version` documenting the exact candidate plan. Create one provider-request `Document_Version` per assignment, documenting that assignment and derived from the candidate-description record. The request asks the named provider to accept the exact production allocation and reserve that same quantity for the production interval.
2. Record each provider response as `Decision_Result` plus `Document_Version`, with `has_subject_version` pointing to its exact request, `has_record_issuer` pointing to the assigned provider, and one explicit outcome. An absent response remains missing evidence; it is not an invented rejection.
3. Supply distinct `Capacity_Reservation_Record` evidence for the three accepted assignments. A positive response without reservation evidence is insufficient. For this fixture the reserved quantity must equal its production allocation and the reserved interval must cover the required production window.
4. Create a review-input `Document_Version` recording the exact candidate description, requests, responses, reservation records and evidence-policy record through an explicitly documented `prov:wasDerivedFrom` input contract. The evaluator reads this bounded membership, not every response or reservation in the database. Alternative fixture cases have distinct review-input identities even in the same default graph.
5. Assess confirmation and reservation conditions using `State_Evaluation` records. Require issuer/assignment/offer/quantity/interval agreement and the specified evidence policy. Missing evidence is `Unknown`; an applicable explicit rejection establishes `Unsatisfied`; malformed or unsupported technical input is an error. A wrong-issuer, stale or other-assignment record fails evidence applicability, but does not establish that the target provider rejected the request or lacks a reservation. Without applicable positive or negative evidence, the target condition remains `Unknown`. An insufficient reservation record fails the specified coverage test; it does not prove the absence of some other reservation outside the supplied evidence.
6. Record the coordinator's review as another `Decision_Result` plus `Document_Version`, with the exact candidate-description as its subject and the explicitly supplied reviewer as its issuer. Acceptance is an affirmative decision, not an inference from silence or from all providers agreeing.
7. Only an accepted review with all required positive assessments creates the distinct approved `Collaboration_Plan` and its approved-description record. The latter documents the approved plan and is derived from the acceptance decision. The approved plan uses `prov:wasRevisionOf` to identify the reviewed candidate. Copy its plan-specific steps and assignments under new identities with `prov:wasRevisionOf` links to their candidate counterparts. Validate a one-to-one mapping and unchanged provider, offer, role, item/process specification, quantity and production window. The original response and reservation evidence continues to identify the exact candidate assignment; the explicit mapping carries that evidence to the identical approved terms. Do not require fresh responses solely because approval minted new IRIs, and do not treat a revision with changed terms as an identical approval copy.

The fixture would introduce an explicitly fictional `pm:Meal_Order_Coordinator` as a `prov:Agent`, with its approval role stipulated in the evidence-policy record. This authority is a demonstration assumption, not a claim drawn from Nikolai's source or an inference from a BPMN pool. The chosen role has approval authority for this example; the schema does not impose that governance arrangement on every collaboration.

The earlier matching outcome stays `Proposed`. The accepted review has outcome `Approved`; these are separate decisions. A rejected or pending review creates no approved-plan object. Approval also does not issue cooking authorization or create cooking activities automatically.

## Concrete revision fixture

The existing Round 2 identities remain unchanged, including `Meal_Matching_Inputs_Round_2`, `Meal_Order_Candidate_Plan_Round_2`, all matching evaluations and `Rasoi_Collective_Offer_V1`.

- Rasoi's response rejects its original 257-meal request because its revised available capacity is 250. This is an explicit fixture response, not an inference that the organization is incapable in general.
- Add `Rasoi_Collective_Offer_V2`, with `has_previous_version Rasoi_Collective_Offer_V1`, the same offer series, provider, item/process specifications and availability interval, and `has_declared_capacity 250`.
- Add `Meal_Matching_Inputs_Round_3`, applicable at **2027-03-10 12:45 +05:30**, and a new `Meal_Registry_Snapshot_Round_3` at that same time. Keep the same positively listed providers and applicable credential records as explicit synthetic evidence. Include Rasoi V2 instead of V1; never include both versions for the same provider in one matching snapshot.
- Reuse `Meal_Order_Matching_Requirements_V1`, the 900-meal order line and the **15:00–18:00 +05:30** production window. Rerun matching to produce distinct Round 3 assessments, decision, candidate plan, steps and assignments. Link the new candidate to the old one with `prov:wasRevisionOf` while retaining its derivation from its own input snapshot.
- The resulting allocations are Spice Garden **315**, Udupi Kitchen **360**, and Rasoi Collective **225**. Every allocation changed, so request fresh responses and reservation records for all three; original responses cannot silently cover the revised quantities.
- After those exact requests are accepted, 900 capacity units have applicable reservation evidence, and the coordinator explicitly accepts the review, create the distinct approved Round 3 plan. Preserve the rejected Round 2 request and the earlier matching evidence as the explanation for the revision.

These numbers were checked by calling the existing `match()` implementation against an in-memory copy of the actual Round 2 ontology inputs with only the stated capacity, snapshot identity and registry/as-of changes. It returned `Proposed`, threshold **990**, selected capacity **1,000**, headroom **100**, and the allocations above. This check did not modify source files or AllegroGraph.

## Extending the trace to meals ready for pickup

Approval is a prerequisite, not the endpoint. The completed example should distinguish explicit cooking authorization, actual or clearly synthetic execution evidence, provider ready reports, and the final readiness assessment.

For a bounded synthetic trace, use the existing planned cooking and report-ready steps and introduce execution records only where the trace supplies starts/completions and their provenance. Mark the whole trace as fictional demonstration evidence; do not present it as real production. A provider ready report should identify its approved assignment, specified item, completed quantity and ready time. The final `State_Evaluation`, assessed at the deadline, checks that all three exact approved allocations are represented, quantities total 900 without double counting, and all required evidence establishes readiness by the agreed deadline. An applicable final shortfall or missed deadline makes aggregate readiness `Unsatisfied`, including when another report is missing. If no applicable failure is established, missing required evidence leaves aggregate readiness `Unknown`. An interim incomplete batch before the deadline does not by itself establish that the deadline will be missed.

No cooking `Activity` is created by matching, confirmation, reservation or approval. Likewise, meals ready for pickup do not imply that pickup or delivery occurred. Updating the BPMN views must preserve these distinct gates and the pre-approval revision branch.

## Checks required before calling the increment complete

| Case | Required result |
| --- | --- |
| All three exact requests accepted, reservations applicable, coordinator accepts | Distinct approved plan; original candidate and matching decision unchanged. |
| Missing provider response or reservation | `Unknown` assessment; no approved plan. |
| Applicable explicit rejection | `Unsatisfied` confirmation; no approval; preserve the response. |
| Wrong issuer, wrong assignment/version or stale evidence | Failed evidence applicability; target condition remains `Unknown` without other applicable evidence; no approval. |
| Insufficient reserved quantity or uncovered interval in the selected record | Failed coverage test; no approval; do not infer that no other reservation exists. |
| Coordinator rejects despite positive provider evidence | No approved plan; preserve the rejection decision. |
| Rasoi reduces 300 to 250 before approval | Preserve Round 2; reproduce Round 3 allocations 315/360/225 under fresh inputs. |
| Old confirmations supplied for changed Round 3 quantities | Reject their applicability; require exact new requests and responses. |
| A different fixture's evidence exists in the same graph | Exclude it unless explicitly included by the selected review-input record. |
| Approval is requested twice for an existing output identity | Refuse conflicting overwrite; keep immutable history and transactional persistence. |
| All three valid ready reports versus missing/short/late report | Establish readiness only in the complete passing case; preserve `Unknown` versus `Unsatisfied`. |
| RDF/XML, ontology reasoning, SWRL and BPMN checks | Preserve existing source structure and rules; validate new types/relations, connected query outputs and BPMN import. |

The native AllegroGraph path should use the same assessment logic as local tests. Reserve external capacity only if a real reservation-system integration is explicitly added later; writing these evidence records is not that integration.

## Existing implementation references

- [Implementation notes](Implementation_Notes.md): current results, evidence policy, immutable identities and unreserved headroom.
- [Graph output](../src/meal_order_matching/graph_io.py): `build_result_graph`, especially the candidate-only contract and plan/assignment construction.
- [Matching core](../src/meal_order_matching/core.py): exact capacity threshold, deterministic allocation and eligibility checks.
- [BPMN domain objects](../bpmn/domain_additions.ttl): existing approval, confirmation, authorization and ready-report conditions and planned steps.
- [Working ontology](../../ontologies/process_model_with_examples.rdf): existing definitions and declared property domains/ranges are authoritative.

**Approved design:** one class and two properties; separate records and plans; exactly 900 reserved capacity with unreserved headroom; a synthetic coordinator with scoped approval authority; revision before reservation/final approval; and a clearly labeled synthetic trace to meals ready for pickup. The implementation notes and validation reports record what has actually been completed.
