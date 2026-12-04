# Validation

The baseline contains 9,336 RDF triples. The additive Turtle contains 1,003 triples; their union contains 10,339. Parsing the combined RDF/XML produced a graph isomorphic to that union.

## Final ontology

- Pellet 2.3.1 with OWLAPI 3.4.3 reports consistent.
- No unsatisfiable named classes.
- All 2,923 baseline OWL logical axioms retained; final count 3,545.
- All ten SWRL rules exactly preserved, not just their counts.
- All 692 named individuals checked: no entailed equality between distinct names.
- Original baseline and the validated input were not modified by reasoning.

The detailed machine report is `reasoning_report.json`. Its source hash identifies the included combined RDF/XML, which was copied without modification. The earlier combined revision also passed all seven inference precomputations and RDF/XML save/reload logical-axiom equality. Only machine-readable SPARQL query literals changed afterward; final checks are listed above. A complete entailment export was stopped because of its cost and is not included or claimed.

## Queries and examples

RDFLib 7.6.0 was used for query verification. All six demonstration queries and ten standalone state tests ran against the combined graph. The seven embedded order test strings matched their stored assessments. Results are in `demo_results.json`.

The eleven task rows contain five completed tasks, two running tasks, and four not-started tasks. The latter count includes the conditional supplier-replacement alternative, not four mandatory remaining tasks. Both overall executions are running at their respective cutoffs. Ten state evaluations contain three Satisfied and seven Unsatisfied results under the explicitly scoped evidence assumptions.

All 157 new named subjects satisfy the naming and English label conventions. Only one existing subject receives additional triples: the tender communication step gains its completion postcondition. No existing execution or message is duplicated.

The included Python tests exercise 26 order cases and 21 tender cases, including positive evidence, wrong item/quantity/recipient/order/version/run, missing qualified use, future facts, cutoff boundaries, timestamp datatype variants, and Unknown when state evidence coverage is absent. Extra combined-query checks ensure one workflow's cutoff cannot affect the other and stale state assessments are not reused after a cutoff changes.

To rerun the included semantic tests, install RDFLib and run:

```sh
python tests/test_orders.py
python tests/test_tender_snapshot.py
```

These checks do not establish full BPMN conformance or an automated workflow engine. No live GraphTalker, AllegroGraph, Gruff, or Protégé session was tested. The demonstrations have one Activity per executed Step and fixed synthetic evidence-coverage assumptions.
