# Explore the meal order in a browser

**Next round** advances through three snapshots of the same 900-meal order. The Python application evaluates the existing matcher and synthetic lifecycle, then captures the results and seven SPARQL previews at startup. The HTML export includes the same results and controls. Neither mode changes the ontology, persists decisions, sends offers to kitchens or starts operations.

## A short demonstration

1. **Round 1, 12:00 IST.** Open **View requirements** to show how 900 meals and a 10% buffer give a threshold of 990. Select **Ghost Kitchen**, then **Registry**. An offer of 900 is present, but qualifying evidence is missing. Compare it with **Trattoria** and its documented menu mismatch. Only 750 meals of capacity qualify.
2. **Round 2, 12:30.** Choose **Next round**. Rasoi Collective adds 300, making 1,050 eligible. **How was this decided?** shows the proportional allocation rule. In **Review details**, Rasoi declines its proposed 257. The review rejects the proposal at 12:40. The other two confirmations remain unknown.
3. **Round 3, 12:45.** Rasoi revises its offer to 250. The group can still cover 1,000. Open **View full trace**. The three assignments of 225, 315 and 360 have fresh confirmations and reservations. Approval at 12:50 creates a separate plan. Authorization at 13:00 and the fictional kitchen reports support pickup readiness at 18:00. The 100 extra units remain unreserved. The example ends before pickup or delivery.

Use the round buttons to revisit a decision. **Eligible only** filters the display without changing the calculation. **Start over** returns to Round 1. This is a replay of the reference scenario with fixed inputs. Restart the server to read a changed source. A browser refresh resets navigation.

## Run from PyCharm on Windows

From the repository root in PowerShell, using the project's existing virtual environment, install once with Python 3.11 or later.

```powershell
.\.venv\Scripts\python.exe -m pip install -e "meal_order_matching[ui,agraph]"
```

For a local demonstration the `ui` extra alone is enough. Keep the editable installation so Python can find the repository's ontology and query files.

### Local ontology

```powershell
.\.venv\Scripts\python.exe -m meal_order_matching.ui
```

Open [http://127.0.0.1:5050/](http://127.0.0.1:5050/). Leave the terminal running and press **Ctrl+C** there to stop it. If port 5050 is busy, append `--port 5051` and use that port in the browser. Flask serves this single-user demo on loopback only.

### One-command Windows launch with GraphTalker

Once the local AllegroGraph repository and the [reader account](#optional-direct-graphtalker-questions) are configured, run this from the repository root in a new PowerShell session.

```powershell
.\Start-MealDemo.ps1
```

Enter the **AllegroGraph password for meal_demo_reader**. Open [the demo](http://127.0.0.1:5050/) when Flask starts. Press **Ctrl+C** in the terminal to stop it. The launcher uses the existing project virtual environment and regular AllegroGraph connection settings. It supplies the local HTTP protocol, the `meal_order_matching` repository and the separate reader credentials to the child process only. It does not save passwords or initialize the database. For a remote server or HTTPS use the manual steps below.

### Existing AllegroGraph repository

Use the same host, port, user, password and optional catalog settings as the [matching CLI](../README.md#use-allegrograph). For the local HTTP server with the complete lifecycle example already loaded, run the following.

```powershell
$env:AGRAPH_REPOSITORY = "meal_order_matching"
$env:AGRAPH_PROTOCOL = "http"
.\.venv\Scripts\python.exe -m meal_order_matching.ui --agraph
```

Open the same local address as above. The footer identifies the source. The server reads the asserted default graph with the native AllegroGraph client. Use the protocol configured for your own installation. No initializer, import or `--persist` is required for a repository that already contains the complete example. The [timestamp correction](AllegroGraph_Timestamps.md) applies to the matching inputs and the as-of column of the offer previews.

### Portable copy

```powershell
.\.venv\Scripts\python.exe -m meal_order_matching.ui --export meal_order_matching/output/Meal_Order_Matching.html
```

Open the new file in a browser with JavaScript enabled. Everything needed to replay the scenario is embedded, including the example evidence and query results. The file uses the local RDF/XML source and contains no database credentials or live chat connection. Choose a new filename for each export. This option cannot be combined with `--agraph`.

## Questions and SPARQL

**Context Graph** copies a read-only SPARQL `CONSTRUCT` for the current round or any earlier round. Choose a round in the menu, paste into Gruff, run the query and choose **Create Visual Graph**. Each result already includes the earlier rounds. Choosing an earlier query leaves the demo and GraphTalker conversation where they were. If the browser blocks copying, the demo selects the query for you to copy with Ctrl+C or ⌘C.

Try the first graph after asking GraphTalker which kitchens counted. Follow the coalition check to the offers for 350 and 400 meals. In Round 2, look for Rasoi’s rejection of the 257-meal assignment. In Round 3, follow the revised offer to the new proposal and compare the approved plan with the three readiness reports. The [context queries](../queries/README.md) run only when you paste and execute them in a query tool. Copying uses the browser clipboard and sends no request to Claude.

**Ask the graph** offers guided questions with locally calculated answers and supporting identifiers. Selecting a question also fills in an editable prompt. Choose **Copy prompt** to paste the question and the round context into GraphTalker. In AllegroGraph mode, **Open GraphTalker** uses the browser's own login and permissions.

**SPARQL queries** offers the [input query](../queries/01_inputs.rq) scoped to each of the three rounds, then [queries 04–07](../queries/README.md) for requirements and assignments, the original proposal graph, lifecycle history and approved plan graph. The previews put the most useful fields first. Copy or download the full query for the same default graph in Gruff or Stardog Studio. Choose **CONSTRUCT** for a connected graph without parallel predicates on a node pair. The two views contain 35 and 64 triples respectively. They use the canonical example records, independently of timestamped CLI runs. These buttons do not connect to Stardog.

## Optional direct GraphTalker questions

The in-app **Ask GraphTalker** button appears in `--agraph` mode when the two additional settings below are present and the user differs from `AGRAPH_USER`. Without them, guided answers, prompt copying and the native browser link remain available.

1. Give a dedicated non-administrator account read access to the meal repository and no write grants in any catalog. GraphTalker can issue updates under the permissions of its account. The app checks [catalog access](https://franz.com/agraph/support/documentation/9.1.0/http-reference.html) before sending each question and declines to send if it cannot verify read-only access. The native browser link is independent of this check.
2. Sign into WebView as that reader and open GraphTalker on the meal repository. If it requests an Anthropic API key, configure it there. Choosing **User** makes it available to new sessions for this reader and repository. A key saved only for **Session** expires with that instance.
3. In PowerShell enter the reader's **AllegroGraph password** at the prompt. Keep the Anthropic API key in GraphTalker. Start or restart the application and refresh the browser page.

```powershell
$reader = Get-Credential -Message "AllegroGraph read-only account"
$env:GRAPH_TALKER_USER = $reader.UserName
$env:GRAPH_TALKER_PASSWORD = $reader.GetNetworkCredential().Password
.\.venv\Scripts\python.exe -m meal_order_matching.ui --agraph
```

### Asking follow-up questions

**Max iterations** starts at 25. Enter a whole number from 1 to 100 for the next question. This demo setting remains in effect as you move between rounds. The limit applies separately to each submission. Higher limits can use more Claude credit. The reply shows the iteration count when GraphTalker reports it.

GraphTalker answers display headings, bold text, lists, code and simple tables. HTML stays literal.

The first question opens a conversation. Subsequent questions in the same page can use previous queries and evidence, even after closing **Ask the graph** or changing rounds. Choose **Earlier questions** to review past exchanges. Use **New conversation** to clear the displayed history and send the next question with a fresh context. Separate tabs and page reloads start independently. The demo lets a conversation expire after ten minutes without a new question. If the session ends, include the relevant details in your next question.

Try asking “Why was Round 1 deferred even though Ghost Kitchen offered 900 meals?” from Round 3. The app supplies the Round 1 records because you named the round. Then ask “What changed since the previous round?” The selected round supplies the default, so from Round 3 this compares Rounds 2 and 3. The prompt distinguishes missing evidence from failure. Check model-generated claims against the evidence.

If GraphTalker reaches the limit, you can raise it and send again. GraphTalker receives a follow-up in the current conversation. It may reuse available context, but the server can discard unfinished work. The demo never automatically resends a question. Claude may receive questions and graph excerpts.

The app uses the [GraphTalker web API](https://franz.com/agraph/support/documentation/9.1.0/graphtalker.html). It sends one `POST /stream` per question with `maxIterations` and `continue` and reads the final answer and iteration count. The optional `/eval` endpoint can remain disabled. Only the local server holds the instance address. The app sends heartbeats during a question and while the page waits for a follow-up. If the server reaches its process limit, allow unused instances time to expire.

## Implementation and checks

[ui.py](../src/meal_order_matching/ui.py) serves the local page and produces the standalone export. [ui_data.py](../src/meal_order_matching/ui_data.py) uses the same graph readers, matching policy and lifecycle evaluator as the CLI. [ui_queries.py](../src/meal_order_matching/ui_queries.py) executes only bundled query files. [ui_graphtalker.py](../src/meal_order_matching/ui_graphtalker.py) handles the optional model calls. The browser assets use standard HTML, CSS and JavaScript with no build step or external resources.

Run `python -m pytest -q meal_order_matching/tests` with the `test` and `agraph` extras installed. The UI tests use the real working RDF/XML and simulated service connections. Exercise both the local and AllegroGraph modes before relying on a live demonstration. The browser UI has no authority to approve, reserve or dispatch anything.
