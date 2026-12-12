# Meal-order BPMN models

These three editable BPMN models describe the meal-order demonstration. All are explicitly non-executable and can be opened in a BPMN modeler such as Camunda Modeler. The Python matching and lifecycle programs do not execute these files.

| File | What it describes |
|---|---|
| [Meal_Order_Matching.bpmn](Meal_Order_Matching.bpmn) | The design workflow: instantiate requirements, capture an input snapshot, assess offers, select and allocate, then propose a candidate or defer. A message/timer race shows the intended later response to new inputs or a deadline. |
| [Meal_Order_Collaboration.bpmn](Meal_Order_Collaboration.bpmn) | The resulting Round 2 candidate: coordinator review and commitment checks, cooking authorization, three independent kitchen processes, readiness notices, and pickup coordination. |
| [Meal_Order_Lifecycle.bpmn](Meal_Order_Lifecycle.bpmn) | The added pre-approval capacity revision, exact provider evidence, separate coordinator review, distinct approved Plan, authorization and synthetic pickup-readiness assessment, including pending and failure paths. |

Rendered previews are available for [matching (PNG)](previews/Meal_Order_Matching.png), [matching (SVG)](previews/Meal_Order_Matching.svg), [collaboration (PNG)](previews/Meal_Order_Collaboration.png), and [collaboration (SVG)](previews/Meal_Order_Collaboration.svg). The [presentation review](../docs/Presentation_Review.md) describes the bpmn-js visual check, layout corrections and reproduction commands. This is not native Camunda or engine validation.

The new lifecycle view also has [PNG](previews/Meal_Order_Lifecycle.png) and [SVG](previews/Meal_Order_Lifecycle.svg) previews. It represents the revised 315/360/225 allocation and the separate gates tested by the Python lifecycle code. The original collaboration view retains its historical Round 2 candidate identities and quantities.

The collaboration allocates **300 meals to Spice Garden, 343 to Udupi Kitchen, and 257 to Rasoi Collective**. The cooking work can occur independently after authorization. The coordinator waits for all three readiness notices. Its goal is meals ready for pickup by **18:00**, not arrival at the buyer by that time. Message flows carry authorizations and notices; they do not represent physical food transport.

The initial fixture supplies no candidate approval, provider confirmation, reservation or cooking-authorization evidence. The commitment gateway therefore specifies obligations that remain pending. Unknown evidence follows the pending branch; an explicit rejection returns the candidate for revision. The model does not assert that an operational instance has entered either branch.

## Binding and representation boundaries

Every supported semantic XML element has an explicit representation IRI in its JSON `bpmn:documentation`, using the existing `bpmn-mapping/1` profile. Task and plan bindings are explicit; names are not interpreted to invent ontology objects. The three cooking tasks reference the reusable `Cook_Meal_Batch_Step` and their distinct candidate-plan Steps. Their planned assignments remain separate objects in the knowledge graph.

The candidate collaboration element binds to `Meal_Order_Candidate_Plan_Round_2`. Its participant processes are representation objects, not separately inferred domain Plans. Individual task bindings identify their Steps in the candidate Plan. The matching process binds to `Meal_Order_Matching_Plan`, derived from the reusable collaboration-design methodology.

The models preserve layout in BPMNDI. The bounded RDF projection retains native kinds, containment, display names, documentation, symbolic conditions, explicit bindings and sequence/message-flow endpoints. `messageRef`, `processRef`, gateway defaults and other native attributes are preserved in the existing technical JSON attribute field and are validated against the XML. They are not promoted to new ontology properties in this increment.

All annotations use the existing `Comment:` convention with explicit ownership metadata. The conditions are symbolic specifications, not deployment expressions. The matching deadline has no configured runtime value. The CLI performs two explicit snapshot runs; it does not subscribe to messages, run timers, send authorization notices, reserve capacity or execute cooking. Input-error recovery is not expanded in the design diagram; malformed input is reported by the matcher and must not be converted into a business deferral.

| Supporting file | Purpose |
|---|---|
| [domain_additions.ttl](domain_additions.ttl) | Planned matching/coordination Steps and unassessed authorization conditions. The matcher supplies the candidate Plan, cooking Steps and allocations. |
| [representation_additions.ttl](representation_additions.ttl) | Generated representation graph for exactly these three source files; reuses the existing BPMN mapping vocabulary. |
| [Lifecycle domain bindings](../lifecycle/domain_bpmn.ttl) | The new lifecycle Plan, eight planned Steps and their existing condition bindings. |
| [element_mapping.json](element_mapping.json) | Generated element inventory, source digests and explicit bindings. |

The authoritative RDF/XML ontology includes the additions. These Turtle files are reproducible source additions, not alternate complete ontologies. Recreating the representation addition does not itself update the authoritative RDF/XML.

## Validate and refresh

From the repository root, after installing the project's development dependencies:

```sh
python meal_order_matching/tools/validate_bpmn.py --check --ontology ontologies/process_model_with_examples.rdf
python -m pytest meal_order_matching/tests/test_bpmn.py
```

After an intentional change to either source BPMN file, refresh its bounded projection and inventory:

```sh
python meal_order_matching/tools/validate_bpmn.py --write
```

Then integrate the refreshed addition into the source ontology using the project's preservation procedure and repeat the checks. The validator can additionally check the official BPMN XML schema when a local `BPMN20.xsd` and its standard companions are supplied with `--schema /path/to/BPMN20.xsd`.

Validation checks stable and unique identifiers, supported element kinds, local and message references, participant boundaries, redundant flow lists, gateway conditions, annotation ownership, complete diagram shapes/edges, source digests, declared domain bindings, fixture allocations and cooking-authorization preconditions. All three files pass BPMN20.xsd and **bpmn-js 18.33.1 import with zero warnings**: 196 elements and 62 explicit binding links. The two earlier files also retain their prior bpmn-moddle 10.4.0 validation. These checks establish representation integrity; they do not establish executable workflow behavior.

This is a bounded addition for the meal example. The generic Figure 3 importer remains unchanged, and a reusable bidirectional BPMN converter is still separate future work.
