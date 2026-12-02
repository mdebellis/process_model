# Orders and tender demonstration

These additions target `ontologies/process_model_with_examples.rdf` from [mdebellis/process_model](https://github.com/mdebellis/process_model/blob/main/ontologies/process_model_with_examples.rdf), checked on 1 December 2026. The source blob is `a436fac0f28db715d58a6b1b02c37b531f4b3629`; repository main was `cc3f711b21386c1e5e226f8f1639ab344fa6c840`.

The existing ontology already contains `Tendering_Plan`, `Tender_Run_01`, its task executions, versions, decision, and vote message. Those individuals are reused. No second tender workflow is invented. The only added assertion on an existing subject gives `T11_Send_Tender_For_Voting_Task` an explicit completion postcondition for this demonstration.

## Load

- **AllegroGraph:** load `order_and_tender_additions.ttl` into the same repository and default graph as the baseline. Use your usual reasoning/materialization setup. These queries also run against the asserted baseline plus additions.
- **Protégé:** the package includes `process_model_with_orders_and_tender_demo.rdf`, a combined copy that can be opened directly. Its baseline RDF/XML and SWRL content are retained; your original file is unchanged. This copy already contains the additions.
- Turtle is RDF data to import or merge. Do not paste Turtle text into an RDF/XML document.

All new entities use `https://in2use.com/process_model/`. Classes and individuals use Title Case with underscores; properties use lower case with underscores. New labels and preferred labels are exact local names with underscores replaced by spaces, tagged `@en`. Explanations appear in comments and this guide. SPARQL source, timestamps, and quantities keep their required machine datatypes.

## What is added

The order model separates a reusable six-step methodology, a six-step project plan derived from it, and an actual partial execution. Each includes the availability choice: available stock leads to shipping; unavailable stock leads to procurement and then shipping. Financial work and the end event follow shipping.

New domain concepts include `Order`, `Order_Line`, `Item_Specification`, `Availability_Report`, `Dispatch_Record`, and `Financial_Record`. Existing message, state, goal, evaluation, receipt, assignment, and P-Plan concepts are reused.

An event specification, an actual event occurrence, and its message are separate resources. The message start event uses the existing `Start_Event_Step` plus a new `Message_Event_Kind`. Its actual `Event_Occurrence` is a PROV instantaneous event with a timestamp, message, and execution link. It is not a task Activity. This is a small event vocabulary for the example, not a complete BPMN mapping or execution engine. Procurement error, escalation, and compensation paths from the reference diagrams are outside this addition.

## Order demonstration

`Order_1001_Snapshot` is a synthetic snapshot at **5 March 2027, 10:00 UTC**. Order 1001 requests five Frame Kits. Availability checking finished at 09:10 with an explicit `Unavailable` report. Procurement started at 09:12 and sent a request. Shipping and financial management have no actual execution instances yet.

The current procurement postcondition is `Order_1001_Article_Available`. Its test requires a receipt at the seller for this order's article slot, item specification, and quantity, dated by the cutoff. Sending a procurement message does not satisfy it. Successful procurement also needs its actual completion recorded; satisfying a state does not end an Activity automatically.

The subsequent successful-completion evidence is a dispatch record for this order and customer, followed by the financial record. Financial completion here means recording the modeled financial work; it is not a claim about payment settlement or accounting compliance.

## Existing tender demonstration

`Tender_Workflow_Snapshot` uses the existing `Tender_Run_01` at **2 November 2026, 17:05 UTC**. The source contains later history, so cutoff handling matters.

At this point four tasks have ended. `Run_01_Send_And_Await_Vote` is ongoing. The approval decision exists and its reply message has been generated/sent, but the lead's dated use of that reply is at 17:15, after the snapshot. The communication task ends at 17:30. Submission has not started at 17:05. Supplier replacement is a conditional rejection alternative; it must not be listed as mandatory remaining work.

The new communication postcondition requires both a qualifying reply used by the waiting activity and the activity's recorded end. The reply must refer to the reviewed tender version and correct participants. A reply may contain approval or rejection; its receipt alone does not choose the workflow branch.

## GraphTalker prompts

Begin with this instruction:

> Use the named Workflow Snapshot and its has snapshot time for every status answer. Report the execution and snapshot time. Distinguish planned Steps from actual Activities, and messages from their receipt or use. Use dated evidence and the snapshot's assessments; do not expose later events as current facts. A recorded end is lifecycle completion, not proof of every goal. Do not infer failure from missing evidence without the snapshot's scoped completeness declaration. Do not treat conditional alternatives as mandatory work.

Then ask:

| Prompt | Expected answer |
|---|---|
| Using Order 1001 Snapshot, what is the workflow status? | Running: availability checking completed, procurement in progress, shipping and financial management not started. |
| What needs to happen to finish the current task for Order 1001? | Receive the five matching Frame Kits at the seller for this order, record qualifying receipt evidence, then record completion of procurement. |
| What should happen after procurement? | Once availability is satisfied and procurement completes, ship the order, then carry out and record the financial work. |
| Using Tender Workflow Snapshot, what is the tender workflow status? | Running: four tasks ended, the send-and-await-vote task is ongoing, submission has not started. Replacement is conditional. |
| Has the partner voted, and has the lead received the reply? | The approval decision and reply exist by the cutoff; dated use by the lead has not occurred by that cutoff. |
| What needs to happen to finish the current tender task? | The lead must receive/use the qualifying reply for the reviewed version, and the communication task must finish. |

The SPARQL files provide reproducible answers if GraphTalker needs help constructing a query. They have been tested locally; this package has not been exercised in your live GraphTalker, AllegroGraph, or Protégé installation. To see the results of the questions above and the GraphTalker responses see: [GraphTalker Workflow Snapshot]{https://github.com/mdebellis/process_model/blob/main/order_and_tender_demo/order_and_tender_demo/GraphTalker_Orders_and_Tender_thread.pdf)

## Queries

- `queries/01_task_status.rq`: eleven tasks across the two plans, with cutoff-safe lifecycle status and tender branch notes.
- `queries/02_workflow_status.rq`: overall lifecycle status of both executions.
- `queries/03_snapshot_state_assessments.rq`: ten stored state assessments at the exact snapshot time.
- `queries/04_order_current_task_requirements.rq`: the current procurement postcondition and assessment.
- `queries/05_order_graph.rq`: a Gruff graph of actual asserted or materialized predicates. It creates no artificial property-path edges.
- `queries/06_tender_current_task_requirements.rq`: the missing reply-use and task-end conditions, recalculated from dated evidence.
- `queries/order_state_tests/` and `queries/tender_state_tests/`: ten standalone ASK tests, also stored in the corresponding `State_Test` objects.

`demo_results.json` contains the actual query results from the combined graph. Typed dateTime values are interpreted in UTC for these examples.

## Interpretation and updates

These are fixed demonstration snapshots, not a live status service. Their explicit coverage assertions mean start/end records and evidence for the declared tests are complete through their respective cutoffs. This is a local assumption for these synthetic fixtures, not a closed-world axiom for the whole ontology. Without appropriate evidence coverage, use `Unknown` rather than turning a false ASK into `Unsatisfied`.

Stored assessments do not refresh themselves: OWL does not execute their SPARQL strings. Add a new snapshot and reevaluate when new evidence arrives. Changing only a cutoff must not reuse the old assessments. The package's status query distinguishes recorded lifecycle completion from verified successful completion. These examples assume one execution occurrence per task; repeated or retried tasks need occurrence-aware aggregation.

The stock checks are a small order-specific fixture, not a general inventory ledger. They assume no conflicting reports, competing allocations, withdrawals, consumption, or revoked receipts. Neither dates in these examples nor their status results represent live business operations.

See `validation_report.md` for checks and their scope.
