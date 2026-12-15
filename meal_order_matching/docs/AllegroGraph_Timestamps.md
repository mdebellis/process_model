# AllegroGraph timestamp handling

## Observed behavior

A live Windows run used AllegroGraph 9.1.0 and agraph-python 105.4.0. The ontology loaded, and Round 1 returned the expected deferred decision, eligible capacity 750, threshold 990, and `persisted: true`. All 29 assessments matched the local reference. The report nevertheless exposed a datetime offset discrepancy.

| Check | Observed result |
|---|---|
| Source snapshot | `2027-03-10T12:00:00+05:30` |
| Original native reader and WebView timestamp text | `2027-03-10T12:00:00+06:30` |
| Server comparison with `2027-03-10T06:30:00Z` | `true` |
| Server `TIMEZONE` for that value | `PT5H30M` |
| Equivalent UTC literal | Correctly returned as `2027-03-10T06:30:00Z` |
| Production endpoint typed `xsd:dateTimeStamp` | Correctly returned as `2027-03-10T15:00:00+05:30`; `TIMEZONE` was unbound |

The mismatch also occurred for a query-supplied `+05:30` literal, independently of ontology loading. These observations localize the problem to the representation of `xsd:dateTime` offsets on this server. They do not identify a vendor bug number or establish that every installation behaves this way.

The affected original run was `Run_20261210_012836_03bddf0761e04b32a9c4d174e670fc59`. Its business outcome matched the reference, but its evaluation-context text contains the incorrect as-of representation. Retain it as diagnostic history; use fresh run identities and filenames for the corrected demonstration.

## Reader correction

The reader obtains each subject's values through the native Python client's prepared SPARQL query. For `xsd:dateTime` values, the query also returns `TIMEZONE(?object)`, a numeric `xsd:dayTimeDuration`. Python reconstructs the timezone from that duration while preserving the returned calendar and clock components. This uses the server's actual offset; it does not guess an hour adjustment or apply a correction specific to India.

The source ontology, stored literals, datatype IRIs, and matching algorithm are unchanged. `xsd:dateTimeStamp` retains its correctly returned literal representation. Unzoned datetimes retain their missing timezone so the existing input validator can reject them where a timezone is required. An aware `xsd:dateTime` without a valid numeric offset raises an error instead of silently accepting the problematic text.

The subject is bound through the client's API. An explicit `Dataset` with `addDefaultGraph(None)` restricts reads to the unnamed graph, and inferred triples are disabled. The reader continues to cache subjects and preserve IRIs, blank nodes, literal datatypes, and language tags.

The documented [presentationTimeZone option](https://franz.com/agraph/support/documentation/9.1.0/sparql-reference.html) was investigated but was insufficient in the observed WebView path: `Z` was rejected as an option value, and `+00:00` still returned the original problematic text. The implemented correction does not depend on that option.

## Verification

Local tests exercise the real native client's query, binding, dataset, and result conversion with a controlled transport. The tests reproduce the observed incorrect datetime text plus correct numeric offset and verify that both complete matching-input snapshots equal their offline counterparts. They also cover negative and quarter-hour offsets, UTC, date-boundary crossings, missing/invalid offsets, and untouched `xsd:dateTimeStamp` values.

The user-operated live check passed on 9 December 2026 (America/Los_Angeles). To repeat it from the repository root with the AllegroGraph environment configured, run:

```sh
python -m meal_order_matching.verify_timestamps
```

This read-only check compares explicit named datetime assertions in the authoritative RDF/XML with values obtained through the reader. The original pilot covered 346 assertions. The expanded lifecycle example after removal of historical test data contains 468. It compares instants and datatypes, allowing equivalent timezone representations. It uses only the standard library and the native AllegroGraph client, with no RDFLib runtime dependency. Its bounded XML extraction is separately checked against RDFLib's complete parse of the authoritative file.

The returned result was `status: passed`, `checked: 346`, `mismatches: []`, and `database_modified: false`. The subsequent live Round 1 report uses `2027-03-10T12:00:00+05:30`; Round 2 uses `2027-03-10T12:30:00+05:30`. Both reports match the reference business fields, allocations and all 67 assessments, and both report `persisted: true`. Their run identities and comparison results are in the [live check report](../../validation/meal_order_matching_live_checks.json).

Separate database readback passed in the user-operated WebView session. The [pilot query](../../validation/meal_order_matching_live_results.rq) selects only the two corrected live decision IRIs, so preloaded reference records and the earlier diagnostic run cannot produce a false positive. The user-supplied screenshot confirms the expected four rows: one Deferred row with no assignment, and three Proposed rows allocating 257, 300 and 343 meals to Rasoi Collective, Spice Garden and Udupi Kitchen respectively. These are candidate assignments; no provider commitment or physical execution is established.

## Minimal server-side reproducer

This read-only query requires no example data:

```sparql
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT ?value (TIMEZONE(?value) AS ?offset)
       (?value = "2027-03-10T06:30:00Z"^^xsd:dateTime AS ?same_instant)
WHERE {
  VALUES ?value {
    "2027-03-10T12:00:00+05:30"^^xsd:dateTime
    "2027-03-10T06:30:00Z"^^xsd:dateTime
  }
}
```

On the observed server, the first value was printed with `+06:30` while its numeric offset was `PT5H30M` and the equality was true. The UTC value was returned correctly.
