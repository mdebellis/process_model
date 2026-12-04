import java.io.File;
import java.util.*;
import org.semanticweb.owlapi.apibinding.OWLManager;
import org.semanticweb.owlapi.model.*;
import org.semanticweb.owlapi.reasoner.InferenceType;
import com.clarkparsia.pellet.owlapiv3.PelletReasoner;
import com.clarkparsia.pellet.owlapiv3.PelletReasonerFactory;

/** Read-only OWLAPI/Pellet checks. Arguments: baseline.rdf updated.rdf.
 * Compile alongside Check_RDFXML_Rules.java with OWLAPI 3 and Pellet on the classpath.
 * Does not export inferred axioms or change the source.
 */
public class Validate_Supply_Chain {
    public static void main(String[] args) throws Exception {
        OWLOntology old = OWLManager.createOWLOntologyManager()
            .loadOntologyFromOntologyDocument(new File(args[0]));
        OWLOntology cur = OWLManager.createOWLOntologyManager()
            .loadOntologyFromOntologyDocument(new File(args[1]));
        Map<String,Object> report = new TreeMap<String,Object>();
        boolean rulesEqual = old.getAxioms(AxiomType.SWRL_RULE)
            .equals(cur.getAxioms(AxiomType.SWRL_RULE));
        report.put("swrl_rules_exactly_equal", rulesEqual);
        report.put("swrl_rule_count", cur.getAxioms(AxiomType.SWRL_RULE).size());
        List<String> ruleFailures = Check_RDFXML_Rules.compare(
            Check_RDFXML_Rules.rules(cur), Check_RDFXML_Rules.rules(old));
        report.put("rule_parse_failures", ruleFailures);
        OWLDataFactory f = cur.getOWLOntologyManager().getOWLDataFactory();
        Set<OWLNamedIndividual> added = new HashSet<OWLNamedIndividual>(cur.getIndividualsInSignature());
        added.removeAll(old.getIndividualsInSignature());
        report.put("new_named_individuals", added.size());
        PelletReasoner r = PelletReasonerFactory.getInstance().createReasoner(cur);
        boolean passed = rulesEqual && ruleFailures.isEmpty();
        try {
            boolean consistent = r.isConsistent();
            report.put("consistent", consistent);
            passed &= consistent;
            if (consistent) {
                r.precomputeInferences(InferenceType.CLASS_HIERARCHY);
                List<String> unsat = new ArrayList<String>();
                for (OWLClass c : r.getUnsatisfiableClasses().getEntitiesMinusBottom()) unsat.add(c.getIRI().toString());
                Collections.sort(unsat);
                report.put("unsatisfiable_named_classes", unsat);
                passed &= unsat.isEmpty();
                List<String> merges = new ArrayList<String>();
                List<String> layerErrors = new ArrayList<String>();
                OWLClass activity = f.getOWLClass(IRI.create("http://www.w3.org/ns/prov#Activity"));
                Set<OWLClass> specificationTypes = new HashSet<OWLClass>();
                for (String name : new String[]{"Plan", "Step", "Variable"})
                    specificationTypes.add(f.getOWLClass(IRI.create("http://purl.org/net/p-plan#" + name)));
                specificationTypes.add(f.getOWLClass(IRI.create("https://in2use.com/process_model/Process_Specification_Object")));
                for (OWLNamedIndividual individual : added) {
                    for (OWLNamedIndividual same : r.getSameIndividuals(individual).getEntities())
                        if (!same.equals(individual)) merges.add(individual.getIRI() + " = " + same.getIRI());
                    Set<OWLClass> types = r.getTypes(individual, false).getFlattened();
                    if (types.contains(activity)) {
                        for (OWLClass type : specificationTypes)
                            if (types.contains(type)) layerErrors.add(individual.getIRI() + " is both Activity and " + type.getIRI());
                    }
                }
                Collections.sort(merges); Collections.sort(layerErrors);
                report.put("new_identity_merges", merges);
                report.put("specification_execution_overlap", layerErrors);
                passed &= merges.isEmpty() && layerErrors.isEmpty();
            }
        } finally { r.dispose(); }
        report.put("passed", passed);
        report.put("reasoner", "Pellet 2.3.1 / OWLAPI 3.4.3");
        report.put("limits", Arrays.asList("No live Protégé or AllegroGraph session.", "No inferred-axiom export generated."));
        System.out.println(Check_RDFXML_Rules.json(report));
        if (!passed) System.exit(1);
    }
}
