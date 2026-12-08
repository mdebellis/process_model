# Figure 3 and the lavatory collaboration: BPMN and graph objects

This increment connects the paper's collaboration-design method to the existing
lavatory example. The BPMN models describe the design, operational, and
coordination views; graph objects identify their elements and connect selected
elements to the ontology's reusable Steps and project-specific objects.
The worked example makes the distinction between a deferred design choice,
a recorded coordination outcome, and evidence of actual resource availability
visible to queries.

The source is **A Collaboration Design Method for Manufacturing Supply Chains**,
particularly Figure 3, the lavatory decomposition in Figure 4 (captioned
"Figure 0.4" in the supplied manuscript), and Table 3. This is a bounded
interpretation for discussion. It does not claim that the paper specifies every
condition, decision record, or execution event used in our example.

The supplied `12-4-26.doc` was byte-identical to the earlier uploaded DOC, and
its text matched the repository PDF apart from extraction and layout differences.
This increment therefore expands coverage of the supplied method; it is not a
correction prompted by a verified manuscript revision.

## Files and the three views

The [Figure 3 coverage cross-reference](Figure_3_Coverage_Mapping.md) maps the
paper's boxes to exact BPMN and graph identities, including the remaining
domain bindings and output-producer choices. Its
[complete element inventory](Figure_3_Element_Mapping.csv) is checked against
the canonical BPMN files and the authoritative ontology.

| View | Editable BPMN | Purpose |
|---|---|---|
| Collaboration design | [Figure_3_Design.bpmn](../BPMN/figure3/Figure_3_Design.bpmn) | Decompose goals, assign suppliers, choose processes, and revisit design decisions where necessary. |
| Operations | [Figure_3_Operations.bpmn](../BPMN/figure3/Figure_3_Operations.bpmn) | Distinguish selecting a process from performing it, and check that the required resources are ready. |
| Coordination | [Figure_3_Coordination.bpmn](../BPMN/figure3/Figure_3_Coordination.bpmn) | Describe decisions and coordination work that may establish readiness. |

The [BPMN mapping notes](../BPMN/figure3/README.md) and
[element mapping](../BPMN/figure3/element_mapping.json) identify the connections
between diagram elements and graph objects. The existing
[B2B collaboration walkthrough](B2B_Collaboration.md) explains the operational
plan, manufactured frame, transport decision, receipt, and readiness assessments.
All examples continue to use `https://in2use.com/process_model/` in the default
graph of [process_model_with_examples.rdf](../ontologies/process_model_with_examples.rdf).

The three diagrams are related views of Figure 3, not three successive workflow
instances. A diagram element has its own identity in the graph. Its link to a
reusable Step means that the element represents that specification concept;
a separate example binding identifies a corresponding object in the lavatory
plan. A generic diagram element is not silently made identical to a
project-specific Step.

## Design specifications and their execution evidence

The design example is supplied as
[lavatory_design_example.ttl](../ontologies/additions/lavatory_design_example.ttl)
and incorporated into the complete ontology. It adds a project-specific
`Lavatory_Design_Plan` and a separate synthetic `Lavatory_Design_Execution`.
The design trace illustrates work done to specify the collaboration; it is
separate from `Lavatory_Collaboration_Execution`, which illustrates manufacture,
transfer, and assembly.

| Object | Role |
|---|---|
| `Collaboration_Design_Methodology` | The existing reusable T1–T5 method. |
| `Lavatory_Design_Plan` | Planned application of those design decisions to this collaboration. |
| `Lavatory_Design_Execution` | Synthetic evidence of the design work performed in the example. |
| `Exec_Co_Process_2` | A reusable process specification reflecting the four steps shown in the paper's Figure 4. |
| `Lavatory_Collaboration_Specification_V2` | A document version recording the design result, including a deliberately deferred delivery choice. |
| `Lavatory_Frame_Delivery_Deferral_Decision_V1` | The recorded decision to leave the delivery arrangement open. |
| `Lavatory_Frame_Transfer_Decision_01` | The existing later approval of a particular transfer arrangement. |

The design steps use planned input/output Variables. Actual documents and
decision records correspond to those Variables; their generation and use belong
to the execution trace. A document describing a process specification is a
different object from the specification it documents. Document versions preserve
the evidence of what was recorded at a particular stage without treating a
later design as if it had always existed.

The example follows all five design decisions to expose their relationships.
That example choice does not make T4 and T5 mandatory parts of every application
of the methodology. Nor does selecting `Exec_Co_Process_2` create actual
executions of its four internal steps: the existing operational trace retains
its coarser Make Frame activity.

## What the paper's T1–T5 mean in this example

| Paper decision | Concrete lavatory interpretation | Boundary |
|---|---|---|
| T1: Decompose goals | Supplying the branded lavatory requires the lavatory and its transport cover. The lavatory requires frame, electrical system, water system, and mirror. | A goal decomposition does not itself execute work or prove achievement of the parent goal. |
| T2: Assign subgoals to suppliers | TurboCo plans the frame; ExecCo is assigned its manufacture. | Responsibility is distinct from evidence that an organization actually participated in an Activity. |
| T3: Operationalize subgoals | Select an appropriate process from ExecCo's process library for Make Frame. | A selected process describes how to pursue a goal; selection is not completion of that process. |
| T4: Decompose a process, when needed | Examine a chosen process's component steps when its governance, capacity, or delivery requirements need more detailed treatment. | Table 3 explicitly makes this optional. Every selected process need not be decomposed further. |
| T5: Leave a discretionary decision, when needed | Leave the specific delivery arrangement open until the relevant capacity and circumstances are known. | Table 3 explicitly makes this optional. Deferral records an unresolved choice; it does not authorize an unspecified transfer. |

Figure 3 displays the broad T1–T5 progression. Its detailed algorithm discussion
assumes that goal decomposition and supplier assignment have already taken
place. The overview is therefore a guide to related design decisions, not a
requirement to repeat T1 and T2 every time a delivery arrangement changes.
Similarly, the review return to T1 is shorthand for revisiting affected design
decisions. It does not require discarding acceptable work or repeating the
entire methodology.

The current BPMN overview retains the paper-oriented serial presentation of
T1–T5. Optionality is documented; it is not yet expressed as executable bypass
branches. The graph preserves those diagram sequence flows without turning
them into universal precedence axioms on the reusable methodology Steps.

## Walk through one frame delivery

Start with the goal and supplier assignment, then inspect the selected process
and any choice deliberately left open. The paper's Figure 4 shows ExecCo's
Process 2 as Source Component, Assemble Frame, Test Frame, and Deliver Frame.
It also shows logistics processes for storage and transport, with some actions
left delayed. These provide the source example for deferred delivery planning.

The existing operational example uses a coarser Make Frame step, followed by
Coordinate Frame Transfer and Transfer Frame. These are compatible abstraction
levels, but the coarse step is not evidence that every internal activity in
Figure 4 has been represented or executed. The operational example's proposed
transport, approval, timestamps, receipt, and execution history are synthetic
additions. The paper does not report those events.

Follow three separate questions:

1. **Has the delivery arrangement been decided?** A recorded deferral leaves
   the choice open. A later decision can identify a particular approved
   arrangement and the proposal or evidence used to reach it.
2. **Has the frame actually arrived?** An approved arrangement is insufficient.
   Inspect the transfer Activity and receipt for the correct frame and recipient.
3. **Can assembly begin, and has it begun?** Receipt can contribute to a
   satisfied readiness test. The other required components must also be
   available. A separate Activity start records that assembly actually began.

This separation is the useful UI foundation: a user should be able to see an
open choice, the evidence supporting its resolution, and the remaining physical
work without confusing one with another. It also preserves the distinction
between methodology, a project plan, and actual execution.

## Run the demonstration queries

Load the updated complete ontology using the established reasoning and export
workflow. The new [lavatory design queries](../queries/lavatory_design/) operate
on the same graph as the existing B2B queries. Some type checks use inferred
class membership, so use the reasoned/materialized graph when following the
whole sequence.

| Order | Query | What to inspect |
|---|---|---|
| 1 | [01_design_execution.rq](../queries/lavatory_design/01_design_execution.rq) | Five completed synthetic design Activities and their generated records. There are six result rows because the T5 Activity generates both the deferral record and specification V2. |
| 2 | [02_process_selection.rq](../queries/lavatory_design/02_process_selection.rq) | The frame goal, ExecCo assignment, Process 2 selection, and the requirements/profile records consulted. The rationale records a manual choice; it is not the output of automated capability matching. |
| 3 | [03_process_2_graph.rq](../queries/lavatory_design/03_process_2_graph.rq) | The four reusable Process 2 Steps and their three transitions. Use Gruff's visual graph view to inspect the decomposition. |
| 4 | [04_deferral_history.rq](../queries/lavatory_design/04_deferral_history.rq) | The delivery deferral at three cutoffs. No qualifying resolution is recorded at 24 February, 12:00 UTC or 3 March, 09:00 UTC. The existing approval is visible at 3 March, 10:00 UTC. |
| 5 | [05_design_evidence_graph.rq](../queries/lavatory_design/05_design_evidence_graph.rq) | The design outputs, source evidence, generation Activities, documented specifications, and later resolution link. |
| 6 | [10_readiness_history_graph.rq](../queries/b2b_collaboration/10_readiness_history_graph.rq) | The separate operational story: frame and assembly readiness before and after transfer. |

The deferral-history query filters the later decision by its generation time
and its Activity's completion time. A static link to that later decision must
not make it appear resolved at an earlier cutoff. "No resolution recorded"
describes the available evidence; it does not prove that an unrecorded decision
could not have occurred. The approval at 10:00 still does not prove receipt:
the existing trace records completion of the frame transfer at 13:00 and the
subsequent readiness assessments at 13:05.

## Reading the BPMN annotations

Bracketed notes follow the [annotation conventions](bpmn_annotation_conventions.md).
`Comment:` explains the model; `Goal:`, `Precondition:`, and `Postcondition:`
identify specification concepts when their semantic IRIs are supplied.
`Trigger:` explains or binds a native BPMN event definition. The prefix alone
does not turn prose into an executable test or a runtime event subscription.

For example, "Recorded outcome does not guarantee resource availability" is a
comment explaining why the operational view checks readiness again. It does
not add an extra task or assert that a state is satisfied. Native sequence
flows, gateway conditions, events, and call relationships retain their own BPMN
meaning and are represented separately from those explanatory notes.

## Coverage and remaining examples

| Source material | Treatment |
|---|---|
| Figure 1: Design Science Research | Context for how the researchers developed and evaluated the method. It is not a supply-chain execution workflow that must be implemented before a UI prototype. |
| Figure 2: Generic BOM goal tree | The ontology has goal types and a concrete lavatory goal hierarchy. The hierarchy expresses decomposition, not an automatic rule that all child goals imply the parent's achievement. |
| Figure 3: Design, operations, coordination | Paired BPMN and graph representations make the views and their selected semantic bindings inspectable. This is not a generalized executable implementation of the algorithm. |
| Figure 4 and Table 3: Lavatory collaboration | The frame-delivery slice connects supplier responsibility, process choice, an open coordination choice, and operational readiness. The entire component and process-library structure is not claimed to be complete. |
| Flow dependency | The existing example follows a frame from manufacture through an approved transfer to receipt and assembly readiness. |
| Shared-input coordination | A separate allocation example is still needed to show two consumers competing for the same limited resource. |
| Shared-output coordination | A separate iterative collaboration example remains to be developed. The paper explicitly says that this dependency is not included in its lavatory example. |

The paper uses **shared input** in two ways that need clarification. Its generic
definition concerns multiple consumers requiring the same resource, with
mechanisms such as bidding, voting, or choice. Parts of the lavatory discussion
use the term while describing integration of different components or designs.
Requiring a frame and a water system for one assembly is not, by itself,
competition for one scarce resource. The current example treats the former as
joint readiness requirements; a future allocation example should make the
competing consumers and shared resource explicit.

A shared-output example could model an artifact passed between suppliers over
several revisions. It should be identified as a synthetic illustration of the
paper's generic mechanism, with distinct versions and production activities,
rather than presented as an event from the paper's lavatory case.

The paper's MakePart abstraction omits interdependent material inputs from other
suppliers. It does not justify a global ontology rule that manufacturing has no
inputs. Design information, personnel, and internal material requirements may
be represented when the intended level of detail requires them.

## Current implementation boundary

These models and queries support inspection and a focused UI prototype. They
do not provide automatic supplier-capability matching, unrestricted process
synthesis, workflow execution, or automatic interpretation of annotation prose.
The descriptive BPMN models need implementation bindings before a workflow
engine can run them. Imported specification shapes do not create Activities for
work that has not started.

Missing evidence remains distinct from failure. A recorded decision requires its
own evidence and scope; an OWL inference or a successful query does not perform
the decision or the physical transfer. The existing synthetic evaluation trace
uses its documented complete-log assumption. A future interface must preserve
unknown and conflicting results when that assumption does not hold.
