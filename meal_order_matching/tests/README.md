# Planned tests

This directory contains the acceptance plan for the meal-order example. No executable tests or passing test results are included in this scaffold. Add tests with the implementation and document their commands in the main README.

## Matching and evidence checks

| Case | Required behavior |
|---|---|
| Initial round | Recognize 750 eligible capacity against a 990 threshold; produce no selected coalition and record deferral. |
| Rasoi offer added | Recognize 1,050 eligible capacity and produce allocations of 300, 343, and 257, totaling 900. |
| Threshold boundary | Capacity exactly 990 satisfies the capacity threshold; 989 does not. Decimal arithmetic must not introduce a floating-point boundary error. |
| Compatibility | An incompatible meal specification or an offer that does not document the required cook-batch specification cannot enter the eligible coalition. |
| Time windows | Selected offers cover the required interval; dated endpoints and timezone offsets are validated. |
| Missing evidence | Missing registration or credential evidence remains Unknown; the provider is not described as nonexistent. |
| Expired credential record | Record-level validity fails. Provider eligibility still considers any other valid supplied record and the declared evidence scope. |
| Technical error | An evaluation error is reported separately from a business constraint failure. |
| Allocation integrity | Every allocated quantity is positive, allocations total the requested quantity, and no offer's capacity is exceeded. |
| Assignment identity | The assignment's agent matches the selected offer's provider, the offer belongs to the input snapshot, and the assigned Step belongs to the evaluated candidate plan. |
| Provider limit | Count distinct providers. Detect duplicate versions or overlapping offers that could double-count capacity under the first fixture's one-offer-per-provider contract. |
| Historical inputs | Adding later offers or revised specifications does not change the objects and results referenced by an earlier input snapshot. |
| Plan and execution | Successful matching produces a candidate plan and assessments; it does not assert provider commitment, reservation, cooking, or delivery. |

## AllegroGraph integration checks

Test the database integration through the native AllegroGraph Python client against an explicitly configured disposable repository. Keep the same entity namespace and default graph inside that test repository.

Verify that the integration:

- Reads only the requirements, offers, and evidence identified by the selected input snapshot.
- Preserves IRIs, numeric datatypes, timestamps, language tags, and default-graph placement.
- Writes a coherent matching round and rolls back incomplete writes on failure.
- Preserves earlier rounds and handles a repeated submission without duplicate logical results.
- Allows the inspection queries to retrieve the recorded inputs, assessments, decisions, allocations, and provenance.

These checks supplement tests of the ordinary Python matching functions; offline tests alone do not establish that the AllegroGraph integration works.

Ontology edits will also require the repository's applicable preservation, parsing, and reasoning checks. The [ontology proposal](../docs/Example_2_Ontology_Proposal.md) supplies the semantic contract those edits must implement.
