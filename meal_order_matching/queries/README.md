# Inspection queries

These SPARQL queries inspect the example in the existing default graph. Load the updated working ontology before running them in AllegroGraph or another compatible query environment. The ontology includes stable example inputs and reference results; newly exported result files become visible to repository queries only after import or explicit CLI persistence.

| Query | Purpose |
|---|---|
| [01_inputs.rq](01_inputs.rq) | Show the exact offer members of each input snapshot, their capacities/specifications/windows, and graph-supplied requirements. |
| [02_assessments_and_evidence.rq](02_assessments_and_evidence.rq) | Show the assessments used by a decision, applied tests, result categories, explanations and evidence. An assessment with several evidence objects has several rows. |
| [03_decisions_and_allocations.rq](03_decisions_and_allocations.rq) | Show deferred or proposed decisions and any candidate-plan assignments. The deferred first round remains visible with allocation columns unbound. |

Each query contains a `VALUES ?snapshot` block for the two example inputs. Edit that block to inspect one snapshot or another explicitly identified input set. Multiple runs over the same snapshot can produce separate decisions; retain the decision identifier when comparing their results.

The input query inspects all supplied offers, including unsuitable and unverified ones. The assessment query explains their eligibility. Missing evidence remains `Unknown` in the recorded assessments; it must not be interpreted as proof that the provider does not exist.

The allocation query restricts assignments to a plan documented by the selected decision, verifies the Step's plan membership, and joins the selected offer to the same provider. It does not aggregate every assignment or future offer in the shared graph.

These are inspection queries, not the coalition-selection algorithm. They support SPARQL/GraphTalker demonstrations after the data have been loaded. No query invokes a provider, reserves capacity, or starts an operation.

See the [main README](../README.md) for two-round expectations and the [implementation notes](../docs/Implementation_Notes.md) for provenance and scope.
