# Meal order matching

A worked example of the Collaboration Design Method (CDM): combine several kitchens' declared spare capacity to fulfill one order for identical meals, and explain how the provider selection was made.

**[Explore all three rounds in a browser](docs/Interactive_Demo.md)**. Choose a kitchen to inspect the evidence, follow the rejected proposal through revision and approval, or take a connected SPARQL query into Gruff. From the repository root, run `python -m pip install -e "meal_order_matching[ui]"` and `python -m meal_order_matching.ui`. Open [the local app](http://127.0.0.1:5050/). The same interface supports a portable offline copy and an optional AllegroGraph connection.

The implementation combines the process ontology, a deterministic Python matcher, a command-line interface, a native AllegroGraph adapter, inspection queries, and descriptive BPMN models. The scenario and its evidence are illustrative. A user-operated Windows/AllegroGraph 9.1.0 pilot passed all 346 source timestamp checks after correcting the reader's handling of returned timezone text. Both live matching rounds then matched the reference, including all 67 assessments, and reported successful persistence. A separate WebView query retrieved the expected four rows for those exact live decisions and assignments. See the [live check report](../validation/meal_order_matching_live_checks.json) and [timestamp investigation](docs/AllegroGraph_Timestamps.md).

The completed [lifecycle example](docs/Lifecycle_Implementation.md) adds provider confirmation, reservation evidence, a distinct approved Plan, a capacity revision and an explicitly synthetic trace to **meals ready for pickup**. The user-operated AllegroGraph 9.1.0 lifecycle run passed on 11 December 2026: its complete CLI result, including all 42 assessments, matches the reference after normalizing run identities and calculation metadata. The CLI reported successful persistence, and a separate Gruff query retrieved the expected four rows for the exact live decisions, allocations, ready quantities, authorization and readiness. See the [lifecycle live check report](../validation/meal_order_lifecycle_live_checks.json).

The lifecycle increment passed **172 local tests**. Pellet/OWLAPI found the complete ontology consistent, with no unsatisfiable named classes; all ten original SWRL rules remain unchanged. Three BPMN views pass schema/binding checks and bpmn-js import with zero warnings, and their rendered layouts were visually reviewed. See the [increment checks](../validation/meal_order_lifecycle_checks.json), [reasoning report](../validation/meal_order_lifecycle_reasoning.json) and [previews](bpmn/README.md). Native Camunda execution has not been tested.

## Demonstration

For Windows with an existing local AllegroGraph repository and GraphTalker reader, use the [one-command launcher](docs/Interactive_Demo.md#one-command-windows-launch-with-graphtalker). **Context Graph** copies a cumulative SPARQL query for Gruff. **Ask the graph** supports follow-ups across rounds.

The UI branch passed **244 local tests**. In separate live checks, GraphTalker identified the Round 1 shortfall of 240 meals and Gruff displayed all three context graphs. Chromium checks used a simulated service for formatted answers and session behavior. The launcher was syntax-checked only.

The working ontology omits seven historical OWL-Time examples and twelve dates. All ten SWRL rules passed the OWLAPI and Pellet checks. Existing AllegroGraph repositories retain their previously loaded data.

The order requests **900 identical vegetarian meals**, ready for pickup by **18:00**, at the end of the required kitchen-production window, 15:00–18:00 on the illustrative date **10 March 2027, UTC+05:30**. The input snapshots represent information supplied at 12:00 and 12:30 that day.

The graph supplies the required item and process specifications, production interval, credential type, 10 percent capacity buffer, and maximum of three providers. Python evaluates those inputs and records the result.

| Input snapshot | Eligible declared capacity | Expected decision and allocation |
|---|---:|---|
| `Meal_Matching_Inputs_Round_1` | Spice Garden 350 + Udupi Kitchen 400 = **750** | `Deferred`: no eligible coalition reaches the **990** capacity threshold. |
| `Meal_Matching_Inputs_Round_2` | The same offers plus Rasoi Collective 300 = **1,050** | `Proposed`: Spice Garden **300**, Udupi Kitchen **343**, Rasoi Collective **257**; total **900**. |

Trattoria's meal specification is incompatible. Cloud Kitchen's required credential evidence is missing. Ghost Kitchen has no supplied positive registry or credential evidence. Missing evidence remains `Unknown`; it does not establish that an organization does not exist.

The second round's 150 unallocated portions of declared capacity are headroom. They are not reserved. The result is a candidate operational plan; provider confirmation, physical availability, cooking and delivery require separate evidence. This example checks capacity matching for meals ready for pickup. It does not establish transport or delivery feasibility.

The checked-in [result report](docs/Example_2_Results.json) records both reference rounds, their assessments, and the time the computation was performed. That timestamp is separate from the synthetic scenario dates.

The extended [lifecycle report](docs/Lifecycle_Results.json) preserves these results, records Rasoi reducing capacity from 300 to 250 before approval, and produces revised allocations **315 / 360 / 225**. Separate positive provider responses and reservation evidence for exactly 900 meals support coordinator approval. Explicit fictional authorization, cooking and ready reports then satisfy the pickup-readiness check. The extra 100 units of declared capacity remain unreserved.

## Run locally

Run these commands from the repository root with the Python version required by [pyproject.toml](pyproject.toml). A virtual environment is recommended.

```sh
python -m pip install -e "meal_order_matching[offline,test]"
python -m meal_order_matching --ontology ontologies/process_model_with_examples.rdf --snapshot Meal_Matching_Inputs_Round_1 --output meal_order_matching/output/round_1.ttl
python -m meal_order_matching --ontology ontologies/process_model_with_examples.rdf --snapshot Meal_Matching_Inputs_Round_2 --output meal_order_matching/output/round_2.ttl
python -m pytest meal_order_matching/tests
```

Each matching command prints a JSON summary and writes the generated result triples in N-Triples syntax, which is also valid Turtle. The output is a result addition, not a replacement ontology. The command does not edit the source RDF/XML or automatically import results into AllegroGraph.

Use a new output path on each run: the CLI refuses to replace an existing file. Use `python -m meal_order_matching --help` for the complete interface. A run receives a unique identity by default. `--run-name` supplies an explicit identity, and `--evaluated-at` supplies an assessment timestamp for a controlled reproduction. The assessment time is distinct from the input snapshot's as-of time.

## Use AllegroGraph

The primary runtime database interface is the **AllegroGraph Python client**. Install the adapter dependency with:

```sh
python -m pip install -e "meal_order_matching[agraph]"
```

Set `AGRAPH_HOST`, `AGRAPH_PORT`, `AGRAPH_USER`, `AGRAPH_PASSWORD`, and `AGRAPH_REPOSITORY` in your environment. The default catalog is the root catalog and the default protocol is HTTP. Use `AGRAPH_CATALOG` and `AGRAPH_PROTOCOL` to override them. Keep credentials out of Git.

### First load into a new or empty repository

**Skip this step if you already have the demo loaded.** Check that `AGRAPH_REPOSITORY` names the intended demo repository, for example `meal_order_matching`. From the project root, run the [initializer](../initialize_meal_demo.py) once with an account that can write to that repository and create it if needed.

```sh
python initialize_meal_demo.py
```

The script checks all graphs for existing statements and stops if it finds any. It loads the working RDF/XML into the default graph in one transaction. Run it with no other writers active. A failed import can leave a newly created repository empty. If the commit status is unknown, inspect the repository in WebView before retrying.

### Run against an existing repository

The matching commands and browser app use an existing repository. For an older demo that only has the original two rounds, see the [lifecycle upgrade instructions](docs/Lifecycle_Implementation.md).

```sh
python -m meal_order_matching --agraph --snapshot Meal_Matching_Inputs_Round_1 --output meal_order_matching/output/agraph_round_1.ttl
python -m meal_order_matching --agraph --snapshot Meal_Matching_Inputs_Round_2 --output meal_order_matching/output/agraph_round_2.ttl
```

These commands read the repository and export local results. Add **`--persist`** only when the result should also be recorded in the configured repository. Persistence uses the existing default graph; it does not clear the repository or upload the ontology automatically. Each round's evaluations, decision and candidate-plan records are written as one coherent result. A database write does not reserve a provider's external capacity.

The local result file is prepared before a database write. If an error occurs, inspect the JSON error's `persistence_status` and `output` fields before retrying: a connection error can leave the write unconfirmed or occur after a confirmed commit.

The adapter's local tests exercise its contract with controlled connections, including explicit default-graph scope and datetime offset reconstruction. The user-operated live pilot also verified source timestamps and both matching outcomes; its CLI reports confirm successful commits. The [read-only pilot query](../validation/meal_order_matching_live_results.rq) retrieved the expected four rows for those exact run identities in WebView. Broader live failure/rollback and concurrency testing remains outside that pilot. See [tests/](tests/README.md), the [timestamp investigation](docs/AllegroGraph_Timestamps.md), and the [implementation notes](docs/Implementation_Notes.md).

## Files and responsibilities

| Location | Contents |
|---|---|
| [src/](src/README.md) | Python matching logic, graph input/output, native AllegroGraph access, and CLI. |
| [docs/](docs/README.md) | Original proposal, implementation decisions, and demonstration notes. |
| [tests/](tests/README.md) | Matcher, graph-contract, and integration checks. |
| [queries/](queries/README.md) | Inputs, assessment evidence, decisions and allocations. |
| [bpmn/](bpmn/README.md) | Three descriptive process views, rendered previews and explicit domain bindings. |
| [lifecycle/](lifecycle/README.md) | Reviewed schema, scoped evidence fixtures, synthetic trace templates and an import addition for the existing repository. |

The matcher operates on ordinary Python objects containing values and IRIs. It does not open database connections. The adapter reads only the offers and evidence named by the selected input snapshot, then records the returned results. RDFLib supports local RDF loading and output inspection; it is not interposed between the native client and AllegroGraph.

## Working ontology and history

The working ontology is [ontologies/process_model_with_examples.rdf](../ontologies/process_model_with_examples.rdf). It contains the schema and stable demonstration data.

- Ontology IRI: `https://in2use.com/process_model`
- Local entity namespace: `https://in2use.com/process_model/`
- All example assertions use the existing default graph.
- Preserve RDF/XML structure, existing SWRL rules, imported IRIs, and the distinction between methodology, a particular Plan, and actual execution.

Inputs are immutable versions: the order line, specifications, offers, requirements, intervals and evidence used by an earlier round remain unchanged. A new offer or revision belongs to a new input snapshot. Decisions refer to their exact snapshot and assessments, and selected assignments identify their offer versions.

Writing runtime results to AllegroGraph does not update the RDF/XML file in Git. Changes to the working source are deliberate, validated repository changes.

With the offline and test dependencies installed, check that the reference report and the marked result/BPMN block reproduce from the current inputs:

```sh
python meal_order_matching/tools/materialize_demo.py --check
```

The contributor utility regenerates those two outputs when run without `--check`; it preserves the rest of the RDF/XML byte for byte. Its BPMN RDF fragments are generation inputs, not separate authoritative ontologies. The working RDF/XML remains the source loaded into AllegroGraph.

## Lifecycle run and next work

After updating the source, reproduce the synthetic lifecycle locally:

```sh
python -m meal_order_matching.lifecycle_demo --ontology ontologies/process_model_with_examples.rdf --output meal_order_matching/output/lifecycle_run_1.ttl
```

See the [lifecycle instructions](docs/Lifecycle_Implementation.md) for adding the new resources to the existing AllegroGraph repository, using `--agraph`/`--persist`, and inspecting the complete trace in Gruff. The [approved design](docs/Confirmation_Approval_Revision_Proposal.md) is retained as design history.

The agreed presentation, confirmation/approval and revision increment is implemented through a synthetic readiness result, with the live lifecycle run and selected-record database readback now verified. The example is ready to support paper-section drafting. Final figure selection can use the existing previews and connected queries. Camunda implementation, simulation and testing remain a subsequent learning exercise. Deterministic BPMN import/export and a GUI also remain subsequent work, adding construct coverage only when an example needs it.

## Related material

- [Implementation notes](docs/Implementation_Notes.md)
- [Lifecycle implementation and run instructions](docs/Lifecycle_Implementation.md)
- [Original ontology proposal](docs/Example_2_Ontology_Proposal.md)
- [Figure 3 coverage and mapping](../docs/Figure_3_Coverage_Mapping.md)
- [Earlier UI prototype brief](../docs/Lavatory_UI_Prototype.md)
- [Source notes](docs/README.md#scenario-sources)
