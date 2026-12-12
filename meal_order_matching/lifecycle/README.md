# Meal lifecycle source fixtures

This directory extends the matched meal candidate through provider confirmation, reservation evidence, explicit review, a distinct approved specification, and a bounded synthetic trace ending at **900 specified meals ready for pickup**. The working ontology remains [`ontologies/process_model_with_examples.rdf`](../../ontologies/process_model_with_examples.rdf); these Turtle files are generation inputs for its separately marked lifecycle block.

[`schema_and_inputs.ttl`](schema_and_inputs.ttl) contains the agreed one-class/two-property extension, a fresh Round 3 matching snapshot, exact review inputs, assessment-test declarations and explicit fictional execution templates. It does not itself create an approved plan or assert any cooking `Activity`. The existing Round 2 matching inputs, assessments, candidate and `Proposed` decision remain unchanged.

For an existing AllegroGraph repository, [lifecycle_additions.nt](lifecycle_additions.nt) packages the 2,759 new assertions on 257 new named subjects, including the stable reference results. It contains no writes to earlier subjects. See the [run and import instructions](../docs/Lifecycle_Implementation.md); `tools/export_lifecycle_increment.py --check` verifies the package against the working ontology and reviewed Git baseline.

## Scenario and quantities

| Point in the scenario | Spice Garden | Udupi Kitchen | Rasoi Collective | Outcome |
| --- | ---: | ---: | ---: | --- |
| Round 2 declared capacity | 350 | 400 | 300 | 1,050 capacity meets the 990 matching threshold. |
| Round 2 candidate allocation | 300 | 343 | 257 | Rasoi explicitly rejects its request after reducing its offer to 250. No reservation or final approval is supplied for this case. |
| Round 3 declared capacity | 350 | 400 | 250 | Fresh inputs at 12:45 +05:30 give 1,000 capacity. |
| Round 3 candidate allocation | 315 | 360 | 225 | All three exact requests are accepted. |
| Round 3 reservation evidence | 315 | 360 | 225 | Exactly 900 capacity units are reserved in the fictional evidence; the remaining 100 are unreserved declared headroom. |

Every scenario time is on **2027-03-10**. The production window is **15:00–18:00 +05:30**. The revision occurs before final approval and reservation, so this increment does not model releasing or replacing an existing booking. The unchanged Round 2 happy path can be exercised separately as a test with its own exact responses, reservations and review membership; it is not a second simultaneous booking in the main trace.

## Schema addition

All terms and examples use `https://in2use.com/process_model/` in the default graph.

| New term | Declaration |
| --- | --- |
| `Capacity_Reservation_Record` | Primitive subclass of `Document_Version`; an issuer's recorded assertion about an exact assignment, reserved quantity and interval. Record creation does not perform a booking or prove that a hold remains effective later. |
| `has_record_issuer` | `Document_Version` → `prov:Agent`; identifies the asserted issuer without authenticating it or granting authority. |
| `has_reserved_interval` | `Capacity_Reservation_Record` → `time:ProperInterval`; the interval for which capacity is asserted reserved. |

Provider responses reuse both `Decision_Result` and `Document_Version`, with existing `Approved`, `Rejected` or `Deferred` outcomes. Reservation records are not decisions and do not use `has_subject_version`. Plans and their document descriptions are distinct objects.

## Exact review-input contract

The two main input IRIs are `Meal_Order_Review_Inputs_Round_2` and `Meal_Order_Review_Inputs_Round_3`. Each is a `Document_Version`. Its **direct** `prov:wasDerivedFrom` members identify the complete supplied review inputs; readers must not search the whole repository for additional convenient evidence.

| Member | Pattern or exact IRI | Relevant links |
| --- | --- | --- |
| Candidate description | `Meal_Order_Candidate_Description_Round_N` | `has_documented_specification` identifies the canonical candidate plan and three assignments. Its provenance identifies the matching input and decision. |
| Provider request | `Meal_Order_Provider_Request_<alias>_Round_N` | Documents one exact canonical assignment and derives from that candidate description. |
| Provider response | `Meal_Order_Provider_Response_<alias>_Round_N` | Dual decision/document typing; `has_subject_version` identifies its request; `has_record_issuer` identifies its provider; `has_outcome` states its response. |
| Reservation record | `Meal_Order_Capacity_Reservation_<alias>_Round_3` | Documents one exact assignment; issuer, `has_quantity` and `has_reserved_interval` state the asserted reservation. Provenance identifies its request, response and candidate description. |
| Coordinator decision | `Meal_Order_Review_Decision_Round_N` | Dual decision/document typing; subject is the candidate description; issuer is `Meal_Order_Coordinator`; outcome is `Rejected` for Round 2 and `Approved` for Round 3. |
| Evidence policy | `Meal_Lifecycle_Evidence_Policy_V1` | Its `skos:scopeNote` supplies explicit synthetic evidence assumptions; issuer identifies the stipulated fictional coordinator authority. |

`<alias>` is `Spice_Garden`, `Udupi` or `Rasoi`, matching existing candidate assignment naming. For example, the revised Udupi request documents `Meal_Order_Assignment_Udupi_Round_3`, whose provider is `Udupi_Kitchen`.

Round 2 includes all three requests, only Rasoi's explicit rejection, no reservation records and an explicit coordinator rejection. Missing responses stay missing evidence. Round 3 includes all three requests, three positive responses, three reservation records and explicit coordinator acceptance. A supplied acceptance does not bypass executable validation of the other evidence.

## Time and evidence applicability

Matching and registry snapshots retain existing `has_as_of_time`. That property's declared domain is the union of `Matching_Input_Snapshot` and `Registry_Snapshot`, so lifecycle documents do **not** use it.

Instead, the review input and each scoped response, reservation and coordinator decision link through `time:hasTime` to the named `Meal_Order_Review_As_Of_Round_N` instant. That instant has `time:inXSDDateTimeStamp`. This use means evidence applicability under the documented lifecycle contract:

- Round 2 review: **12:40 +05:30**.
- Round 3 review: **12:50 +05:30**.

`prov:generatedAtTime` separately records creation. `has_reserved_interval` separately identifies the production interval. The existence of a record, its creation time and the capacity interval are not substitutes for its applicable evidence scope.

The policy explicitly accepts the synthetic issuers for this bounded example and stipulates no outside capacity contention or intervening withdrawal at the identified review instant. It performs no external verification or reservation-system transaction and does not establish a hold at other times. Inapplicable evidence may fail an applicability check while leaving confirmation/reservation knowledge `Unknown`; an applicable explicit rejection is different.

## Approval mapping and preserved history

`Round_3` matching uses the existing matcher and canonical `Meal_Order_Candidate_Plan_Round_3` plus `Meal_Order_Assignment_<alias>_Round_3` identities. It uses `Rasoi_Collective_Offer_V2` only; the new snapshot must not include both Rasoi versions. The new registry snapshot is a separate explicitly synthetic observation at the matching as-of time, not a silent extension of Round 2 freshness.

Accepted review produces a distinct approved plan, steps and assignments. Their revision links and one-to-one mapping must preserve provider, exact offer, role, item/process specification, quantity and production window. The supplied response/reservation evidence remains bound to the candidate assignment and supports its identical approved copy through that checked mapping. New IRIs alone do not require a circular round of reconfirmation; changed terms do require new requests and evidence. Earlier snapshots, decisions and assessments are never overwritten.

## Explicit fictional trace templates

`Meal_Order_Execution_Trace_Template_Round_3` documents the canonical revised candidate plan and directly derives from the evidence policy, one authorization template and three provider templates. These are source instructions for a fictional trace, not actual execution evidence or effects inferred from approval.

| Template | Explicit fixture data |
| --- | --- |
| `Meal_Order_Authorization_Template_Round_3` | Coordinator, candidate plan and **13:00 +05:30** authorization instant. Runtime must first establish the unchanged approved mapping. |
| `Meal_Order_Execution_Template_Spice_Garden_Round_3` | Candidate assignment, provider, specified item, **315** meals, start **15:00**, completion/ready **17:50**. |
| `Meal_Order_Execution_Template_Udupi_Round_3` | Candidate assignment, provider, specified item, **360** meals, start **15:00**, completion/ready **17:52**. |
| `Meal_Order_Execution_Template_Rasoi_Round_3` | Candidate assignment, provider, specified item, **225** meals, start **15:00**, completion/ready **17:54**. |

Provider template intervals use ordinary OWL-Time beginning/end instants. `time:hasTime` on these templates identifies the stipulated execution interval; it does not have the review-as-of role used by review records. The reader selects the role through the documented input context and expected temporal type.

Only explicit trace generation following a successful review should create the depicted fictional authorization, execution and ready-report records for the approved identities. Final readiness needs all exact assignments, quantities totaling 900 without double counting, and the specified deadline. An applicable shortfall or late report yields `Unsatisfied`, even if another report is missing. Missing evidence with no demonstrated failure remains `Unknown`. No pickup or transport is depicted.

## Tests and persistence boundaries

Negative test variants should make isolated in-memory copies of these bounded inputs, changing one issuer, subject, quantity, interval, timestamp, outcome or membership at a time. They must not mutate the canonical source fixture. Test omitted evidence, stale/inapplicable evidence, explicit rejection, reservation mismatch, conflicting or duplicate membership, changed-term reuse, rejected coordinator review, failed approved mapping, and missing/short/late readiness evidence.

Local and native AllegroGraph readers must load the same contract through `Reader.objects(subject, predicate)`. Generated runtime results use fresh identities and coherent persistence; input fragments and result records must not be re-imported blindly over historical data. Importing these fixture assertions creates no external booking and triggers no real cooking or message delivery.
