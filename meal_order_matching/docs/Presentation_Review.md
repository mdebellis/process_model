# Current example: presentation review

This review covers the preserved two-round matching example and the completed confirmation/revision increment. It links the development views used to inspect the example; it is not a paper section.

## Diagram views

The editable [matching BPMN](../bpmn/Meal_Order_Matching.bpmn), [candidate collaboration BPMN](../bpmn/Meal_Order_Collaboration.bpmn) and new [lifecycle BPMN](../bpmn/Meal_Order_Lifecycle.bpmn) have SVG and PNG [previews](../bpmn/previews/). All three were imported with **bpmn-js 18.33.1** and visually inspected with zero import warnings. Source hashes are recorded in the [preview report](../bpmn/previews/import_report.json).

Edits to the two existing diagrams concern BPMNDI layout only: reroute the matching loop around its annotation; route the kitchens' readiness messages around their end events; separate the parallel gateway branches; and reposition crowded labels. Their semantic elements, conditions, identifiers and domain bindings are preserved. Their two source-digest literals are refreshed in the ontology. The separate lifecycle view adds the new Plan and planned Steps, including explicit pending and failure paths.

This is a bpmn-js viewer review. Native Camunda import, Implement settings, simulation and engine execution have not been tested. All three models remain explicitly non-executable.

## Connected knowledge-graph view

Use [query 04](../queries/04_round_2_requirements_and_satisfiers.rq) for the three complete requirement-to-assignment rows, or [query 05](../queries/05_round_2_connected_graph.rq) for Gruff. Query 05 returns **35 asserted triples and 24 nodes in one connected component**, with no parallel links between any pair of nodes. It includes the matching decision, input snapshot, requirements, order line, candidate plan, assignments, providers, offers and quantities.

These views select the canonical `Meal_Matching_Decision_Round_2`. They do not mix multiple live runs. The [query instructions](../queries/README.md) explain substituting one live decision identity. `CONSTRUCT` does not add triples to the repository; this is a selected view of existing assertions.

The revised approved plan has a second connected view: [query 07](../queries/07_revised_approved_connected_graph.rq), with **64 asserted triples, 41 nodes, one connected component and no parallel links**. [Query 06](../queries/06_lifecycle_trace.rq) presents its full lifecycle as 16 trace rows.

## Implemented behavior and remaining boundaries

The original collaboration view describes approval, confirmation, reservation and authorization obligations for the historical Round 2 candidate. Its matching result remains `Proposed`. The new lifecycle view and Python implementation add separate evidence checks, a pre-approval capacity reduction, a distinct approved Round 3 plan and explicitly synthetic completion evidence.

The lifecycle gates distinguish missing evidence from explicit refusal and evaluate exact assignment quantities, versions, issuers and time intervals. Readiness requires all approved allocations, the correct specification, explicit completion evidence and the pickup deadline. These behaviors are tested in Python; the descriptive BPMN documents them rather than executing them.

The [approved design](Confirmation_Approval_Revision_Proposal.md) supplies the minimal schema and evidence contracts; the [implementation notes](Lifecycle_Implementation.md) describe the completed trace and how to run it. No plan, diagram or synthetic trace establishes that real cooking has occurred. Transport, delivery and buyer handover are outside the agreed endpoint.

## Reproduce previews

The preview renderer is optional contributor tooling, separate from the Python matcher. From the repository root, install its pinned viewer in a disposable directory and supply that directory to the renderer. One example uses the ignored project virtual-environment directory:

```sh
python -m pip install "playwright==1.62.0"
python -m playwright install chromium
npm install --prefix .venv/bpmn-preview-tools --no-save --package-lock=false bpmn-js@18.33.1
python meal_order_matching/tools/render_bpmn_previews.py --bpmn-js .venv/bpmn-preview-tools/node_modules/bpmn-js
```

`--browser` optionally selects an existing Chromium executable, and `--output` selects a different output directory. The renderer reads the source BPMN and writes SVG/PNG previews and an import report. It does not alter BPMN, ontology or database contents. Font and browser differences can affect raster rendering; the editable XML remains the source.
