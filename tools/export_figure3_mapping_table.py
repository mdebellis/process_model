#!/usr/bin/env python3
"""Export the Figure 3 source-to-graph inventory after checking the full ontology."""
import argparse
import csv
import io
from pathlib import Path

from rdflib import Graph, URIRef

import import_figure3_bpmn as mapper


def table(root):
    ontology = Graph().parse(root / 'ontologies/process_model_with_examples.rdf')
    documents = mapper.read_sources(root)
    mapper.validate_semantic_bindings(mapper.project(documents), ontology)
    output = io.StringIO(newline='')
    fields = [
        'source_file', 'element_id', 'bpmn_type', 'display_name',
        'representation_iri', 'binding_status', 'reusable_specification_iri',
        'example_specification_iri', 'example_context_iri', 'example_scope',
        'example_input_variable_iris', 'example_output_variable_iris',
    ]
    writer = csv.DictWriter(output, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for document in documents:
        model = URIRef(document['model_iri'])
        if mapper.graph_records(ontology, model) != document['records']:
            raise ValueError('Authoritative ontology records differ from ' + document['path'])
        if str(ontology.value(model, mapper.PM.has_bpmn_source_digest)) != document['sha256']:
            raise ValueError('Authoritative ontology digest differs from ' + document['path'])
        for record in document['records']:
            binding = record['binding']
            semantic, example = binding.get('semantic_iri'), binding.get('example_iri')
            status = ('Reusable and example' if semantic and example else
                      'Reusable only' if semantic else
                      'Example only' if example else 'Representation only')

            def variables(predicate):
                if not example:
                    return ''
                return ' | '.join(sorted(str(x) for x in ontology.objects(URIRef(example), predicate)))

            writer.writerow({
                'source_file': document['path'], 'element_id': record['id'],
                'bpmn_type': record['type'], 'display_name': record.get('name', '').replace('\n', ' '),
                'representation_iri': binding['representation_iri'], 'binding_status': status,
                'reusable_specification_iri': semantic or '',
                'example_specification_iri': example or '',
                'example_context_iri': binding.get('context_iri', ''),
                'example_scope': binding.get('example_scope', ''),
                'example_input_variable_iris': variables(mapper.PP.hasInputVar),
                'example_output_variable_iris': variables(mapper.PP.hasOutputVar),
            })
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=mapper.ROOT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    destination = args.root / 'docs/Figure_3_Element_Mapping.csv'
    result = table(args.root)
    if args.check:
        if destination.read_text() != result:
            raise ValueError('Figure 3 CSV is stale; regenerate it from the canonical sources')
        print('Figure 3 mapping CSV agrees with canonical BPMN and the authoritative ontology.')
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(result)
        print('Wrote ' + str(destination))


if __name__ == '__main__':
    main()
