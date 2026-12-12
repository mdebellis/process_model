# Python source

The `meal_order_matching` package separates matching semantics from RDF access and result persistence. Use the [main README](../README.md) for installation and command-line examples.

| Responsibility | Contract |
|---|---|
| Input and result objects | Carry requirement values, exact offer/evidence IRIs, assessment results, and candidate allocations. |
| Matcher | Validate inputs, assess offers, select a coalition, allocate integer quantities, and return structured results without opening a database connection. |
| RDF input reader | Read the explicit snapshot and referenced requirements, offers, intervals, registry information, and credential records. |
| Result RDF writer | Encode assessments, provenance, a matching decision, and any candidate plan/assignments. Results are distinct from the source ontology. |
| AllegroGraph adapter | Read and persist through the native AllegroGraph Python client, preserving default-graph placement and the round's integrity. |
| Command-line application | Select an input source and snapshot, invoke the same matcher, print JSON, export RDF, and optionally persist results. |

The core matching functions are in [core.py](meal_order_matching/core.py), with data objects in [model.py](meal_order_matching/model.py). The command-line entry point is `python -m meal_order_matching`. Default AllegroGraph mode reads only; `--persist` requests database writes. Local file mode does not rewrite the authoritative RDF/XML. Generated files contain result triples, not another authoritative ontology.

## Semantic contract

Requirements come from graph objects. Capacity thresholds use exact decimal arithmetic. Offer and evidence membership is fixed by the selected input snapshot. The implementation distinguishes `Unknown`, `Unsatisfied`, and technical errors and retains the evidence needed to explain each assessment.

The first example permits one active offer per provider in a snapshot. It selects the smallest feasible provider set, then the lowest total declared capacity, with deterministic tie-breaking and integer allocation. An assignment must identify an offer in the input snapshot, the same provider as that offer, and a Step in the candidate plan under assessment.

A successful match records a candidate plan with outcome `Proposed`. It does not assert a provider commitment, reserve external capacity, or create cooking/delivery execution records. If matching-computation provenance is recorded as an Activity, that is separate from the proposed catering operations.

Malformed mandatory inputs raise validation errors before selection. They do not become fabricated `Deferred` decisions. See the [implementation notes](../docs/Implementation_Notes.md), [tests](../tests/README.md), and historical [ontology proposal](../docs/Example_2_Ontology_Proposal.md) for the detailed scope.
