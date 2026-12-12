# Documentation

Start with the [implementation notes](Implementation_Notes.md) for the implemented scope, the two-round demonstration, evidence handling, validation limits, and subsequent converter work. The [main README](../README.md) supplies installation and run commands.

The generated [Example 2 result report](Example_2_Results.json) contains both reference decisions, allocations and assessments. Its computation timestamp is distinct from the synthetic scenario's as-of and production dates. Check its reproducibility with `python meal_order_matching/tools/materialize_demo.py --check` from the repository root after installing the offline and test dependencies.

The later [live AllegroGraph check report](../../validation/meal_order_matching_live_checks.json) records the user-operated timestamp verification and corrected matching runs. It is separate from the reproducible offline reference report. The [pilot query](../../validation/meal_order_matching_live_results.rq) retrieves only those live decisions and assignments.

The [Example 2 ontology proposal](Example_2_Ontology_Proposal.md) is the historical design draft. Its vocabulary and assessment contract guided the implementation. Preserve that history and record implementation decisions in the notes rather than silently rewriting the original proposal.

The [lifecycle implementation](Lifecycle_Implementation.md) completes the approved confirmation, reservation, plan approval and revision increment through a synthetic meals-ready-for-pickup trace. The [approved design](Confirmation_Approval_Revision_Proposal.md) records the vocabulary and evidence contracts; [Lifecycle_Results.json](Lifecycle_Results.json) contains the generated reference results. Paper writing and Camunda execution setup remain subsequent work.

The [lifecycle live check report](../../validation/meal_order_lifecycle_live_checks.json) records the successful user-operated AllegroGraph run, complete reference comparison including 42 assessments, and four-row Gruff readback. Its [readback query](../../validation/meal_order_lifecycle_live_results.rq) and [connected graph query](../../validation/meal_order_lifecycle_live_connected_graph.rq) select the exact live run rather than the preloaded reference records.

The [presentation review](Presentation_Review.md) links all three BPMN previews and connected Gruff queries and distinguishes the preserved original candidate view from the new lifecycle view.

## Scenario sources

The example is based on materials supplied by Nikolai Kazantsev:

- **Applying the Collaboration Design Method to Open Networks: Three Examples**, supplied as `CDM on Open Networks  Three Worked Examples.docx`; particularly Example 2, “Idle afternoon kitchen capacity.”
- **CDM Matchmaker Prototype.py**, an illustrative Python prototype of kitchen matching and freight-route checks.

The source attachments are not reproduced here. Their sample providers and capacities are illustrative. Calendar dates, version identities, and structured evidence records added for this implementation are demonstration choices, not verified facts about real businesses. The source's inconsistent pickup and arrival deadlines are resolved for this increment by limiting the claim to meals ready for pickup.

The related manuscript is already in the repository: [A Collaboration Design Method for B2B platforms — preprint](../../docs/A%20Collaboration%20Design%20Method%20for%20B2B%20platforms_preprint.pdf).

## Project context

- [Working ontology](../../ontologies/process_model_with_examples.rdf)
- [Meal-order BPMN views](../bpmn/README.md)
- [Inspection queries](../queries/README.md)
- [Tests and verification limits](../tests/README.md)
- [Figure 3 coverage and mapping](../../docs/Figure_3_Coverage_Mapping.md)
- [Earlier UI design brief](../../docs/Lavatory_UI_Prototype.md)

The earlier UI brief remains design context. No meal-order GUI is supplied. The next conversion work follows the implemented examples and precedes interface work.
