# Planned inspection queries

This directory is reserved for SPARQL queries that inspect and explain the meal-order example. No executable query files are included in the scaffold; their vocabulary must follow the reviewed ontology implementation.

The initial query set should answer:

| Question | Graph objects to inspect |
|---|---|
| What did this round consider? | Input snapshot, order line, requirements, exact offer versions, and evidence membership. |
| Why was an offer eligible or excluded? | Offer assessments, applied tests, result categories, explanations, and evidence. |
| Why was the initial choice deferred? | Eligible supplied capacity, required threshold, and the first matching decision. |
| Which kitchens were selected and for how much? | Candidate plan, planned Steps, assignments, selected offers, and quantities. |
| What changed between rounds? | Input memberships, new assessments, decisions, and any resolution link. |
| What remains unconfirmed? | The boundary between proposed assignments and any separately recorded commitments or operational evidence. |

Queries must be scoped to the specified input snapshot, candidate plan, or decision. They must not mix all offers, assignments, or future evidence present in the shared default graph. Missing evidence must not silently become a false business assertion.

Use ordinary SELECT queries for tables and CONSTRUCT queries where a graph view is useful. GraphTalker demonstrations can reuse these graph relationships after they are implemented and checked.

Coalition selection and allocation belong to the Python matcher. These queries explain its recorded inputs and results. See the [main README](../README.md) and [ontology proposal](../docs/Example_2_Ontology_Proposal.md).
