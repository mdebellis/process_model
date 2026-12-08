# Figure 3: editable BPMN and graph mapping

These are descriptive interpretations of Figure 3 in *A Collaboration Design Method for Manufacturing Supply Chains*. Open the `.bpmn` files in a BPMN modeler. The existing [three-page PDF](../../docs/Figure_3_BPMN_Diagrams.pdf) remains a visual overview; the editable files now contain explicit mapping metadata and additional documentation.

| Source | Scope |
|---|---|
| [Figure_3_Design.bpmn](Figure_3_Design.bpmn) | T1–T5 overview and proposed specification review loop |
| [Figure_3_Operations.bpmn](Figure_3_Operations.bpmn) | Readiness, manufacture, assembly stages, delivery, and the call to coordination |
| [Figure_3_Coordination.bpmn](Figure_3_Coordination.bpmn) | Selected flow, shared-input and shared-output coordination, followed by recording outcomes |

The [paper-to-BPMN-to-graph cross-reference](../../docs/Figure_3_Coverage_Mapping.md)
documents all three views, the planned inputs/outputs, and remaining semantic
mapping choices. The [101-element CSV](../../docs/Figure_3_Element_Mapping.csv)
lists exact representation IRIs and distinguishes reusable, example, and
representation-only mappings.

These three filenames are the canonical import set. `Figure_3_Design.bpmn`
contains the verified graph-generated name update, **Decompose goals and
sub-goals (T1)**. The `Camunda_Baseline`, `Camunda_Label_Edit`, and `From_Graph`
files are round-trip test artifacts that retain the same element IDs. The
importer excludes those copies and requires every canonical source to exist.

The fixed design overview is an abstraction. **T4 and T5 are optional and context dependent in Table 3.** Their applicability is documented on the process and those tasks. The overview's sequence flows must not become unconditional precedence axioms on every execution of the methodology. An executable refinement would require explicit bypasses or equivalent decision logic. The return to T1 is the previously agreed review shorthand; it does not require redoing all design decisions.

All three processes retain `isExecutable="false"`. Plain-language conditions, ad-hoc completion rules, and review loops describe an interpretation for discussion; they are not engine deployment configuration. Shared-input allocation and iterative shared-output work remain generic patterns here. The paper's lavatory example does not supply a worked shared-output case.

## Two kinds of identity

Every supported semantic XML element has a stable source ID and an RDF representation ending in `_BPMN_Element`. For example:

```turtle
pm:Figure_3_Design_T1_BPMN_Element
    a pm:BPMN_Element ;
    pm:has_bpmn_identifier "Figure_3_Design_T1" ;
    pm:has_bpmn_type "task" ;
    pm:has_semantic_reference pm:B2B_Decompose_Goals ;
    pm:has_example_reference pm:Lavatory_Design_Decompose_Goals ;
    pm:has_binding_context pm:Lavatory_Design_Plan .
```

The representation is separate from both the reusable methodology step and its project-specific example. A generic `MakePart` node has a bounded example binding to the lavatory frame-manufacturing step; this does not make every instance of `MakePart` a frame-manufacturing task. Unbound generic nodes are preserved as BPMN elements rather than silently assigned a domain meaning. No actual Activity is created from a task shape.

[element_mapping.json](element_mapping.json) lists every supported element, its source file, representation IRI, and any explicit semantic or example binding. Mapping metadata is also stored in each element's `bpmn:documentation` with `textFormat="application/json"` and profile `https://in2use.com/process_model/bpmn-mapping/1`. This profile identifies the local convention; it is not a resolvable import URL or a new vocabulary namespace. Version 1 permits at most one bounded example context per element.

## What is preserved in RDF

- Native BPMN kinds, containment, sequence-flow and association endpoints, Data Object references, and the coordination call target.
- Gateways, conditional event definitions, explicit condition objects, loop characteristics, ad-hoc ordering and completion conditions. Their native attributes are retained in technical JSON literals; they do not become guessed OWL rules.
- Original English display names and documentation, separately from the project's IRI-derived English labels.
- `Comment:` annotation text and ownership metadata, following the [annotation convention](../../docs/bpmn_annotation_conventions.md). Comments are copied as English `rdfs:comment` on the associated representation resource.

Incoming/outgoing flow lists are checked against the flow endpoints. The two data output associations preserve their declared target and containing task; no missing source variable is invented. The BPMN layout and XML ordering remain authoritative in the editable source. The tested RDF-to-structure reconstruction covers semantic element records, references, conditions and bindings, not layout reconstruction or an executable process round trip.

## Regenerate and check

The bounded importer supports these three source files and explicitly rejects unsupported semantic elements or unresolved references. It does not infer domain objects from labels or annotation prose.

```sh
python -m pip install rdflib lxml
python tools/import_figure3_bpmn.py
python tools/import_figure3_bpmn.py --check
python validation/validate_figure3_bpmn.py
python tools/export_figure3_mapping_table.py --check
```

The importer writes [the RDF addition](../../ontologies/additions/figure3_bpmn_mapping.ttl) and the JSON manifest. It checks domain bindings against the authoritative ontology plus the companion lavatory design addition. Regenerating the addition does not edit the authoritative RDF/XML file. The full ontology distributed with this change already includes the addition; do not load a second, separate full ontology for it.

Read the [lavatory design walkthrough](../../docs/Figure_3_Lavatory_Design.md) for the paper-grounded example and its synthetic execution. Mapping queries are in [queries/figure3_bpmn](../../queries/figure3_bpmn).
