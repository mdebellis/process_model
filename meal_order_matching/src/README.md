# Python source

This directory is reserved for the meal-order matching implementation. No Python modules or executable entry point are included in the initial scaffold.

## Planned organization

The implementation can use a `meal_order_matching` package beneath this directory. The following are proposed modules, not files already supplied:

| Module | Responsibility |
|---|---|
| `models.py` | Typed inputs and outputs carrying requirement values, offer and evidence IRIs, assessments, and candidate allocations. |
| `matching.py` | Database-independent validation, eligibility checks, coalition selection, and integer allocation. |
| `allegrograph_store.py` | Read an explicit input snapshot and write assessment, decision, and plan records through the AllegroGraph Python client. |
| `application.py` | Coordinate a matching round and expose operations reusable by a command-line runner and a future web interface. |

Keep the responsibilities separate without adding a general-purpose framework. The matcher should return results to the application; it should not open database connections or edit the ontology file itself.

## Input and output contract

Implement the [ontology proposal](../docs/Example_2_Ontology_Proposal.md) once its design is accepted. Read requirements and exact input memberships from graph objects. Preserve the distinction between missing evidence, a known constraint violation, and a technical error.

Use exact decimal arithmetic for capacity thresholds. Allocate integer meal counts and validate all assignments against their selected offers and candidate plan.

The application will persist each round's records coherently, preserve prior rounds, and avoid duplicate results on an accidental retry. A database transaction records the matching result; it does not reserve a kitchen's capacity outside the database.

Refer to [tests/](../tests/README.md) for planned acceptance checks and the [main README](../README.md) for the current implementation status.
