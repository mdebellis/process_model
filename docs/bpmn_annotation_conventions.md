# BPMN annotation conventions

Bracketed BPMN Text Annotations begin with a controlled prefix so readers and a future BPMN-to-ontology importer can distinguish explanatory comments from specification content. This is a project convention, version 1. An ordinary BPMN engine does not acquire new execution behavior from these annotations.

The [assembly example](BPMN_states_conditions.png) illustrates the convention. Its [editable BPMN source](../BPMN/bpmn_states_goals_example.bpmn) contains the identifiers needed for precise mapping; the [SVG](BPMN_states_conditions.svg) is a vector rendering of that source.

## Visible prefixes and ontology interpretation

Use exactly one of these prefixes at the beginning of each annotation, followed by a space. Put different kinds of information in separate annotations.

| Prefix | Meaning | Ontology interpretation |
|---|---|---|
| `Comment:` | Explanatory prose about the associated element. | Add the text after the prefix as an English `rdfs:comment` on the corresponding ontology resource. |
| `Goal:` | An intended objective of the associated process or step. | Link the specification resource through `pm:has_goal` to the identified goal individual. |
| `Precondition:` | A state required before the associated work may begin. | Link the step through `pm:has_precondition` to the identified `pm:State_Description`. Satisfaction permits a start; it does not establish that work started. |
| `Postcondition:` | A state expected when the associated work completes successfully. | Link the step through `pm:has_postcondition` to the identified state description. The annotation does not assert that the state actually holds. |
| `Trigger:` | The occurrence or condition that the associated BPMN event catches. | Preserve the native BPMN event definition and identify its message, condition, or other trigger as appropriate. There is no single generic trigger-property mapping. |

Here `pm:` means `https://in2use.com/process_model/`. The same state may serve more than one role. For example, `Lavatory_Assembly_Inputs_Ready` is both the condition awaited by an event and the precondition of the assembly step. `Lavatory_Module_Assembled` is an existing goal that also describes the assembly step's expected postcondition.

Goals and conditions belong to the methodology or project plan. Actual execution, evidence, and `State_Evaluation` results remain separate. English annotation prose does not automatically become an executable `State_Test`, SPARQL query, or truth assertion.

## Identify both the owner and the meaning

A prefix identifies the kind of annotation, but it cannot identify an ontology individual unambiguously. Therefore the editable BPMN file also records stable identifiers in `bpmn:documentation` on each Text Annotation, with `textFormat="application/json"`:

```json
{
  "profile": "https://in2use.com/process_model/bpmn-annotations/1",
  "kind": "Precondition",
  "target_id": "Task_Assemble",
  "semantic_iri": "https://in2use.com/process_model/Lavatory_Assembly_Inputs_Ready"
}
```

The profile URI identifies this convention and version; it is not a new ontology namespace or an import URL.

| Field | Requirement |
|---|---|
| `profile` | The versioned profile URI shown above. |
| `kind` | One of the five prefixes, without the colon; must agree with the visible text. |
| `target_id` | The ID of the BPMN element to which the annotation applies. Resolve it within this BPMN file, not globally across files. |
| `semantic_iri` | Required for `Goal`, `Precondition`, and `Postcondition`; identifies the existing or explicitly designed ontology individual. Used for a conditional `Trigger` when its state description is known. Omitted for `Comment`. |

For an element-level annotation, draw one undirected BPMN Association to its owner and make `target_id` identify that same element. Proximity alone does not establish ownership. A process-wide comment may omit the visible association when its metadata explicitly targets the process; this avoids drawing a misleading association to one particular task. Its scope should also be clear from the text or placement.

Retain the BPMN annotation ID when editing its wording. Reuse a semantic IRI when referring to the same goal or state; do not mint a new individual each time it is displayed. The importer also needs an explicit mapping from the target BPMN element to its ontology resource. A task ID such as `Task_Assemble` is not itself an ontology IRI. Importing diagrams of planned work must not create actual Activities merely because task shapes exist.

Display names can change without changing identity. When new ontology resources are deliberately introduced, continue the project's existing naming rules: `Title_Case_With_Underscores` for classes and individuals, `lower_case_with_underscores` for properties, and English labels obtained by replacing underscores with spaces. Comments remain readable English prose with `@en`; JSON metadata and executable expressions are not labels.

## Triggers retain native BPMN meaning

Use the appropriate BPMN message, conditional, timer, or other event definition. A `Trigger:` annotation explains or links that definition; it does not replace it. Version 1 covers the message and conditional triggers in this example. Other trigger types require a documented mapping before semantic import.

| Example | Additional metadata | Mapping boundary |
|---|---|---|
| Receipt notice received | `trigger_kind: "Message"`, `event_definition_id`, `bpmn_message_id` | The event definition identifies the BPMN Message. Selecting its corresponding planned ontology message variable remains a separate mapping step. |
| Wait until inputs are ready | `trigger_kind: "Conditional"`, `event_definition_id`, `semantic_iri` | The event condition is linked to the existing state description. The symbolic BPMN expression `assemblyInputsReady` still requires a runtime binding to state-test results. |

These IDs must resolve in the same BPMN file and agree with the event definition. The example's `condition_binding` text explains the intended integration; it is not executable configuration.

The existing `pm:has_trigger_variable` has domain `pm:Start_Event_Step` and range `p-plan:Variable`. Use it only when those meanings apply. Do not use it for a conditional state description or assume it covers all intermediate events and timer triggers.

The receipt event's annotation deliberately has no ontology `semantic_iri`: the exact planned message variable has not yet been selected. A future importer should preserve the native message reference and report this unresolved ontology binding, rather than guess. The rest of the assembly annotations reuse the existing Lavatory example's goal and state IRIs and are specific to that context.

## Import checks and current scope

Before creating semantic assertions, check that the prefix agrees with `kind`, each target exists, the sole visible ownership association agrees with `target_id`, semantic IRIs are explicit where required, and trigger metadata agrees with native BPMN. Check that the mapped resources have the appropriate types, allowing inferred types: for example, a goal must be a goal individual, preconditions and postconditions must be state descriptions, and owners must fit the relevant property domains. Report contradictions or missing bindings instead of choosing silently. Preserve untyped legacy notes as text and flag them for review; do not infer goals or conditions from their prose. Unknown prefixes require an explicit convention extension.

Native BPMN data states such as `[confirmed]` or `[completed]` on Data Object References are distinct from bracketed Text Annotations and retain their BPMN representation. Their appearance in a specification does not assert an actual execution state.

In the Figure 3 diagrams, the existing review-loop, evidence-waiting, coordination, ad hoc-work, and outcome explanations are all `Comment:` annotations. Adding that prefix clarifies their role without introducing new goals, guards, or execution requirements. The overview return to T1 remains a review shorthand for revisiting affected design decisions.

The notation is implemented on selected examples. The [bounded Figure 3 importer](../BPMN/figure3/README.md) now preserves those three diagrams as graph representations, resolves explicit specification/example bindings, and maps their `Comment:` annotations to English `rdfs:comment` assertions on the declared owner representations. The authoritative ontology includes that projection. This does not yet implement general semantic import of `Goal:`, `Precondition:`, `Postcondition:`, or `Trigger:` annotations, nor make the illustrative processes executable. Further annotation kinds and supported BPMN constructs require explicit mappings and validation before import.

