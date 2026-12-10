# Meal order matching

A worked example of the Collaboration Design Method (CDM): combine several kitchens' declared spare capacity to fulfill one order for identical meals, and explain how the provider selection was made.

The implementation combines the process ontology, a deterministic Python matcher, a command-line interface, a native AllegroGraph adapter, inspection queries, and descriptive BPMN models. The scenario and its evidence are illustrative. A user-operated Windows/AllegroGraph 9.1.0 pilot passed all 346 source timestamp checks after correcting the reader's handling of returned timezone text. Both live matching rounds then matched the reference, including all 67 assessments, and reported successful persistence. A separate WebView query retrieved the expected four rows for those exact live decisions and assignments. See the [live check report](../validation/meal_order_matching_live_checks.json) and [timestamp investigation](docs/AllegroGraph_Timestamps.md).

Validation passed **95 local tests**. Pellet/OWLAPI found the complete ontology consistent, with no unsatisfiable named classes; all ten original SWRL rules remain unchanged and parse successfully. The BPMN files pass schema and native-reader checks with zero import warnings. See the [check report](../validation/meal_order_matching_checks.json) and [reasoning report](../validation/meal_order_matching_reasoning.json). Visual review in a BPMN modeler has not been performed.

## Demonstration

The order requests **900 identical vegetarian meals**, ready for pickup after the required kitchen-production window, 15:00–18:00 on the illustrative date **10 March 2027, UTC+05:30**. The input snapshots represent information supplied at 12:00 and 12:30 that day.

The graph supplies the required item and process specifications, production interval, credential type, 10 percent capacity buffer, and maximum of three providers. Python evaluates those inputs and records the result.

| Input snapshot | Eligible declared capacity | Expected decision and allocation |
|---|---:|---|
| `Meal_Matching_Inputs_Round_1` | Spice Garden 350 + Udupi Kitchen 400 = **750** | `Deferred`: no eligible coalition reaches the **990** capacity threshold. |
| `Meal_Matching_Inputs_Round_2` | The same offers plus Rasoi Collective 300 = **1,050** | `Proposed`: Spice Garden **300**, Udupi Kitchen **343**, Rasoi Collective **257**; total **900**. |

Trattoria's meal specification is incompatible. Cloud Kitchen's required credential evidence is missing. Ghost Kitchen has no supplied positive registry or credential evidence. Missing evidence remains `Unknown`; it does not establish that an organization does not exist.

The second round's 150 unallocated portions of declared capacity are headroom. They are not reserved. The result is a candidate operational plan; provider confirmation, physical availability, cooking and delivery require separate evidence. This example checks capacity matching for meals ready for pickup. It does not establish transport or delivery feasibility.

The checked-in [result report](docs/Example_2_Results.json) records both reference rounds, their assessments, and the time the computation was performed. That timestamp is separate from the synthetic scenario dates.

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

Configure `AGRAPH_HOST`, `AGRAPH_PORT`, `AGRAPH_USER`, `AGRAPH_PASSWORD`, and `AGRAPH_REPOSITORY`; `AGRAPH_CATALOG` and `AGRAPH_PROTOCOL` are optional. Supply credentials through the environment, not files committed to this repository. Load the updated working ontology into the intended repository before running the example.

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
| [bpmn/](bpmn/README.md) | Two descriptive process views and their explicit domain bindings. |

The matcher operates on ordinary Python objects containing values and IRIs. It does not open database connections. The adapter reads only the offers and evidence named by the selected input snapshot, then records the returned results. RDFLib supports local RDF loading and output inspection; it is not interposed between the native client and AllegroGraph.

## Working ontology and history

The working ontology is [ontologies/process_model_with_examples.rdf](../ontologies/process_model_with_examples.rdf). It contains the schema and stable demonstration data. The separately maintained `process_model_with_examples_12-19-26.rdf` backup is not the working source.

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

## Next work

Complete and inspect this example before extending the toolchain. The next converter increment should support only the BPMN constructs required by the examples, adding coverage when a concrete case needs it. Build and validate deterministic import/export before starting the GUI. The current BPMN files are descriptive models; they are not evidence of executable Camunda workflows or a completed general-purpose converter.

## Related material

- [Implementation notes](docs/Implementation_Notes.md)
- [Original ontology proposal](docs/Example_2_Ontology_Proposal.md)
- [Figure 3 coverage and mapping](../docs/Figure_3_Coverage_Mapping.md)
- [Earlier UI prototype brief](../docs/Lavatory_UI_Prototype.md)
- [Source notes](docs/README.md#scenario-sources)
