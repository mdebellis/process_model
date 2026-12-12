# Example 2 ontology proposal

Historical review draft — 9 December 2026. This document records the proposed design. For the implemented vocabulary, demonstration scope, and validation limits, see [Implementation Notes](Implementation_Notes.md).

This proposal represents Nikolai's kitchen-capacity example using the existing process model, with six new primitive classes, nineteen new properties, and three new controlled-value individuals. Most scenario objects reuse existing vocabulary. The additions make offered capacity, evidence, matching inputs, and selected allocations explicit enough for Python to operate on graph data and for SPARQL to explain the results.

All proposed local terms and example individuals use `https://in2use.com/process_model/` (`pm:`), in the existing default graph. Imported vocabulary retains its original IRIs. The ontology IRI remains `https://in2use.com/process_model`. The authoritative ontology remains RDF/XML, with existing structures and SWRL rules preserved.

## 1. Basis and scope

The schema review used [process_model_with_examples.rdf](https://github.com/mdebellis/process_model/blob/c5b0ea3a6aa01af86f21c49cf54393a09cb413fa/ontologies/process_model_with_examples.rdf) at main commit `c5b0ea3a6aa01af86f21c49cf54393a09cb413fa`, ontology blob `0f21e9f7d3acb0d20debf62c8564ede300efd0aa`.

Scenario sources are the supplied **CDM on Open Networks — Three Worked Examples** document and **CDM Matchmaker Prototype.py**. See the [source notes](README.md#scenario-sources); those attachments are not included in this scaffold. The firms, registration records, capacities and operational details are illustrative. Any added dates or evidence records must be labeled as demonstration assumptions, not information verified about real businesses.

The first matching scope is one order line, one shared meal specification, integer meal counts, one active offer per provider in each input snapshot, and a required kitchen-availability interval. Successful matching produces a candidate operational plan. Provider commitment, capacity reservation, actual cooking and actual delivery require separate evidence.

The original document says both “ready for pickup by 18:00” and “handovers arrive before 18:00.” The recommended initial interpretation is ready for pickup by 18:00. An end-to-end delivery-feasibility claim requires additional transport and handover constraints. This distinction should be settled before implementation.

## 2. Existing vocabulary to reuse

| Existing terms | Meaning and proposed use | Boundary to preserve |
|---|---|---|
| `Order`, `Order_Line`, `has_order_line`, `has_order_customer` | Represent the buyer's order and the line requesting 900 meals. | No new Demand or Meal Order class is required. |
| `Item_Specification`, `has_item_specification` | The order line and compatible offers reference the same meal-specification individual. | Identity of the agreed specification is the matching criterion. A text label or menu-code string alone is not the semantic link. |
| `has_quantity` | Store 900 on the order line; store allocated meal counts on selected assignments. | For an assignment, the item being counted is identified through its selected offer and that offer's specification. Do not sum unrelated quantities across these different roles. |
| `prov:Organization`, `prov:Agent` | Represent the kitchens, buyer and other participants. | No Restaurant class is needed solely for this example. |
| `Collaboration_Design_Methodology`, existing T1–T5 Steps | Reuse the methodology, including supplier assignment and coordination. | Design work and the resulting catering work remain separate processes. |
| `Collaboration_Plan`, `Task_Step`, `p-plan:isStepOfPlan` | Represent the candidate catering plan and its planned cooking work. | `Make_Part_Step` currently means manufacturing a part. Use the general `Task_Step` for cooking initially. |
| `Planned_Assignment`, `has_assigned_step`, `has_assigned_agent`, `has_assigned_role` | Associate each selected kitchen and role with a planned cook-batch Step. | Assignment does not establish confirmation, reservation or execution. |
| `Goal`, `has_sub_goal`, `State_Description`, `has_sub_state` | Represent the overall goal and component requirements. | A description of a required condition does not assert that it holds. |
| `State_Test`, `State_Evaluation`, `has_applied_state_test`, `has_evaluated_entity` | Describe checks and record assessments of explicit offers, input snapshots or candidate plans. | Assessments are information objects. They are distinct from any Activity that performs an assessment. |
| `has_evidence`, `has_evaluation_result`, `has_evaluation_explanation`, `has_evaluation_context` | Link each assessment to its evidence, result, explanation and interpretation. | `has_evidence` has domain `State_Evaluation`; do not attach it directly to offers. |
| `Satisfied`, `Unsatisfied`, `Unknown`, `Evaluation_Error` | Reuse controlled evaluation-result individuals. | Missing evidence is generally Unknown; an implementation error is not a failed business constraint. |
| `Document_Version`, `Document_Series`, `has_document_series`, `has_previous_version` | Preserve exact documentary versions of offers, evidence, inputs and reports. | Use revision links only for genuine revisions. Distinct matching rounds are not automatically revisions of the same decision. |
| `Decision_Result`, `has_outcome`, `Deferred`, `has_resolving_decision` | Record the first round's deferral and a later resolution of the matching choice. | `has_outcome` is functional. Use a separate decision for each outcome, with its own time and inputs. |
| `has_documented_specification` | Connect an offer to the process specification it describes, or a result report to the candidate plan and assignments it documents. | Its range is `Process_Specification_Object`. Use `has_item_specification` for the meal specification instead. |
| OWL-Time `ProperInterval`, `Instant`, `hasBeginning`, `hasEnd`, `inXSDDateTimeStamp` | Represent availability and credential-validity periods using dated, offset-qualified times. | Availability, credential validity and planned scheduling have different roles even when they share temporal objects. |
| `has_source_document`, `has_source_locator`, PROV derivation and generation vocabulary | Record source passages, implementation references, input versions and production history. | Documentary source annotations do not substitute for assessment evidence or prove an execution occurred. |

## 3. Proposed new classes

These are primitive classes with the stated superclass axioms. The definitions below are intended as English `skos:definition` annotations. No equivalent-class axioms, cardinality restrictions or new disjointness axioms are proposed in this increment.

| Proposed class | Superclass | Proposed definition |
|---|---|---|
| `Capacity_Offer` | `Document_Version` | A recorded version of a provider's declaration that it can perform specified work or supply items meeting a stated specification, up to a declared quantity within a stated availability interval. An offer does not by itself establish verification, reservation, provider commitment or execution. |
| `Matching_Requirements` | `State_Description` | A state description specifying the conditions that a candidate allocation must satisfy for an identified order line, including compatibility, required availability, provider qualifications, aggregate capacity and the permitted number of providers. Its existence does not assert that a satisfying allocation has been found. |
| `Matching_Input_Snapshot` | `Document_Version` | An immutable record identifying the exact requirement, offer versions and evidence records supplied to one matching assessment, together with the time for which the inputs are considered applicable. Membership defines the inputs considered in that assessment, not all providers or offers that exist in the wider world. |
| `Credential_Record` | `Document_Version` | A recorded version of information about a credential held by an agent, identifying its type and stated validity period. The record provides evidence for assessment; its presence alone does not establish authenticity, current validity or absence of revocation. |
| `Credential_Type` | `prov:Entity` and `sulo:InformationObject` | A controlled category identifying the kind of qualification, licence or certification described by a credential record. |
| `Registry_Snapshot` | `Document_Version` | An immutable record of registration information reported by an identified registry within a declared scope and as of a stated time. It may cover only selected providers and does not by itself establish complete knowledge of the registry or of real-world organizations. |

The input-snapshot class has a specific purpose in the shared default graph: Python selects only offers and evidence explicitly included in that snapshot. It must not discover tomorrow's inputs through an unrestricted query over all current records. Credential records and registry snapshots represent different kinds of evidence and therefore retain separate identities.

## 4. Proposed object properties

Domains and ranges below are proposed OWL axioms, not data-validation rules. Required values and permitted combinations are specified separately in Section 7. No new functional-property axioms are proposed. Inverse display properties can be added if useful during review; none are required by this design.

| Property | Domain | Range | Proposed definition |
|---|---|---|---|
| `has_offering_agent` | `Capacity_Offer` | `prov:Agent` | Identifies the provider whose work or capacity is described by the offer. It does not establish verification or commitment. The provider can differ from the agent that published or recorded the offer. |
| `has_availability_interval` | `Capacity_Offer` | `time:ProperInterval` | Identifies the interval during which the offer declares its stated capacity available. It does not schedule or reserve that capacity. |
| `has_subject_order_line` | `Matching_Requirements` | `Order_Line` | Identifies the order line whose requested quantity and item specification the matching requirements govern. |
| `has_required_availability_interval` | `Matching_Requirements` | `time:ProperInterval` | Identifies the interval that each selected offer's availability must cover under these requirements. In this example it is the kitchen-production window, not a delivery-arrival assertion. |
| `has_required_process_specification` | `Matching_Requirements` | `Process_Specification_Object` | Identifies the process specification that an eligible offer must explicitly document under the matching procedure. The first fixture requires the designated reusable cook-batch specification; alternative processes need an explicit acceptance rule. |
| `has_required_credential_type` | `Matching_Requirements` | `Credential_Type` | Identifies a credential category for which each selected provider must have acceptable evidence under the stated assessment procedure. Multiple required types are jointly required in this example. |
| `has_candidate_offer` | `Matching_Input_Snapshot` | `Capacity_Offer` | Includes an exact offer version among the candidates available to the matching assessment. Inclusion does not assert eligibility or selection. |
| `has_matching_requirements` | `Matching_Input_Snapshot` | `Matching_Requirements` | Identifies the matching-requirement specification used for this snapshot. A revised requirement receives a distinct identity so earlier assessments retain their original interpretation. |
| `has_registry_snapshot` | `Matching_Input_Snapshot` | `Registry_Snapshot` | Identifies the registration evidence available to the matching assessment. The first example uses one explicitly scoped registry snapshot. |
| `has_credential_record` | `Matching_Input_Snapshot` | `Credential_Record` | Identifies an exact credential-record version available as evidence to the matching assessment. Inclusion is not an assertion that the credential passes the required checks. |
| `has_credential_holder` | `Credential_Record` | `prov:Agent` | Identifies the agent whose credential the record describes, independently of who issued or recorded it. |
| `has_credential_type` | `Credential_Record` | `Credential_Type` | Identifies the controlled category of credential described by the record. |
| `has_validity_interval` | `Credential_Record` | `time:ProperInterval` | Identifies the period during which the credential is stated to be valid. Assessment must also respect the declared evidence and revocation assumptions. |
| `has_registered_provider` | `Registry_Snapshot` | `prov:Agent` | Identifies a provider listed as satisfying the snapshot's declared active-registration criterion at its as-of time. This describes the record's content, not a timeless registration fact. |
| `has_selected_offer` | `Planned_Assignment` | `Capacity_Offer` | Identifies the exact offer version on which the intended assignment and allocated quantity are based. It does not reserve the offer or record the provider's confirmation. |

The offer's process is linked using existing `has_documented_specification`; its menu uses existing `has_item_specification`. These roles should remain explicit and separate.

## 5. Proposed datatype properties

| Property | Domain | Range | Proposed definition |
|---|---|---|---|
| `has_declared_capacity` | `Capacity_Offer` | `xsd:nonNegativeInteger` | The maximum number of items meeting the offer's item specification that the provider declares it can supply during the offer's availability interval. In this example each counted item is one meal. |
| `has_capacity_buffer_fraction` | `Matching_Requirements` | `xsd:decimal` | The additional fraction of the requested quantity required as aggregate eligible declared capacity. A value of 0.10 requires capacity for at least 110 percent of the requested quantity; it does not increase the quantity allocated for production or reserve the headroom. |
| `has_maximum_provider_count` | `Matching_Requirements` | `xsd:positiveInteger` | The maximum number of distinct offering agents permitted in a candidate allocation. Offers are not counted as independent providers. |
| `has_as_of_time` | union of `Matching_Input_Snapshot` and `Registry_Snapshot` | `xsd:dateTime` | The time for which the snapshot reports its contents as applicable. This is distinct from the snapshot's creation time and from the time an assessment is performed. |

Recommend declaring `has_declared_capacity` a subproperty of existing `has_quantity`: it is a specific quantity role, with a compatible narrower integer datatype. Queries concerned with capacity should use the specific property. Allocations continue to use `has_quantity` on `Planned_Assignment`.

The domain of `has_as_of_time` must be one `owl:unionOf` expression, not two separate domain statements: separate domain statements would infer both snapshot types. Application validation requires a timezone offset. For the illustrative Indian kitchen scenario, use a chosen calendar date and `+05:30`; the document's bare hours do not supply a date.

This initial capacity representation is intentionally an item count. Fractional freight quantities and multiple units need an explicit quantity/unit design when Example 3 is modeled; they should not be squeezed into an integer meal-count field.

## 6. New controlled individuals and example objects

| New controlled individual | Existing or proposed class | Proposed definition |
|---|---|---|
| `Python_Evaluation` | existing `Evaluation_Method` | Assessment performed by an identified Python implementation against explicitly supplied inputs and evidence. The implementation and version are recorded independently of the interface used to invoke it. |
| `Proposed` | existing `Decision_Outcome` | An outcome recording selection of a candidate arrangement for subsequent review or confirmation, without asserting approval, provider commitment, reservation or execution. |

Also create `FSSAI_Food_Licence` as an individual of proposed `Credential_Type`: “The food-licence credential category required by the illustrative catering-matching scenario.” This is a domain vocabulary individual, not a claim about a real provider or a comprehensive statement of regulatory requirements.

Example-specific objects should predominantly instantiate existing classes:

| Example object(s) | Type or pattern | Main assertions |
|---|---|---|
| `Meal_Order_900_V1`, `Meal_Order_900_Line_V1` | `Order`, `Order_Line` | One order line, `has_quantity 900`, customer linked through the existing order vocabulary. |
| `Standard_Vegetarian_Thali_V1` | `Item_Specification` | Shared specification used by the order line and eligible offers. The pasta offer references a different specification. |
| `Meal_Order_Matching_Requirements_V1` | proposed `Matching_Requirements` | Subject order line, required cook-batch process specification and interval, `FSSAI_Food_Licence`, buffer 0.10, maximum providers 3. Required quantity and menu are read from the order line. |
| The six named kitchens | `prov:Organization` | Separate agents, each distinct from its offer and credential records. |
| One offer version per kitchen | proposed `Capacity_Offer` | Provider, declared capacity, interval, item specification and documented cook-batch process specification. |
| `Meal_Matching_Inputs_Round_1`, `Meal_Matching_Inputs_Round_2` | proposed `Matching_Input_Snapshot` | Exact candidate and evidence membership. Round 1 includes five offers; Round 2 adds Rasoi's offer. No unrestricted scan of every offer in the default graph. |
| Per-offer and aggregate assessments | `State_Evaluation` | Named tests, evaluated entities, exact evidence, result, assessment time and explanations. |
| `Meal_Matching_Decision_Round_1` | `Decision_Result` and `Document_Version` | Outcome `Deferred`; provenance to Round 1 inputs and assessments. |
| `Meal_Matching_Decision_Round_2` | `Decision_Result` and `Document_Version` | Outcome `Proposed`; provenance to Round 2 inputs and assessments; documents the candidate plan and assignments. |
| `Meal_Order_Candidate_Plan_Round_2` and its cook-batch Steps | `Collaboration_Plan`, `Task_Step` | Planned work, with each Step belonging explicitly to this candidate plan. |
| Three kitchen assignments | `Planned_Assignment` | Provider, role, assigned Step, selected offer, and `has_quantity` values 300, 343 and 257. |

The offer describes a standing process specification. Its selected plan-specific Step is a different object; existing PROV derivation can record the relationship between the resulting specification and its source specification.

An assignment's plan context is reached through `has_assigned_step` followed by `p-plan:isStepOfPlan`. Use distinct planned Steps for distinct candidate-plan revisions. Do not reuse `has_binding_context`, whose domain is `BPMN_Element`.

## 7. Assessment and matching contract

These are requirements on the implementation and validation, not new OWL entailments. Every value-bearing input is immutable for this demonstration: order lines, item and process specifications, requirements, offers, evidence records, intervals and their endpoints. A change creates a new object identity or version and a new input snapshot; it does not edit an object reachable from an earlier snapshot. For resources that are not `Document_Version` instances, use existing PROV revision provenance where appropriate instead of applying `has_previous_version`.

1. **Input completeness for computation.** Each offer has one provider, one count capacity, one item specification, one availability interval and the offered process specification. The requirements identify one order line, required process specification, interval, buffer and provider limit. Ordered quantity must be positive; capacity and buffer nonnegative; provider limit positive; interval beginning earlier than end. Missing or conflicting mandatory structural data are reported; they are not silently defaulted.
2. **Fixed input scope.** Only candidate offers and evidence included in the selected input snapshot are available. The input snapshot is complete as a list of supplied inputs, not as a description of the entire market.
3. **Registry evidence.** Positive snapshot membership supports the registry check at the stated as-of time under its declared criterion. The demonstration snapshots explicitly have partial-world scope. Absence remains `Unknown`, and the provider is not currently eligible for selection. No “does not exist” assertion follows.
4. **Credential evidence.** The record's holder matches the offering agent, its type matches the required type, and its stated validity covers the required production interval. Accepted source and revocation assumptions are stated. A missing record yields `Unknown`. An explicitly expired record makes that record's validity check `Unsatisfied`; it does not establish that the provider has no other valid credential. At provider level, an acceptable valid record can satisfy the requirement; otherwise insufficient coverage remains `Unknown`, unless an explicit authoritative completeness contract supports `Unsatisfied`. A valid-looking date range alone is not proof of authenticity or non-revocation.
5. **Time applicability.** Matching uses dated intervals with offsets. The initial registry snapshot is stipulated to apply at the matching as-of time. Reusing an older snapshot later requires an explicit freshness policy; it is not automatically treated as current forever.
6. **Compatibility.** Selected offers reference the required item specification and explicitly document the process specification named by `has_required_process_specification`. For this fixture, process compatibility is identity with the designated reusable cook-batch specification. Matching does not infer interchangeable menu or process specifications from similar labels. General specification-equivalence reasoning is outside this first case.
7. **Capacity and provider count.** Each selected offer belongs to the evaluated input snapshot, the assignment's agent equals that offer's offering agent, and the assigned Step belongs to the candidate plan under assessment. Aggregate only that plan's assignments. This fixture uses one assignment per selected offer. Each allocated integer is positive and no greater than the offer's capacity; allocations sum to 900; total eligible selected capacity is at least 990; and the number of distinct providers is at most three. Compute the integer capacity threshold as the ceiling of ordered quantity times (1 + buffer), using exact decimal arithmetic so a capacity of exactly 990 passes this example.
8. **Overlapping capacity.** The first fixture permits one active offer per provider in a snapshot. Duplicate versions or additional offers that could reuse the same capacity are detected and reported. A general capacity-pooling and reservation model is deferred; capacity is not silently double-counted.
9. **Selection procedure.** Preserve the prototype's preference for the fewest providers, then the lowest total declared capacity meeting the threshold. Break remaining coalition ties by sorted offer IRIs. Allocate integer meal counts proportionally using floors, then distribute the remaining meals by descending fractional remainder, breaking ties by offer IRI; validate the resulting allocations. Record this procedure in the identified Python implementation. These are selection rules; no claim of cost optimization or general workflow synthesis follows.
10. **Assessment outputs.** Every test result carries its relevant entity and evidence links. An explicit incompatible menu is `Unsatisfied`; missing credentials or registry evidence are `Unknown`; exceptions or uninterpretable output are `Evaluation_Error`. Unknown offers are excluded from the eligible candidate set without being asserted false in the world.
11. **Candidate versus commitment.** Feasibility checks can be `Satisfied` while the selection decision is `Proposed`. Provider confirmation and reservation remain pending. Neither result authorizes cooking or establishes actual cooking or delivery.

Under this contract, initial eligible capacity is 350 + 400 = 750. The supplied candidate set contains no eligible coalition satisfying the 990 threshold. This is a bounded result about these inputs; it is not proof that no suitable provider exists elsewhere. Round 1 records deferral.

Round 2 adds Rasoi's 300-capacity offer, yielding 1,050 eligible capacity. The proposed assignments total 900, leaving 150 unallocated declared capacity. That headroom is not represented as reserved contingency capacity.

The supplied Python comment calls Cloud Kitchen's licence lapsed, but its executable data only contain an empty credential set. Recommended faithful treatment is `Unknown` until explicit expiry evidence is supplied. A separate clearly labeled synthetic expired-credential case can test record-level `Unsatisfied` without pretending the source contained those dates or proving that the provider has no other credential. Eligibility and allocation totals remain unchanged.

## 8. Tests, implementation references and history

Use existing `has_state_test` and `has_evaluation_method` to associate requirements and component conditions with their assessment procedures. `State_Test` has no OWL restriction requiring a SPARQL query. Add `Python_Evaluation` as the method and bind each test IRI to a callable in the Python application.

The graph records the test definition and source reference; the application dispatches the callable. Use `has_source_document` and `has_source_locator` for a versioned code reference, and populate existing `has_evaluator_identifier` on each actual evaluation. Do not store executable Python source in a new literal property solely to make this work.

Assessment records use existing `has_evaluated_entity` for offers, the input snapshot and candidate plans, plus `has_evidence` for the records actually considered. Decision reports can use `prov:wasDerivedFrom` for their exact input snapshots and assessments. `prov:generatedAtTime`, `has_evaluation_time` and the proposed `has_as_of_time` retain their separate meanings.

Keep Round 1 and Round 2 decisions distinct. Existing `has_resolving_decision` can connect the initial matching deferral to the later candidate-selection decision when that choice is resolved. This does not resolve the separate pending commitments. Use `has_previous_version` only for genuinely revised `Document_Version` objects; use PROV revision links where appropriate for revised Plans.

If the Python matching run is recorded as an Activity, that Activity represents the computation/design work actually performed. Its generated candidate catering plan still contains unstarted operational work. No cooking or delivery Activity is created by matching alone.

## 9. Review recommendations

1. Accept the six proposed primitive classes, including explicit input and registry snapshots. Their scope is evidence and matching, without adding a broad provider, credential-management or workflow-engine framework.
2. Keep `has_declared_capacity` distinct from the existing allocated `has_quantity`, with the proposed subproperty relation.
3. Use controlled individuals for credential types and decision/evaluation outcomes. Quantities, buffer fractions and dates remain typed literals.
4. Adopt partial-world registry evidence and explicit Unknown handling; add explicit expiry evidence only as a labeled scenario extension.
5. Treat the first demonstration as capacity matching for meals ready for pickup. Model transport and handover separately before claiming delivery feasibility.
6. Keep provider commitments, reservations, physical execution and general shared-capacity accounting as explicit subsequent work. A small GUI should expose these distinctions when added.

All proposed classes and individuals receive English labels formed from their identifiers by replacing underscores with spaces. Properties keep lower-case underscore identifiers and English labels. Source annotations identify the relevant example, prototype or modeling decision. No new namespace, named graph, equivalence axiom, disjointness axiom or broad ontology reorganization is required.
