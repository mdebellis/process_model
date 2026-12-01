from pathlib import Path
from collections import Counter
import json
from rdflib import Graph,Namespace,Literal,XSD
P=Path(__file__).resolve().parent.parent
PM=Namespace('https://in2use.com/process_model/');PROV=Namespace('http://www.w3.org/ns/prov#')
base=Graph().parse(P/'process_model_with_orders_and_tender_demo.rdf')
Q={p.stem:p.read_text() for p in (P/'queries/tender_state_tests').glob('*.rq')}
Q['01_tender_task_status']=(P/'queries/01_task_status.rq').read_text().replace('pm:Tender_Workflow_Snapshot pm:Order_1001_Snapshot','pm:Tender_Workflow_Snapshot')
Q['02_tender_current_task_missing_requirements']=(P/'queries/06_tender_current_task_requirements.rq').read_text()
checks=[]
def clone(time='2026-11-02T17:05:00Z'):
 g=Graph();g+=base;g.set((PM.Tender_Workflow_Snapshot,PM.has_snapshot_time,Literal(time,datatype=XSD.dateTime)));return g
def ask(g,key):return bool(g.query(Q['tender_vote_'+key+'_test']))
def check(name,value):
 assert value,name
 checks.append(name)
def missing(g):return list(g.query(Q['02_tender_current_task_missing_requirements']))
g=clone();rows=list(g.query(Q['01_tender_task_status']));counts=Counter(str(r.status) for r in rows)
check('exact_seven_task_snapshot',len(rows)==7 and counts=={'Completed by snapshot':4,'Running at snapshot':1,'Not started by snapshot':2})
check('future_activity_hidden',all(r.activity is None for r in rows if r.step==PM.T3_Submit_Tender_Task))
check('future_wait_end_hidden',all(r.ended is None for r in rows if r.step==PM.T11_Send_Tender_For_Voting_Task))
check('three_tests_unsatisfied_1705',not any(ask(g,k) for k in ['reply_used','wait_ended','wait_completed']))
check('two_missing_requirements_1705',len(missing(g))==2 and all(r.result==PM.Unsatisfied for r in missing(g)))
g=clone('2026-11-02T17:15:00Z');check('reply_receipt_boundary',ask(g,'reply_used') and not ask(g,'wait_ended') and not ask(g,'wait_completed'))
check('only_end_missing_1715',[r.condition for r in missing(g)]==[PM.Tender_Vote_Wait_Ended])
g=clone('2026-11-02T17:30:00Z');check('completion_boundary',all(ask(g,k) for k in ['reply_used','wait_ended','wait_completed']) and len(missing(g))==0)
g=clone();g.remove((PM.Tender_Workflow_Snapshot,PM.has_state_evidence_coverage,None));check('incomplete_state_evidence_unknown',len(missing(g))==2 and all(r.result==PM.Unknown for r in missing(g)))
for name,change in [
 ('wrong_recipient',lambda g:g.set((PM.Run_01_Vote_Message,PM.has_recipient,PM.Invited_Partner))),
 ('wrong_version',lambda g:g.set((PM.Run_01_Decision,PM.has_subject_version,PM.Run_01_Initial_Draft))),
 ('wrong_message_producer',lambda g:g.set((PM.Run_01_Vote_Message,PROV.wasGeneratedBy,PM.Run_01_Create_Draft))),
 ('unqualified_use_is_insufficient',lambda g:g.remove((PM.Run_01_Send_And_Await_Vote,PROV.qualifiedUsage,PM.Run_01_Send_And_Await_Vote_Uses_Vote_Message))),
 ('wrong_usage_entity',lambda g:g.set((PM.Run_01_Send_And_Await_Vote_Uses_Vote_Message,PROV.entity,PM.Run_01_Voting_Request))),
 ('missing_generation_time',lambda g:g.remove((PM.Run_01_Vote_Message,PROV.generatedAtTime,None))),
 ('wrong_run',lambda g:g.set((PM.Tender_Workflow_Snapshot,PM.has_snapshot_execution,PM.Unrelated_Run)))
]:
 g=clone('2026-11-02T17:30:00Z');change(g);check(name,not ask(g,'reply_used') and not ask(g,'wait_completed'))
g=clone('2026-11-02T16:50:00Z');check('future_decision_message_end_excluded',not any(ask(g,k) for k in ['reply_used','wait_ended','wait_completed']))
g=clone();g.add((PM.Run_01_Vote,PROV.endedAtTime,Literal('2026-11-02T17:00:00+00:00',datatype=XSD.dateTimeStamp)));rows=list(g.query(Q['01_tender_task_status']));check('equivalent_timestamp_types_do_not_duplicate_rows',len(rows)==7)
# The resource listed as negative evidence is the snapshot, not a future usage
# or an Activity that would become an Entity through has_evidence's range.
for e in base.objects(PM.Tender_Workflow_Snapshot,PM.has_snapshot_assessment):
 check('assessment_'+str(e).split('/')[-1],base.value(e,PM.has_evaluation_result)==PM.Unsatisfied and base.value(e,PM.has_applied_state_test) is not None)
print(json.dumps({'checks':checks,'count':len(checks),'snapshot_status_counts':dict(counts)},indent=2))
