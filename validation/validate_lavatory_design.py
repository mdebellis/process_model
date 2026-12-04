"""Validate the bounded lavatory design addition and its demonstration queries.

Usage: python validation/validate_lavatory_design.py BASELINE.rdf ADDITION.ttl
       [--combined FULL.rdf] [--output REPORT.json]
Requires RDFLib. This checks asserted graph semantics and query behavior; it does
not execute SWRL and is not a substitute for a full OWL consistency check.
"""
from pathlib import Path
from datetime import datetime
import argparse
import json
import re
from rdflib import Graph, Namespace, RDF, RDFS, OWL, XSD, Literal, URIRef
from rdflib.collection import Collection
from rdflib.compare import to_isomorphic

PM=Namespace('https://in2use.com/process_model/')
PP=Namespace('http://purl.org/net/p-plan#')
PROV=Namespace('http://www.w3.org/ns/prov#')
SULO=Namespace('https://w3id.org/sulo/')
SKOS=Namespace('http://www.w3.org/2004/02/skos/core#')

def check(baseline_path, addition_path, combined_path=None):
    base=Graph().parse(baseline_path,format='xml')
    addition=Graph().parse(addition_path,format='turtle')
    graph=base+addition
    checks=[]
    def ok(name,value):
        assert value,name
        checks.append(name)
    def moment(value):
        assert value is not None and value.datatype==XSD.dateTime
        result=datetime.fromisoformat(str(value).replace('Z','+00:00'))
        assert result.tzinfo is not None
        return result
    if combined_path:
        combined=Graph().parse(combined_path,format='xml')
        # Blank-node identity can change on RDF/XML serialization. Check each
        # nonblank addition assertion, plus whole union isomorphism only when
        # the combined file contains exactly this one addition.
        ok('Combined ontology includes all named addition assertions',all(t in combined for t in addition if all(isinstance(x,(URIRef,Literal)) for x in t)))
        ok('Combined ontology includes all named baseline assertions',all(t in combined for t in base if all(isinstance(x,(URIRef,Literal)) for x in t)))
        if len(combined)==len(graph):ok('Combined ontology is isomorphic to baseline plus addition',to_isomorphic(combined)==to_isomorphic(graph))
    new=set(addition.subjects(RDF.type,OWL.NamedIndividual))-set(base.subjects(RDF.type,OWL.NamedIndividual))
    for s in new:
        name=str(s).removeprefix(str(PM))
        ok('Individual naming '+name,bool(re.fullmatch(r'[A-Z][A-Za-z0-9]*(?:_[A-Z0-9][A-Za-z0-9]*)*',name)))
        ok('Exact English label '+name,addition.value(s,RDFS.label)==Literal(name.replace('_',' '),lang='en'))
    for s,p,o in addition:
        if isinstance(o,Literal) and o.datatype is None:ok('English text '+str(s).split('/')[-1]+' '+str(p).split('#')[-1],o.language=='en')
    properties=set(addition.subjects(RDF.type,OWL.ObjectProperty))
    ok('Only three property pairs added',len(properties)==6)
    for p in properties:
        ok('Property naming '+str(p),bool(re.fullmatch(r'[a-z]+(?:_[a-z]+)*',str(p).removeprefix(str(PM)))))
        ok('Property has inverse '+str(p),bool(list(addition.objects(p,OWL.inverseOf))) or bool(list(addition.subjects(OWL.inverseOf,p))))
    # Domain/range checks follow the asserted subclass hierarchy, without adding
    # inferred types that might conceal a wrongly used local property.
    def instance_of(node,typ):
        frontier=list(graph.objects(node,RDF.type));seen=set()
        while frontier:
            t=frontier.pop()
            if t==typ:return True
            if t not in seen:
                seen.add(t);frontier.extend(graph.objects(t,RDFS.subClassOf))
        return False
    for p in properties:
        for s,o in graph.subject_objects(p):
            ok('Local property domain '+str(s),instance_of(s,graph.value(p,RDFS.domain)))
            ok('Local property range '+str(o),instance_of(o,graph.value(p,RDFS.range)))
    plan=PM.Lavatory_Design_Plan;run=PM.Lavatory_Design_Execution
    steps=set(graph.objects(plan,PM.has_step));activities=set(graph.objects(run,SULO.hasDirectPart))
    ok('Five project design steps',len(steps)==5)
    ok('Five actual design activities',len(activities)==5)
    outputs=[]
    for a in activities:
        step=graph.value(a,PP.correspondsToStep)
        ok('Activity corresponds to one project step '+str(a),len(list(graph.objects(a,PP.correspondsToStep)))==1 and step in steps)
        ok('Project step derived from one methodology step '+str(step),len(list(graph.objects(step,PROV.wasDerivedFrom)))==1)
        start=moment(graph.value(a,PROV.startedAtTime));end=moment(graph.value(a,PROV.endedAtTime))
        ok('Design precedes operations '+str(a),start<=end<moment(graph.value(PM.Lavatory_Collaboration_Execution,PROV.startedAtTime)))
        for resource in graph.objects(a,PROV.used):
            var=graph.value(resource,PP.correspondsToVariable)
            ok('Actual input has matching project input slot '+str(resource),(step,PP.hasInputVar,var) in graph and (var,PP.isVariableOfPlan,plan) in graph)
            ok('Input existed at use '+str(resource),moment(graph.value(resource,PROV.generatedAtTime))<=start)
        for output in graph.subjects(PROV.wasGeneratedBy,a):
            outputs.append(output);slots=list(graph.objects(output,PP.correspondsToVariable))
            ok('Exactly one project correspondence '+str(output),len(slots)==1 and (slots[0],PP.isVariableOfPlan,plan) in graph)
            ok('Output follows planned producer '+str(output),(step,PP.hasOutputVar,slots[0]) in graph)
            ok('Output generated within activity '+str(output),start<=moment(graph.value(output,PROV.generatedAtTime))<=end)
    ok('Six actual design outputs',len(outputs)==6)
    variables=set(addition.subjects(PP.isVariableOfPlan,plan))|set(addition.subjects(PP.isVariableOfPlan,PM.Collaboration_Design_Methodology))
    for variable in variables:
        ok('One producer at most '+str(variable),len(set(graph.objects(variable,PP.isOutputVarOf)))<=1)
        expected=graph.value(variable,PM.has_expected_type)
        ok('Variable is not its expected actual artifact type '+str(variable),(variable,RDF.type,expected) not in graph)
    different=set()
    for a in addition.subjects(RDF.type,OWL.AllDifferent):
        different.update(Collection(addition,addition.value(a,OWL.distinctMembers)))
    ok('New steps and Variables declared distinct',steps|variables|set(graph.objects(PM.Exec_Co_Process_2,PM.has_step))<=different)
    ok('No manufacturing occurrences invented for Process 2',not any(list(graph.subjects(PP.correspondsToStep,s)) for s in graph.objects(PM.Exec_Co_Process_2,PM.has_step)))
    ok('No generic T4 to T5 precedence asserted',not any(t in addition for t in [(PM.B2B_Decompose_Processes,PM.precedes,PM.B2B_Define_Coordination_Mechanisms),(PM.B2B_Decompose_Processes,PP.isPrecededBy,PM.B2B_Define_Coordination_Mechanisms)]))
    ok('Version history preserved',(PM.Lavatory_Collaboration_Specification_V2,PM.has_previous_version,PM.Lavatory_Collaboration_Specification_V1) in graph)
    old_steps=set(base.objects(PM.Lavatory_Collaboration_Plan,PM.has_step))
    old_activities=set(base.objects(PM.Lavatory_Collaboration_Execution,SULO.hasDirectPart))
    old_evaluations=set(base.subjects(PM.has_evaluated_execution,PM.Lavatory_Collaboration_Execution))
    ok('Seven operational steps unchanged',set(graph.objects(PM.Lavatory_Collaboration_Plan,PM.has_step))==old_steps and len(old_steps)==7)
    ok('Six operational activities unchanged',set(graph.objects(PM.Lavatory_Collaboration_Execution,SULO.hasDirectPart))==old_activities and len(old_activities)==6)
    ok('Eight operational evaluations unchanged',set(graph.subjects(PM.has_evaluated_execution,PM.Lavatory_Collaboration_Execution))==old_evaluations and len(old_evaluations)==8)
    for s in old_steps|old_activities|old_evaluations:
        ok('Existing operational assertions unchanged '+str(s),set(graph.predicate_objects(s))==set(base.predicate_objects(s)))
    repo=Path(__file__).resolve().parents[1]
    queries=repo/'queries/lavatory_design'
    results={}
    expected={'01_design_execution.rq':6,'02_process_selection.rq':1,'03_process_2_graph.rq':18,'04_deferral_history.rq':3,'05_design_evidence_graph.rq':81}
    for path in sorted(queries.glob('*.rq')):
        result=graph.query(path.read_text())
        rows=list(result.graph) if result.type=='CONSTRUCT' else list(result)
        ok('Expected query result '+path.name,len(rows)==expected[path.name])
        if result.type=='CONSTRUCT':ok('Graph query uses actual predicates '+path.name,all(t in graph for t in rows))
        results[path.name]={'kind':result.type,'results':len(rows)}
    history_query=(queries/'04_deferral_history.rq').read_text()
    history=list(graph.query(history_query))
    ok('No future resolution leaks into earlier cutoffs',history[0].resolution is None and history[1].resolution is None)
    ok('Resolution appears at its actual generation time',history[2].resolution==PM.Lavatory_Frame_Transfer_Decision_01)
    ok('Deferral record not overwritten',set(graph.objects(PM.Lavatory_Frame_Delivery_Deferral_Decision_V1,PM.has_outcome))=={PM.Deferred})
    # Failure probes catch the practical risks in answering a historical status query.
    for predicate,replacement,name in [
        (PROV.generatedAtTime,Literal('2027-03-04T10:00:00Z',datatype=XSD.dateTime),'Future decision'),
        (PM.has_outcome,PM.Rejected,'Rejected decision'),
        (PM.has_subject_version,PM.Portal_Project_Narrative_V1,'Wrong proposal')]:
        probe=Graph();probe+=graph;probe.set((PM.Lavatory_Frame_Transfer_Decision_01,predicate,replacement))
        ok(name+' is not reported as a resolution',all(row.resolution is None for row in probe.query(history_query)))
    probe=Graph();probe+=graph;probe.remove((PM.Lavatory_Frame_Transfer_Decision_01,PROV.generatedAtTime,None))
    ok('Undated decision is not assumed current',all(row.resolution is None for row in probe.query(history_query)))
    return {'passed':True,'check_count':len(checks),'baseline_triples':len(base),'addition_triples':len(addition),'union_triples':len(graph),'queries':results,'checks':checks,
            'limits':['Synthetic example, not observed manufacturing evidence.','RDFLib checks only; no SWRL execution or live AllegroGraph/Gruff test.','Optional design operators remain optional; this selected run uses all five.','Manual supplier selection is recorded; capability matching is not implemented.']}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('baseline',type=Path);parser.add_argument('addition',type=Path)
    parser.add_argument('--combined',type=Path);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=check(args.baseline,args.addition,args.combined)
    if args.output:args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='checks'},indent=2))
