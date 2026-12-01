"""Read-only tests of the additive Orders fixture and its scoped evidence queries."""
from pathlib import Path
from rdflib import Graph, Namespace, Literal, RDF, XSD
P=Path(__file__).resolve().parent.parent
PM=Namespace('https://in2use.com/process_model/'); PP=Namespace('http://purl.org/net/p-plan#'); PROV=Namespace('http://www.w3.org/ns/prov#'); SU=Namespace('https://w3id.org/sulo/')
def load():
 g=Graph().parse(P/'process_model_with_orders_and_tender_demo.rdf')
 return g
def ask(g,n):return bool(g.query(next((P/'queries/order_state_tests').glob(n+'_*')).read_text()))
def tm(t):return Literal('2027-03-05T'+t+'Z',datatype=XSD.dateTime)
def add_receipt(g,t='09:50:00'):
 for p,o in [(RDF.type,PP.Entity),(PP.correspondsToVariable,PM.Order_1001_Article_Var),(PM.has_item_specification,PM.Frame_Kit),(PM.has_quantity,Literal(5,datatype=XSD.integer))]:g.add((PM.Test_Article,p,o))
 for p,o in [(RDF.type,PM.Resource_Receipt),(PM.has_subject_order,PM.Order_1001),(PM.has_received_resource,PM.Test_Article),(PM.has_receiving_agent,PM.Order_Seller),(PROV.generatedAtTime,tm(t))]:g.add((PM.Test_Receipt,p,o))
 return g
def add_dispatch(g):
 add_receipt(g)
 g.add((PM.Order_1001_Execution,SU.hasPart,PM.Test_Shipping))
 for p,o in [(RDF.type,PM.Step_Execution),(PP.correspondsToStep,PM.Order_1001_Ship_Article),(PROV.startedAtTime,tm('09:52:00')),(PROV.endedAtTime,tm('09:59:00'))]:g.add((PM.Test_Shipping,p,o))
 for p,o in [(RDF.type,PM.Dispatch_Record),(PP.correspondsToVariable,PM.Order_1001_Dispatch_Record_Var),(PM.has_subject_order,PM.Order_1001),(PM.has_dispatched_resource,PM.Test_Article),(PM.has_dispatch_recipient,PM.Order_Customer),(PROV.wasGeneratedBy,PM.Test_Shipping),(PROV.generatedAtTime,tm('09:59:00'))]:g.add((PM.Test_Dispatch,p,o))
 return g
def add_finances(g):
 add_dispatch(g)
 g.set((PM.Order_1001_Snapshot,PM.has_snapshot_time,tm('10:30:00')))
 g.add((PM.Order_1001_Execution,SU.hasPart,PM.Test_Finances))
 for p,o in [(RDF.type,PM.Step_Execution),(PP.correspondsToStep,PM.Order_1001_Manage_Order_Finances),(PROV.startedAtTime,tm('10:01:00')),(PROV.endedAtTime,tm('10:10:00')),(PROV.used,PM.Test_Dispatch)]:g.add((PM.Test_Finances,p,o))
 for p,o in [(RDF.type,PM.Financial_Record),(PP.correspondsToVariable,PM.Order_1001_Financial_Record_Var),(PM.has_subject_order,PM.Order_1001),(PROV.wasGeneratedBy,PM.Test_Finances),(PROV.generatedAtTime,tm('10:10:00'))]:g.add((PM.Test_Financial_Record,p,o))
 return g
checks=[]
def check(name,expr):
 assert expr,name
 checks.append(name)
g=load()
expected=[True,True,False,True,False,False,False]
for i,x in enumerate(expected,1):check('snapshot ASK '+str(i),ask(g,f'{i:02}')==x)
check('receipt establishes availability',ask(add_receipt(load()),'05'))
for name,s,p,v in [
 ('wrong ordered item',PM.Test_Article,PM.has_item_specification,PM.Other_Item),
 ('wrong quantity',PM.Test_Article,PM.has_quantity,Literal(4,datatype=XSD.integer)),
 ('wrong recipient',PM.Test_Receipt,PM.has_receiving_agent,PM.Order_Customer),
 ('wrong order',PM.Test_Receipt,PM.has_subject_order,PM.Other_Order),
 ('future receipt',PM.Test_Receipt,PROV.generatedAtTime,tm('10:01:00')),
 ('wrong resource slot',PM.Test_Article,PP.correspondsToVariable,PM.Other_Article_Var),
 ('order-document slot impostor',PM.Test_Article,PP.correspondsToVariable,PM.Order_1001_Order_Document_Var)]:
 x=add_receipt(load());x.set((s,p,v));check(name,not ask(x,'05'))
x=add_receipt(load());x.set((PM.Test_Receipt,PROV.generatedAtTime,Literal('2027-03-05T09:50:00Z',datatype=XSD.dateTimeStamp)));x.set((PM.Order_1001_Snapshot,PM.has_snapshot_time,Literal('2027-03-05T10:00:00Z',datatype=XSD.dateTimeStamp)));check('dateTimeStamp lexical comparison',ask(x,'05'))
check('dispatch proof accepted',ask(add_dispatch(load()),'06'))
for name,s,p,v in [
 ('dispatch wrong customer',PM.Test_Dispatch,PM.has_dispatch_recipient,PM.Order_Supplier),
 ('dispatch wrong order',PM.Test_Dispatch,PM.has_subject_order,PM.Other_Order),
 ('dispatch future timestamp',PM.Test_Dispatch,PROV.generatedAtTime,tm('10:01:00'))]:
 x=add_dispatch(load());x.set((s,p,v));check(name,not ask(x,'06'))
x=add_dispatch(load());x.remove((PM.Test_Shipping,PROV.endedAtTime,None));check('dispatch alone lacks completed shipping',not ask(x,'06'))
check('financial proof with dispatch accepted',ask(add_finances(load()),'07'))
x=add_finances(load());x.remove((PM.Test_Financial_Record,PROV.generatedAtTime,None));check('ended finance lacks dated record',not ask(x,'07'))
x=add_finances(load());x.set((PM.Test_Financial_Record,PM.has_subject_order,PM.Other_Order));check('finance wrong order rejected',not ask(x,'07'))
x=add_finances(load());x.remove((PM.Test_Dispatch,RDF.type,PM.Dispatch_Record));check('finance requires dispatch',not ask(x,'07'))
x=load();x.remove((PM.Order_1001_Snapshot,PM.has_state_evidence_coverage,None));check('tests require declared coverage',not ask(x,'04'))
print(f'{len(checks)} Orders checks passed.')
