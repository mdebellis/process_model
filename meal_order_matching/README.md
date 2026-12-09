# Meal order matching

A worked example of the Collaboration Design Method (CDM): combine several kitchens' declared spare capacity to fulfill one order for identical meals, and explain how the resulting provider selection was made.

**Status: documentation and directory scaffold.** The ontology extensions are a review proposal. The matcher, AllegroGraph integration, executable tests, and SPARQL queries have not yet been added. The first implementation will focus on the ontology and matching behavior; a web interface is a later increment.

## Example 2

Nikolai Kazantsev's worked example describes an illustrative order for **900 vegetarian meals**. Restaurants offer afternoon kitchen capacity. Eligible offers must reference the required meal and cook-batch specifications, cover the required production window, and have acceptable registration and credential evidence.

The proposed matching requirements are:

- Allocate exactly **900 meals**.
- Select no more than **three distinct providers**.
- Select eligible declared capacity of at least **990 meals**, allowing 10 percent capacity headroom.
- Preserve each round's inputs, assessments, decision, and supporting evidence.

The intended demonstration has two rounds:

| Round | Eligible capacity in the supplied offers | Expected result |
|---|---:|---|
| Initial offers | 350 + 400 = **750** | No eligible coalition reaches 990; record the matching choice as deferred. |
| Rasoi offer added | 350 + 400 + 300 = **1,050** | Propose allocations of **300, 343, and 257**, totaling 900 meals. |

The 150 unallocated portions of declared capacity in the second round are headroom, not reserved capacity. Provider confirmation remains a separate requirement. Producing a candidate plan does not establish that cooking or delivery has started.

The first implementation is scoped to meals **ready for pickup**. The source document also mentions arrival by the same deadline; delivery feasibility requires additional transport and handover constraints before we can claim it. All providers, capacities, registration information, and credential evidence in this demonstration are illustrative.

## Directory guide

The following files exist in this scaffold. Each directory has a README describing its intended contents.

| Location | Purpose |
|---|---|
| [src/](src/README.md) | Planned Python matching logic, input/result objects, and AllegroGraph access. |
| [docs/](docs/README.md) | Ontology proposal, modeling decisions, and future demonstration walkthrough. |
| [tests/](tests/README.md) | Planned semantic checks and AllegroGraph integration checks. |
| [queries/](queries/README.md) | Planned SPARQL inspection and explanation queries. |
| [docs/Example_2_Ontology_Proposal.md](docs/Example_2_Ontology_Proposal.md) | Review draft of reused vocabulary, proposed additions, and the matching contract. |

## Working ontology and conventions

The working ontology is [ontologies/process_model_with_examples.rdf](../ontologies/process_model_with_examples.rdf). Schema changes and stable example data will be made in that file after the proposal is reviewed. This directory does not contain another authoritative ontology.

- Ontology IRI: `https://in2use.com/process_model`
- Entity namespace: `https://in2use.com/process_model/`
- All example data remain in the existing **default graph**.
- Local classes and individuals use `Title_Case_With_Underscores`; properties use `lower_case_with_underscores`.
- Labels use English language tags and replace underscores with spaces. Imported vocabulary retains its original IRIs.
- Preserve the existing RDF/XML structure and SWRL rules when editing the ontology.
- Preserve the distinction between reusable methodology, a project-specific Plan, and actual execution.

The separately maintained stable backup named `process_model_with_examples_12-19-26.rdf` is not the working source.

## Planned implementation

| Component | Responsibility |
|---|---|
| Knowledge graph | Represent orders, specifications, requirements, versioned offers, evidence, input snapshots, assessments, decisions, and planned assignments. |
| Python matcher | Validate the supplied inputs, assess eligibility, select a coalition, allocate quantities, and return structured results. |
| AllegroGraph Python client | Read the explicit input snapshot and persist the resulting records using the native repository API. |
| SPARQL / GraphTalker | Inspect graph objects and explain why offers were included or excluded and what changed between rounds. |
| Future web interface | Invoke the same application functions and display their results. |

The matcher will operate on ordinary Python objects containing values and IRIs. Database access will be kept in a separate module. The AllegroGraph Python client is the primary runtime database interface; RDFLib may be used for offline utilities where useful.

Repository writes and source-file edits are separate operations: writing results to AllegroGraph does not update the RDF/XML file in Git. The implementation must preserve the source ontology deliberately and record each matching round coherently in the database.

## Evidence and history

Only offers and evidence explicitly included in a matching input snapshot may influence its result. The referenced order line, specifications, requirements, intervals, and evidence versions must remain unchanged so earlier results can be reproduced.

Missing evidence is generally `Unknown`, not a claim that a provider does not exist. An explicit incompatibility can be `Unsatisfied`; a technical failure is `Evaluation_Error`. A feasible selection is `Proposed`, with commitments pending. The precise proposed vocabulary and assessment rules are in the [ontology proposal](docs/Example_2_Ontology_Proposal.md).

## Start here

1. Review the [ontology proposal](docs/Example_2_Ontology_Proposal.md), including its pickup/delivery scope and evidence assumptions.
2. Add the agreed vocabulary and illustrative inputs to the working ontology and validate preservation of the existing model.
3. Implement the matcher and the acceptance checks described in [tests/](tests/README.md).
4. Integrate reads and writes through the AllegroGraph Python client, then add the inspection queries and walkthrough.

Installation instructions, dependency versions, repository configuration, and runnable commands will be documented with the implementation. There is currently no executable entry point in this directory.

## Related work in this repository

- [Repository overview](../README.md)
- [Figure 3 coverage and mapping](../docs/Figure_3_Coverage_Mapping.md)
- [Lavatory UI prototype brief](../docs/Lavatory_UI_Prototype.md)
- [Source and design notes](docs/README.md)
