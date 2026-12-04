# Lavatory UI prototype: design choices and execution evidence

The first prototype should use the [paired BPMN and graph example](Figure_3_Lavatory_Design.md).
Its purpose is to let a user inspect how a collaboration was designed and explain
why a particular operational task is ready, waiting, or already underway.
This document is the implementation brief for the next UI increment; the current
repository addition supplies models, mappings, queries, and synthetic history.
It does not yet supply a running interface or a workflow controller.

## Two connected views

**Design view.** Display the Figure 3 design BPMN and a details panel for the
selected element. Resolve its file-local BPMN ID through the explicit mapping;
do not match labels or treat a diagram element as the operational object itself.
For a selected Step, show its reusable specification, project-specific Step,
supplier, intended inputs and outputs, recorded design Activity, and resulting
document or decision version. Offer navigation to the goal tree as a graph.

For the frame example, the useful questions are:

- Which goal was assigned to ExecCo?
- Which process was selected to pursue it, and where is that choice recorded?
- What are the selected process's component Steps?
- Which delivery choice was deliberately left open?
- Which later decision resolved it, and when did that decision become available?

Selecting a process from a library and manually assigning responsibility are
sufficient first editing interactions. The prototype should not imply that
supplier capability matching or process synthesis has been automated.

**Execution view.** Show the existing lavatory operational plan alongside a
selected observation time. For each task, distinguish planned work, recorded
starts and ends, precondition evaluations, and supporting evidence. Show an
unresolved or unknown result explicitly. A finished Activity and a satisfied
business postcondition are separate facts.

The current operational queries are in [queries/b2b_collaboration](../queries/b2b_collaboration/).
The new design and decision queries are in [queries/lavatory_design](../queries/lavatory_design/).
The fixed-snapshot operational queries must not be presented as arbitrary-time
queries. Any interactive time selector must apply a cutoff to every relevant
event, decision, and evidence item, including a decision linked from an earlier
deferral.

## Demonstration sequence

The following times belong to the existing fictional scenario, in UTC.

| Observation time | What the interface should explain |
|---|---|
| During design | ExecCo's process is selected. The delivery arrangement is deferred; a future resolution is not yet evidence available to the designer. |
| 3 March 2027, 09:00 | The frame has been manufactured. No completed transfer decision or receipt is yet available at this cutoff. |
| 3 March 2027, 10:00 | The coordination decision is available and transfer begins. An approved arrangement does not establish that the frame has arrived. |
| 3 March 2027, 13:05 | The correct frame receipt and other required evidence support a satisfied assembly-readiness assessment. |
| 3 March 2027, 13:15 | A separate recorded start establishes that assembly actually began. |
| 4 March 2027, 12:00 | Assembly is ongoing in the recorded scenario; completed module delivery is not fabricated. |

The first UI can replay this immutable history. To test recording new events,
create a separate synthetic run and parameterize the existing example-specific
state tests for its resources, recipient, and decision records. Do not delete
historical receipt/start assertions from the authoritative demonstration to
make an earlier state appear current.

## Write interactions for the next increment

| User action | Graph operation | Required distinction |
|---|---|---|
| Assign a supplier or select a process | Record a design Activity, its evidence, and a new decision/specification version. | Preserve the previous version and distinguish a planned assignment from actual participation. |
| Defer a choice | Record the affected planned Step and the decision to defer. | This creates an open design choice, not an Activity for unstarted work. |
| Resolve a deferred choice | Record the new decision with its proposal, outcome, time, and provenance; link it to the earlier deferral. | Resolution must be evaluated as of its own time and does not establish physical availability. |
| Record receipt | Add a receipt for the correct resource and recipient, with event time and provenance. | Receipt is evidence; it is not a manual assignment of a readiness Boolean. |
| Reassess readiness | Execute the bound State_Test and create a State_Evaluation with context, cutoff, result, explanation, and evidence. | Missing evidence is Unknown unless an explicit completeness contract supports Unsatisfied; query errors remain errors. |
| Record assembly start | Create the actual execution record with its start time, Step correspondence, and agent association. | A satisfied precondition permits the start; it does not create it automatically. |

Implement these operations as small application functions with validated inputs
and transactional writes. The UI and any later agent can call the same functions.
OWL/SWRL reasoning supplies entailments; application functions record events and
evaluate readiness. Execution-engine integration can be added after these
interactions are understood.

## Acceptance checks

1. Selecting a mapped BPMN element opens the intended specification object,
   while identifying any lavatory-specific binding separately.
2. A design decision links to its supplier/process or affected Step and its
   producing Activity; process selection alone does not show manufacture as done.
3. An earlier observation cannot see a later decision, receipt, or Activity start.
4. Decision resolution at 10:00 does not make the frame available before receipt.
5. Readiness at 13:05 does not show assembly as started before 13:15.
6. Wrong-resource or wrong-recipient receipts cannot satisfy assembly readiness.
7. Repeating an event submission does not create duplicate receipts or executions;
   a future write API needs an explicit idempotency key and conflict handling.
8. Every status explanation exposes the evidence and the completeness assumptions
   on which it depends.
