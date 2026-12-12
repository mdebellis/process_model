# Validation records

The repository has one ontology source: [process_model_with_examples.rdf](../ontologies/process_model_with_examples.rdf). Validation records document checks on this source and the earlier stages from which it was assembled.

## Meal-order lifecycle and live validation

The complete source at the lifecycle increment contains **18,531 asserted triples**.
[Lifecycle checks](meal_order_lifecycle_checks.json) record 172 passing local tests,
three BPMN views, connected graph queries and preservation of the earlier model.
[Lifecycle reasoning](meal_order_lifecycle_reasoning.json) confirms consistency,
zero unsatisfiable named classes and all ten unchanged SWRL rules.

The subsequent [live lifecycle report](meal_order_lifecycle_live_checks.json)
records the user-operated AllegroGraph 9.1.0 run on 11 December 2026. The complete
CLI result, including all 42 assessments, matches the reference; the CLI reported
successful persistence. Separate Gruff readback returned the four expected rows
for the exact live review decisions, allocations, ready quantities, authorization
and readiness. The [readback query](meal_order_lifecycle_live_results.rq) and
[connected graph query](meal_order_lifecycle_live_connected_graph.rq) select that
run. The connected view has local topology checks, but no live layout review.

The demonstration uses explicit synthetic evidence. This pilot does not exercise
real bookings, kitchens, Camunda execution or live failure/concurrency cases.
Earlier reports retain their historical counts and validation scope.

## Meal-order matching increment

The meal-order addition contains **15,772 asserted triples** in the complete source.
[Matching checks](meal_order_matching_checks.json) record 76 passing tests, the two
documented matching outcomes, three runnable inspection queries, two schema-valid
BPMN models with 43 explicit domain bindings, and preservation of the preceding
source and backup. The original Figure 3 regression checks also pass.

[Reasoning checks](meal_order_matching_reasoning.json) report consistency, zero
unsatisfiable named classes, ten unchanged SWRL rules, and no new identity merges
or specification/Activity overlap. These checks used the existing Java validators
with Pellet 2.3.1 / OWLAPI 3.4.3; this increment did not regenerate an inference
export or run a live AllegroGraph/Protégé session. The native database adapter was
tested through its client interfaces and controlled connections.

See the [meal-order README](../meal_order_matching/README.md) for installation,
local reproduction, BPMN files and the explicit evidence assumptions. Earlier
reports below retain their historical counts and validation scope.

## Current client relationship checks

The combined source contains **9,336 asserted triples**. The shared
`has_client` / `is_client_of` pair connects `Customer_Portal_Plan` to the new
fictional organization `Northstar_Retail` and `Lavatory_Collaboration_Plan`
to the existing `Aerospace_Customer`. Its domain is `p-plan:Plan` and its
range is `prov:Agent`. This does not assign work to clients or record their
participation in an execution or receipt of a deliverable.

- [Client relationship report](client_relationship_checks.json): preservation of the
  preceding 9,314-triple source, the two plan/client links and inferred inverses,
  absence of unintended client/plan types, retained named entailments, and
  unchanged Customer Portal execution-tree and Allen-graph query results.
- [Current reasoning report](client_relationship_reasoning.json): consistency,
  all inference precomputations, zero unsatisfiable named classes, all ten SWRL
  rules, and RDF/XML save/reload logical equality.
- [Current B2B query report](b2b_collaboration_queries.json): eleven demonstration
  queries (including the graph-only plan/execution comparison), ten runnable
  state tests, eight assessment replays, and the existing evidence checks.
  The goal hierarchy check now matches the saved seven-edge, goal-only query.

The source was extended without reserializing existing RDF/XML. Documentation
and validation checks were updated; visualization queries were not changed.
Reload the source and regenerate inferred data to include the client links.

## B2B collaboration addition

At this addition the combined source contained **9,314 asserted triples**. The B2B addition
preserves the preceding 7,159-triple source and all ten SWRL rules. It adds a
bounded lavatory collaboration methodology, supplier-specific plan, execution
snapshot, goals and conditions, SPARQL tests, and synthetic assessment records.
The [walkthrough](../docs/B2B_Collaboration.md) describes its scope.

- [Historical reasoning report](b2b_collaboration_reasoning.json): Protégé-compatible
  Pellet consistency, all inference precomputations, zero unsatisfiable named
  classes, complete SWRL rules, and RDF/XML save/reload logical equality.
- [Query report](b2b_collaboration_queries.json), rerun on the current source: eleven demonstration queries,
  ten runnable state tests, eight assessment replays, preconditions at each
  recorded start, required bindings, and wrong-resource/recipient/proposal
  counterexamples. A completed-delivery fixture is used only for testing.
- [Preservation report](b2b_collaboration_preservation.json): source preservation,
  naming and English annotations, primary/inverse property conventions,
  existing named entailments, and unchanged Customer Portal tree and Allen graph
  results. The SULO `contains` hierarchy remains intact; global parthood
  reflexivity is not restored.

To replay the query checks, install RDFLib and run:

```bash
python validation/validate_b2b_collaboration.py ontologies/process_model_with_examples.rdf /path/to/materialized_entailments.nt
```

The second argument is an N-Triples file containing materialized entailments
from this source, generated by a reasoner supporting the retained OWL/SWRL
rules. The script does not itself execute SWRL. The repository's older
`process_model_inferred_axioms.rdf` is not the validated B2B input and has not
been regenerated. Replace/regenerate inferred data when loading this addition.
Checks use RDFLib and Pellet, not a live AllegroGraph/Gruff session or an LLM.

## Allen graph query checks before the B2B addition

The [Allen graph report](customer_portal_allen_graph.json) checks the graph
companion, [05b_actual_allen_graph.rq](../queries/customer_portal_execution/05b_actual_allen_graph.rq),
against the unchanged ontology and the previously exported Pellet
entailments. It returns 15 existing Allen triples between six completed
actual intervals, using one member of each inverse pair. All 15 unordered
interval pairs from query 05 remain represented. The full table still
returns 30 ordered relations. No ontology triples or inference rules change.

The checks also exercise the symmetric-equality display filter and confirm
that scheduled intervals, intervals outside this execution, and ongoing
intervals without a recorded end are excluded. Verification uses RDFLib;
it does not claim a live Gruff rendering test. The walkthrough documents
Gruff's multiple-predicate lines and the link-label toggle.

## Execution query scoping checks

The [execution query report](customer_portal_execution_queries.json) checks the original five Customer Portal queries against the unchanged ontology plus named object-property and class entailments from OWLAPI 4.5.29/Pellet. Execution scoping uses materialized `sulo:hasPart` relationships instead of `hasDirectPart` property paths. Queries that include the root select it explicitly, without relying on reflexive self-links.

The revised queries return the same results as their previous versions after reasoning: 11 direct hierarchy edges, 16 plan/actual rows, 88 artifact/participant triples, five timing findings, and 30 actual Allen relation pairs. The tree keeps both root edges and displays only existing `hasDirectPart` assertions. These are RDFLib query checks over reasoner output, not a live Gruff test. The plan-decomposition path in query 02 remains separate from execution parthood.

## Parthood checks before the B2B addition

At this revision, the source contained **7,159 asserted triples**. The [parthood report](parthood_reflexivity.json) records the removal of the two `owl:ReflexiveProperty` declarations on `sulo:hasPart` and `sulo:isPartOf`, with explanatory English annotations. SULO's original descriptions remain as `skos:historyNote` values. All other logical axioms, example assertions, and ten complete SWRL rules are unchanged.

This is a deliberate subset of SULO: parthood remains transitive, with the same inverse and subproperty relationships, but global self-parthood is no longer required. This also removes the inherited self-links through `sulo:contains` and `sulo:isIn`. The ontology does not assert irreflexivity or rename SULO terms. Loading full SULO axioms alongside this module would restore reflexivity. The direct-part hierarchy used for execution visualizations is unchanged.

The comparison uses OWLAPI 4.5.29 and the Protégé Pellet implementation. It checks consistency, all seven inference precomputations, complete SWRL rules, RDF/XML round-trip preservation, and inferred relationships before and after the change. The report distinguishes removal of the four kinds of self-links from preservation of all other named object-property, class, data-property, and same-individual entailments.

Previously exported or materialized self-links remain stored assertions until removed. Regenerate inference exports from this asserted source; when testing in AllegroGraph, load into a clean repository or otherwise replace the old source and materialized results, rather than adding the corrected file to them. These checks do not operate on a live AllegroGraph repository or the user's Protégé installation.

## Customer Portal execution addition

At the execution addition, the source contained **7,158 asserted triples**, including the unchanged ten SWRL rules. The [Customer Portal execution report](customer_portal_execution.json) checks the fictional execution snapshot, preservation of the existing ontology, OWLAPI 4.5.29/Pellet parsing and reasoning, and Allen relations on completed actual intervals at that revision. The [execution walkthrough](../docs/Customer_Portal_Execution.md) describes the scenario and query expectations. All data remains in the default graph and the existing namespace.

## Historical ontology-identity checks

At the ontology-identity revision, the ontology contained **5,506 asserted triples**, including ten complete SWRL rules and the [state and goal extensions](../state_goal_extensions_review/README.md). Its ontology IRI is `https://in2use.com/process_model` (no trailing slash). Its entity namespace and `pm:` prefix remain `https://in2use.com/process_model/`; `owl:versionInfo` is `process-model-v4-2026-11-18`.

The [naming conventions](../docs/naming_conventions.md) explain the distinction between ontology identity and entity namespace. The header correction updates 54 `rdfs:isDefinedBy` references in the complete source and 49 in the review fragment. Class, property, and individual IRIs, labels, logical axioms, and query text are unchanged. The additional triple is an ontology change note.

[ontology_identity.json](ontology_identity.json) records that revision's structural, naming, reference, and query checks; [ontology_identity_reasoning.json](ontology_identity_reasoning.json) records the focused comparison with commit `8cfff5f` and its parser/reasoner results. Run `python validation/validate_naming.py` to repeat the structural/query checks; it writes the current report without overwriting the historical naming report.

## Earlier naming revision

The 175 entity IRI changes in the historical `naming_migration.tsv` map, direct English labels, retained alternative labels, and two inverse declarations moved to their primary side were introduced in the preceding 5,505-triple version. [naming_validation.json](naming_validation.json) and [naming_reasoning.json](naming_reasoning.json) remain unchanged evidence for that revision.

## Earlier namespace migration

The [namespace migration notes](../docs/namespace_migration.md), historical namespace map (`iri_migration.tsv`), and [namespace_migration.json](namespace_migration.json) describe the prior 5,299-triple revision, before the naming cleanup. Its increase from 5,294 triples consisted of four role preferred labels and one migration change note. The namespace reasoning and inline-query reports likewise describe that earlier snapshot. Clients starting with pre-unification identifiers must apply the namespace map first and then the naming map; an IRI absent from the second map keeps its unified-namespace name.

## Earlier state and RDF/XML compatibility checks

The state draft's [structural report](../state_goal_extensions_review/structural_validation.json), [query report](../state_goal_extensions_review/query_validation.json), and [Pellet report](../state_goal_extensions_review/pellet_validation.txt) record checks before the namespace migration. The query checks cover 26 parser, positive/negative query, and caller-validation cases; the ChatGPT template was syntax-checked without an LLM invocation. These reports retain their original IRIs and counts.

**RDF/XML serialization order matters for the affected SWRL parser.** Keep `rdf:type` elements first within each resource description. OWLAPI 4.5.29 can otherwise load named rules with empty bodies or heads, causing Pellet to report inconsistency despite an unchanged RDF graph. The [RDF/XML compatibility report](rdfxml_compatibility.md) documents the diagnosis, repair, and checks using the relevant parser and reasoner before the namespace migration. Its hashes, counts, and identifiers describe that corrected snapshot. The draft's earlier Pellet result describes its own loader environment and does not establish compatibility with every Protégé installation.

## Historical repository cleanup verification

[cleanup_verification.json](cleanup_verification.json) records checks on the **4,942-triple source before the state and goal extensions**: the RDF/XML was byte-identical to the prior combined source, contained ten complete SWRL rules, and retained the expected example structure. All nine query files and eight inline Figure 8 queries were executed against that asserted source. The query for inferred Allen relations returned zero rows, as expected without materialized inferences.

Those cleanup checks did not rerun Pellet or OWLAPI, or test a live Protégé or Gruff installation. The model was preserved rather than regenerated at that stage. The report is retained as historical evidence; its byte-identity and triple-count statements do not describe the current extended source.

## Historical checks

| Records | Scope |
|---|---|
| [Figure 8 reports](history/figure8/) | Rule restoration, the synthetic tender execution, temporal regression checks, query results, RDF/XML round trips, and verification of the earlier Protégé export |
| [Method Omega report](history/method_omega/validation_results.json) | The combined 4,942-triple model, methodology structure and queries, preservation of prior data and rules, and reasoning checks |

These JSON files are historical evidence. Their source filenames, absolute scratch paths, counts, ontology and entity IRIs, and references to Turtle files or inference exports describe the environments and versions tested at the time. Those references are not instructions to load another ontology and are not current repository paths or identifiers. The obsolete source snapshots and build/recovery bundles have been removed; the historical reports have not been rewritten to suggest that the original tests were rerun.

The historical RDF/XML/Turtle equivalence checks do not make Turtle a supported editing format for this project. The affected Protégé/OWLAPI route deleted named SWRL rule content when opening and saving Turtle. Maintain the ontology in RDF/XML with the declaration order described in the [compatibility report](rdfxml_compatibility.md); RDF graph equivalence alone does not verify that an OWLAPI loader preserved the rules.

The [plan notes](../docs/figure8_model_notes.md), [execution notes](../docs/figure8_execution.md), and [Method Omega notes](../docs/method_omega_notes.md) explain the modeling assumptions and the limits of the recorded checks. Historical reasoner results and GUI screenshots should not be read as verification of a reader's current installation.

