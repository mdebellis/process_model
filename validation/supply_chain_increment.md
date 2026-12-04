# Figure 3 and lavatory design validation

The full ontology includes two additions: the Figure 3 BPMN representation and
the bounded lavatory design example. The baseline is repository commit
`bb6e2bf96075a664492a746a1d988056897a1d58`, whose ontology blob is
`87c1cc5bafd8d9f3c8756100eea1e45a025c3cc4`.

## Results

| Check | Result and scope |
|---|---|
| Original source preservation | Removing the marked addition block restores every baseline RDF/XML byte, including namespace declarations and SWRL lists. The complete graph equals baseline plus both Turtle additions. |
| [OWLAPI/Pellet](supply_chain_increment_reasoning.json) | Consistent; no unsatisfiable named classes, new identity merges, or overlap between new specification objects and Activities. All 10 original SWRL rules parse unchanged. |
| [BPMN mapping](figure3_bpmn_checks.json) | Three sources pass BPMN 2.0 XSD validation. All 101 element records survive BPMN-to-RDF-to-structure reconstruction; all 32 specification/example/context references resolve. Invalid references and unsupported elements are rejected. |
| [Modeler import](figure3_modeler_import.json) | All three sources import into bpmn-js without warnings. |
| [Lavatory design](lavatory_design_checks.json) | Five synthetic design Activities, six outputs, valid plan/variable correspondences and times, explicit distinctness, and correct historical decision queries. Future, undated, rejected, and wrong-proposal decisions are not reported as the recorded resolution. |
| [Integration and existing operations](supply_chain_increment_checks.json) | Naming, English labels, inverse properties, additive graph equivalence, and 129 operational regression checks pass. Seven operational Steps, six Activities, eight assessments, and ten state tests retain their behavior. |

The source contains 12,525 triples: the 10,481-triple baseline plus 2,044 additive
triples. These counts describe asserted source data, not materialized inference
exports. The new data uses the existing namespace and default graph.

The Pellet check uses OWLAPI 3.4.3 and Pellet 2.3.1. This is a local compatibility
check, not a live Protégé session. Language-tagged BPMN names, documentation,
and text retain `@en`; their datatype properties have no declared range because
the older reasoner did not accept an explicit RDF 1.1 `rdf:langString` range.
The validator enforces the English-language convention. Technical identifiers
and JSON fields retain `xsd:string` ranges.

The operational SPARQL regression suite uses RDFLib with OWL RL closure for
inverse and subclass entailments. It does not execute SWRL. The separate Pellet
check verifies consistency with the retained rules. No live AllegroGraph/Gruff
session was used, and no new inferred-axiom export was generated. Existing
complete-evidence assumptions remain part of the operational example.

## Reproduce the Python checks

Run from the repository root. Keep the baseline outside the authoritative
ontology directory:

```sh
git show bb6e2bf96075a664492a746a1d988056897a1d58:ontologies/process_model_with_examples.rdf > /tmp/process_model_before_design.rdf
python -m pip install rdflib owlrl lxml
python tools/import_figure3_bpmn.py --check
python tools/integrate_supply_chain_additions.py --check
python validation/validate_figure3_bpmn.py
python validation/validate_lavatory_design.py /tmp/process_model_before_design.rdf ontologies/additions/lavatory_design_example.ttl --combined ontologies/process_model_with_examples.rdf
python validation/validate_supply_chain_increment.py /tmp/process_model_before_design.rdf
```

To repeat official schema validation, provide a local OMG BPMN 2.0 `BPMN20.xsd`
with its companion schemas using `validate_figure3_bpmn.py --schema PATH`.
Without that option, reference, supported-element, binding, and round-trip
checks still run; the output explicitly says that XSD validation was not run.

`Validate_Supply_Chain.java` and `Check_RDFXML_Rules.java` compile together with
the separately installed OWLAPI/Pellet dependencies. Invoke
`Validate_Supply_Chain BASELINE.rdf UPDATED.rdf` with those dependencies on the
Java classpath. This comparison does not save or reserialize either input.

## Updating the models

Edit the BPMN sources, then regenerate their projection with
`python tools/import_figure3_bpmn.py`. Review any unsupported construct or
unresolved binding rather than assigning it a meaning from its display text.
After updating either reviewed addition, run
`python tools/integrate_supply_chain_additions.py` and repeat the checks.

The integration script only replaces its marked addition block and refuses
ambiguous markers. It does not serialize the old ontology through RDFLib.
Reflect edits to that block in the corresponding Turtle source before
regenerating it. If an editor has removed the markers while retaining the
addition objects, the script refuses to append a second copy; reconcile those
edits first. Normal use of the complete ontology in Protégé does not require
running the integration script.
The complete RDF/XML already contains both additions; the Turtle files are
also available for importing the changes into the prior ontology. They are
not standalone replacements for the complete ontology.
