"""Explore the three-round meal-order example locally or export an offline copy."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import secrets
import sys

from . import ui_graphtalker
from .graph_io import OfflineReader
from .model import InputValidationError
from .ui_data import build_demo
from .ui_queries import context_graph_queries, query_library


WEB = Path(__file__).with_name("web")
ONTOLOGY = WEB.parents[3] / "ontologies" / "process_model_with_examples.rdf"


def read_scenario(reader):
    data = build_demo(reader)
    data["queries"] = query_library(reader)
    return data


def load_scenario(ontology=None):
    """Capture the same inputs for the replay and the saved query previews."""
    if ontology is not None:
        return read_scenario(OfflineReader(ontology))
    from .adapter import AllegroGraphReader, connect_from_environment
    with connect_from_environment() as connection:
        return read_scenario(AllegroGraphReader(connection))


def page(data, *, agraph=False, token=None):
    """Produce one dependency-free page. Exports never include a server token."""
    source = "AllegroGraph" if agraph else "RDF/XML"
    model = dict(data, source=source, token=token, contextGraphs=context_graph_queries(),
                 nativeUrl=ui_graphtalker.native_url() if agraph else None)
    if token:
        model["chat"] = dict(defaultIterations=ui_graphtalker.DEFAULT_ITERATIONS,
                             maxIterations=ui_graphtalker.MAX_ITERATIONS,
                             heartbeatSeconds=ui_graphtalker.HEARTBEAT_SECONDS,
                             idleSeconds=ui_graphtalker.IDLE_SECONDS)
    # The JSON is inside a script element, even in the standalone file.
    payload = json.dumps(model, allow_nan=False).replace("<", "\\u003c")
    return ((WEB / "index.html").read_text(encoding="utf-8")
            .replace("/*STYLES*/", (WEB / "style.css").read_text(encoding="utf-8"))
            .replace("/*SCRIPT*/", (WEB / "app.js").read_text(encoding="utf-8"))
            .replace("<!--MODEL-->", payload))


def create_app(data, *, agraph=False):
    from flask import Flask, abort, jsonify, request

    app = Flask(__name__, static_folder=None)
    app.config.update(MAX_CONTENT_LENGTH=32768, TRUSTED_HOSTS=["127.0.0.1", "localhost"])
    token = secrets.token_urlsafe() if agraph and ui_graphtalker.configured() else None
    chats = ui_graphtalker.Conversations()
    html = page(data, agraph=agraph, token=token)

    @app.after_request
    def private(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    @app.get("/")
    def index():
        return html

    def chat_request():
        supplied = request.headers.get("X-Meal-Session", "")
        if not token or not supplied.isascii() or not secrets.compare_digest(supplied, token):
            abort(403)
        return request.get_json(silent=True)

    @app.post("/api/heartbeat")
    def heartbeat():
        payload = chat_request()
        if not isinstance(payload, dict) or not chats.heartbeat(payload.get("conversation")):
            return "", 410
        return "", 204

    @app.post("/api/ask")
    def ask():
        payload = chat_request()
        if not isinstance(payload, dict):
            return jsonify(error="Expected a question and a round."), 400
        try:
            reply = chats.ask(payload.get("question"), payload.get("round"),
                              max_iterations=payload.get("maxIterations", ui_graphtalker.DEFAULT_ITERATIONS),
                              conversation=payload.get("conversation"),
                              follow_up=payload.get("continue", False))
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        except ui_graphtalker.ConversationExpired as exc:
            return jsonify(error=str(exc)), 410
        except RuntimeError as exc:
            return jsonify(error=str(exc)), 502
        return jsonify(answer=reply.answer, iterations=reply.iterations,
                       limitReached=reply.limit_reached, conversation=reply.conversation)

    return app


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--ontology", type=Path, help="Local working ontology (default source)")
    source.add_argument("--agraph", action="store_true", help="Read your existing AllegroGraph repository")
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--export", type=Path, help="New self-contained HTML file from local RDF/XML")
    action.add_argument("--port", type=int, default=5050, help="Local server port (default 5050)")
    args = parser.parse_args(argv)
    if args.export and args.agraph:
        parser.error("Standalone exports use local RDF/XML. Omit --agraph.")
    if args.export and args.export.suffix.lower() != ".html":
        parser.error("Choose a new .html filename.")
    if not 1 <= args.port <= 65535:
        parser.error("Choose a port between 1 and 65535.")
    try:
        print("Reading the example, evaluating three rounds and running saved queries…", flush=True)
        data = load_scenario(None if args.agraph else args.ontology or ONTOLOGY)
        if args.export:
            args.export.parent.mkdir(parents=True, exist_ok=True)
            with args.export.open("x", encoding="utf-8") as out:
                out.write(page(data))
            print(f"Open {args.export.resolve()} in your browser.")
            return 0
        app = create_app(data, agraph=args.agraph)
    except (FileExistsError, FileNotFoundError, InputValidationError) as exc:
        print(f"Cannot load or export the scenario. {exc}", file=sys.stderr)
        return 2
    except ImportError as exc:
        print(f"Missing UI dependency ({exc.name}). Install meal_order_matching[ui,agraph].",
              file=sys.stderr)
        return 2
    except Exception as exc:
        if not args.agraph:
            raise
        print(f"AllegroGraph read failed ({type(exc).__name__}). Check the connection "
              "settings and the loaded lifecycle example.", file=sys.stderr)
        return 2
    app.run(host="127.0.0.1", port=args.port, use_reloader=False, debug=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
