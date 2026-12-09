# Figure 3: paper, BPMN, and knowledge graph mapping

This cross-reference records what the current models represent before we make
the Design workflow executable in Camunda. It covers all three Figure 3 views
at the **process-specification level**. It introduces no execution Activities,
new supply-chain Steps, or new domain bindings.

The source is Figure 3 in [A Collaboration Design Method for Manufacturing
Supply Chains](A%20Collaboration%20Design%20Method%20for%20B2B%20platforms_preprint.pdf),
with the surrounding algorithm and Table 3 used to interpret the boxes. Figure 3
occupies PDF page 16; its caption is on page 17. The supplied manuscript dated
`12-4-26` was previously checked against this version; see the
[source-version note](Figure_3_Lavatory_Design.md).

The repository review started from
[main commit 5245a2a](https://github.com/mdebellis/process_model/commit/5245a2a4596e216523f038b43d58d0ac17db70b6).
The current Design display text is **Decompose goals and sub-goals (T1)**,
including the graph-to-Camunda change tested on 8 December 2026.

## What the graph links mean

The mapping separates three identities:

| Layer | T1 example | Meaning |
|---|---|---|
| BPMN representation | `pm:Figure_3_Design_T1_BPMN_Element` | The particular diagram element, with its source ID, display name, and connections. |
| Reusable specification | `pm:B2B_Decompose_Goals` | The methodology Step denoted through `pm:has_semantic_reference`. |
| Project-specific specification | `pm:Lavatory_Design_Decompose_Goals` | The planned Step denoted through `pm:has_example_reference`, in `pm:Lavatory_Design_Plan` through `pm:has_binding_context`. |

Here `pm:` expands to `https://in2use.com/process_model/`. All three objects are
specifications. A later occurrence of the work is a distinct Activity linked
to its planned Step through `p-plan:correspondsToStep`. Making a specification
executable does not make the specification itself an Activity. A run can execute
high-level design work without first decomposing it into manufacturing tasks.

The representation and its referenced Step are not identical. Native BPMN
sequence flows do not automatically become universal precedence constraints on
the reusable Steps. A bounded example link also does not make all MakePart
work identical to manufacturing a lavatory frame.

## Coverage at a glance

| Canonical source | Representation objects | Reusable and example bindings | Example-only bindings | Representation only |
|---|---:|---:|---:|---:|
| [Design](../BPMN/figure3/Figure_3_Design.bpmn) | 28 | 6 | 1 | 21 |
| [Operations](../BPMN/figure3/Figure_3_Operations.bpmn) | 50 | 0 | 4 | 46 |
| [Coordination](../BPMN/figure3/Figure_3_Coordination.bpmn) | 23 | 0 | 2 | 21 |
| **Total** | **101** | **6** | **7** | **88** |

These are counts of BPMN semantic elements, including flow and condition
objects, not counts of tasks or of paper boxes. The six entries with both kinds
of binding are the Design process and T1-T5. There are 13 example references
and 13 example contexts, for 32 explicit binding links in total.

**Representation only** means there is no asserted reusable or example binding.
For a sequence flow or comment this can be sufficient. For a substantive task
it identifies work still needed before claiming a domain mapping. It never
means that a binding was inferred from the text of a label.

The [complete element inventory](Figure_3_Element_Mapping.csv) gives all 101
exact BPMN IDs, representation IRIs, types, names, asserted bindings, and the
input/output Variables of bound example Steps. Empty cells mean no such
assertion was found. Layout shapes and waypoints remain in the BPMN files.

## Reading the tables

To keep the tables readable, `D:`, `O:`, and `C:` below are display shorthand
for `Figure_3_Design_`, `Figure_3_Operations_`, and `Figure_3_Coordination_`.
They are not RDF namespace prefixes. For example:

```text
D:T1
  BPMN ID:       Figure_3_Design_T1
  graph object:  pm:Figure_3_Design_T1_BPMN_Element
```

Every listed BPMN ID has its own graph representation obtained by adding
`_BPMN_Element`. Domain object names in the tables use the `pm:` namespace.
Full IRIs are available in the CSV.

## Design: the top row of the paper's flowchart

The process `D:Process` links to `Collaboration_Design_Methodology` and, as a
bounded example, `Lavatory_Design_Plan`. All five example Steps below belong
to that plan.

| Paper element | BPMN element | Asserted reusable Step | Asserted lavatory Step | Coverage and interpretation |
|---|---|---|---|---|
| Decompose Goal (T1) | `D:T1` | `B2B_Decompose_Goals` | `Lavatory_Design_Decompose_Goals` | Direct mapping. The display name can change without renaming these objects. |
| Assign suppliers to sub-goals (T2) | `D:T2` | `B2B_Assign_Subgoals_To_Suppliers` | `Lavatory_Design_Assign_Subgoals_To_Suppliers` | Direct mapping. Recording an assignment is distinct from performing the assigned work. |
| Operationalize sub-goals (T3) | `D:T3` | `B2B_Operationalize_Subgoals` | `Lavatory_Design_Operationalize_Subgoals` | Select a process specification for a goal; this does not execute that process. |
| Decompose processes (T4) | `D:T4` | `B2B_Decompose_Processes` | `Lavatory_Design_Decompose_Processes` | Direct mapping for the worked example. Table 3 makes this optional; the current serial overview does not encode a bypass. |
| Discretionary process steps (T5) | `D:T5` | `B2B_Define_Coordination_Mechanisms` | `Lavatory_Design_Record_Deferred_Coordination` | A narrower coordination/deferral interpretation. The paper permits leaving a goal unoperationalized more generally. The existing Step's scope note records that limitation. |
| Start | `D:Start` | None | None | Representation only. No external trigger or Activity start is asserted. |
| Finish | `D:End` | None | None | The BPMN finish follows our added specification review. That review is not a box in the paper's flowchart. |

The current `D:Review` task, `D:Adequate` gateway, `D:Merge` gateway, and the
return flow `D:F10` are a review proposal added in the BPMN interpretation.
They have graph representations but no separate domain Step or review-result
Variable binding. The note attached to `D:F10` explains an intended return to
affected design decisions. It does not implement selective rework: an engine
would follow the drawn return through T1-T5 unless we refine its behavior.

`D:Specification` is a Data Object Reference bound to the planned
`Lavatory_Collaboration_Specification_Var`. It is not an actual document
version. Its output association currently belongs to `D:Review`, whereas the
lavatory plan declares that Variable as an output of the T5 Step. This producer
alignment needs a refinement before we map executable review outputs.

**Agreed on 8 December 2026:** review consumes the candidate specification
produced by T5 and, on approval, produces a distinct approved specification
version. These are complementary input and output roles. The specification
mapping will therefore need a separate approved-output Variable and an input
link to the existing candidate Variable. A rejected review records its outcome
and returns for revision; it does not produce an approved version. The candidate
and approved version retain distinct identities even if their substantive
content is unchanged, so the review and approval can be traced.

This records the agreed refinement. The asserted bindings in the tables and
CSV still describe the current files; the review Step and its revised
input/output bindings have not yet been added. Actual document versions and
their generation evidence belong to a later execution, not to this mapping
decision.

### Planned inputs and outputs already available for forms

In this table, names beginning with `Design_` expand to
`pm:Lavatory_Design_...`; `Collaboration_Specification_Var` expands to
`pm:Lavatory_Collaboration_Specification_Var`.

| Step | Asserted input Variables | Asserted output Variables |
|---|---|---|
| T1 | `Design_Requirements_Var` | `Design_Goal_Decomposition_Var` |
| T2 | `Design_Goal_Decomposition_Var`, `Design_Supplier_Profile_Var`, `Design_Supplier_Requirements_Var` | `Design_Supplier_Assignment_Var` |
| T3 | `Design_Supplier_Assignment_Var` | `Design_Process_Selection_Var` |
| T4 | `Design_Process_Selection_Var` | `Design_Process_Decomposition_Var` |
| T5 | `Design_Process_Decomposition_Var`, `Design_Process_Selection_Var` | `Design_Deferred_Coordination_Var`, `Collaboration_Specification_Var` |

These are the currently asserted planned slots, not a claim that every useful
form field or input has been modeled. The five example Steps have no direct
`has_precondition` or `has_postcondition` assertions. Producing an output
Variable in a specification does not prove that an actual output exists or
passes a test. Conditional use of the decomposition input also needs attention
when T4 is skipped.

## Operations: readiness, manufacture, assembly, and delivery

`O:Process` has a bounded example link to `Lavatory_Collaboration_Plan`.
There is no asserted reusable-plan binding for this generic process element.

| Paper element | BPMN element(s) | Asserted domain/example binding | Coverage and interpretation |
|---|---|---|---|
| Apply the internal processes | No separate element | None | Coverage gap. T3 selects a process but does not represent the separate invocation shown below T3 in the paper. The existing `Exec_Co_Process_2` is a related process specification, not an asserted binding for this box. |
| Is subprocess ready to start? | `O:Assess_Make`, `O:Make_Ready` | None | Represented as an assessment task and gateway. Unknown evidence has its own branch; the paper shows yes/no only. |
| Decide on coordination mechanism, before manufacture | `O:Coordinate_Start` | None | Combined with obtaining a start notice. No separate generic decision Step is bound. |
| Notify when to start | `O:Coordinate_Start` | None | Combined abstraction. There is no distinct notification event or planned Message Variable binding. |
| Execute MakePart process | `O:Make_Part` | Example: `Lavatory_Make_Frame` | The target is a `Make_Part_Step` in the lavatory plan. The generic box does not imply that every manufactured part is a frame. |
| Is input resource ready? | `O:Assess_Inputs`, `O:Inputs_Ready` | None | Assessment and gateway representations. `Lavatory_Assembly_Inputs_Ready` is an existing related State Description, not a bound assessment Step. |
| Decide on coordination mechanism, before assembly | `O:Resolve_Dependencies`, calling `C:Process`; selection at `C:Identify` | None | The call target is an explicit graph connection. The called process's dependency-selection task has no domain Step binding. |
| Execute AssembleProduct process | `O:Assemble` | Example: `Lavatory_Assemble_Module` | A bounded example of the generic assembly step. |
| Was it the last assembly? | `O:Last_Assembly`, with `O:Next_Stage` on the repeat path | None | The next-stage task is added to make stage progression explicit. Choosing and tracking a stage remains to be implemented. |
| Execute DeliverProduct | `O:Deliver` | Example: `Lavatory_Deliver_Module` | A bounded planned delivery Step, not a delivery occurrence or receipt. |

`O:Make_Evidence` and `O:Input_Evidence` are added conditional catch events
for unknown readiness evidence. Their event definitions and conditions have
graph identities. They do not supply an implemented event subscription.
Coordination returns to assessment rather than proving that the resources
have become available. This is a deliberate refinement of the paper's
abbreviated arrows.

The paper describes sets of suppliers/processes and parallel MakePart work.
The current diagram uses representative nodes and a stage loop. It does not
instantiate a complete multi-supplier schedule or every component branch of
the lavatory BOM.

## Coordination: the three mechanisms in the paper

The Operations call is preserved as:

```turtle
pm:Figure_3_Operations_Resolve_Dependencies_BPMN_Element
    pm:has_bpmn_called_process pm:Figure_3_Coordination_Process_BPMN_Element .
```

This is a relationship between process specifications, not an Activity call
record. `C:Selected_Work` contains the three possible coordination tasks.
Its ad-hoc ordering and completion condition are represented explicitly;
containment does not mean that all three tasks must run.

| Paper element | BPMN element | Asserted domain/example binding | Coverage and interpretation |
|---|---|---|---|
| Transfer resource: flow dependency | `C:Transfer` | Example: `Lavatory_Transfer_Frame` | A planned transfer Step. The wider ManageFlow pattern also includes notification and testing; those are not expanded here. |
| Iterate assembly: shared output | `C:Iterate`, including its loop characteristics | None | Generic loop representation. No worked shared-output artifact/version example is currently bound; the paper says its lavatory case does not include this dependency. |
| Prioritize resource: shared input | `C:Allocate` | None | Generic allocation task. No competing consumers, scarce resource, bidding/voting result, or allocation example is bound. Multiple distinct components needed for one assembly are not automatically competing consumers of one shared input. |

`C:Record` and the output Data Object Reference `C:Outcome` add a place to
record coordination outcomes and evidence. `C:Outcome` links to
`Lavatory_Transfer_Decision_Var` in the lavatory plan. That example is an approved
arrangement, not a universal representation of every coordination outcome or
proof of receipt. Its declared producer in the lavatory plan is
`Lavatory_Coordinate_Frame_Transfer`; the BPMN output association belongs to
the unbound `C:Record` task. As with the Design output, the bounded Variable
reference is useful for inspection but does not establish equivalent producer
behavior. The planned approval and later transfer must remain distinguishable.

## Abstraction and remaining coverage

Generic coordination mechanisms are appropriate for this overview. We do not
need to specify every bidding rule, transfer action, or internal manufacturing
step before representing the method. A process specification can describe work
at a high or low level of detail; specification versus execution is a different
distinction from abstraction versus detail. An executable high-level workflow
can, for example, wait for a person to complete a design task without modeling
every action that person takes.

The missing separate representation of **Apply the internal processes** is a
traceability issue rather than a demand for detailed implementation. To close
that correspondence, we can add an abstract step or document which existing
element intentionally covers the box. Neither option requires expanding its
internals now. The generic coordination patterns and their absent worked
examples remain documented scope limits; they are not prerequisites for the
first Design demonstration.

## Decisions to carry into the executable Design example

| Item | What the mapping establishes | Next implementation decision |
|---|---|---|
| T1-T5 | Reusable Steps, lavatory Steps, planned inputs/outputs | Choose User Task behavior and form fields for a concrete design run. |
| Review and specification output | Agreed: consume T5's candidate and produce a distinct approved version on acceptance; current bindings still need updating | Add the review Step, candidate input, distinct approved-output Variable, and review-result handling. |
| Optional T4/T5 | The paper's optionality is documented | Encode applicability and input handling, or explicitly scope the first test to a case that uses both. |
| Revision loop | The return path exists; selective rework is only a comment | Decide how to retain acceptable decisions and revisit affected ones. |
| Runtime configuration | The canonical models remain non-executable | Create a separately identified executable refinement, supply real conditions and a runtime environment, and preserve its relationship to these specifications. |
| Broader Figure 3 coverage | Internal-process invocation and generic coordination bindings remain open | Address these when extending beyond the initial Design run; do not report them as implemented. |

This map makes the correspondences and omissions between the paper's procedural
boxes and our representation objects inspectable. It is not evidence that the
algorithm is fully executable or that all its behaviors have been evaluated.
For the first Design demonstration, the agreed review/output relationship is
the next domain-mapping refinement to implement.

## Canonical files and verification

The canonical set is exactly `Figure_3_Design.bpmn`,
`Figure_3_Operations.bpmn`, and `Figure_3_Coordination.bpmn`.
`Figure_3_Design.bpmn` is restored from the verified `Figure_3_Design_From_Graph.bpmn`.
The Camunda baseline, label-edit, and graph-generated files remain as test
artifacts. They intentionally share XML IDs and are not additional model
identities. The importer now selects only the canonical files and fails if
one is missing.

The full RDF/XML ontology already contains the latest T1 display name. The only
change to that file in this mapping increment is its Design source digest.
The RDF addition and manifest are synchronized to the canonical source. No
whole-file RDF/XML serialization or SWRL modification was performed.

```sh
python tools/import_figure3_bpmn.py --check
python validation/validate_figure3_bpmn.py
python tools/export_figure3_mapping_table.py --check
```

The checks compare all 101 element records and their three source digests with
the authoritative ontology, validate all 32 asserted binding targets, preserve
the existing flow/condition/call checks, and reject missing canonical files and
duplicate identities within them. The CSV is generated only after those graph
records agree. It can be refreshed with
`python tools/export_figure3_mapping_table.py`.

For live inspection in AllegroGraph, use
[01_element_bindings.rq](../queries/figure3_bpmn/01_element_bindings.rq),
[02_native_connections.rq](../queries/figure3_bpmn/02_native_connections.rq),
and [03_mapping_graph.rq](../queries/figure3_bpmn/03_mapping_graph.rq).
The [lavatory walkthrough](Figure_3_Lavatory_Design.md) supplies the separate
synthetic execution examples; those are not Camunda-run evidence.
