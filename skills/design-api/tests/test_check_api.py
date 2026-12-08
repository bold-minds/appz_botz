"""Unit test: scripts/check-api.py catches each of the contract's checks, one row per rule, each broken one way; the
right folder passes. The folder is the revise case's frozen system, its API the Found It one, with the case's design
and requirements beside it. No model; a few seconds.

Run: python3 -m unittest discover -s <this folder> -p 'test_*.py'
"""
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "check-api.py")
CASE = os.path.join(HERE, "cases", "revise-items-program", "case")
SERVICE = "Items program"
API, MD, DEC = "system/data/api-items-program.md", "system/data/system.md", "system/data/decisions.md"
STANDS, REQS = "design/round-1/stands.md", "requirements/data/requirements.md"
with open(os.path.join(CASE, API), encoding="utf-8") as _f:
    API_TEXT = _f.read()
# the Errors section as written, to move it out of its place
ERRORS = API_TEXT[API_TEXT.index("## Errors"):API_TEXT.index("## Endpoints")]
# the photo endpoint's block as written, to write it twice
PHOTO = API_TEXT[API_TEXT.index("  - `GET /items/{id}/photo`"):API_TEXT.index("  - `PATCH /items/{id}`")]
PATCH = "  - `PATCH /items/{id}`:"
PATCH_RESPONSE = "    - Response (200):\n      - `id` (string, required): the item's id.\n      - `claimed`"
GET_FAILS = "    - Fails: none.\n    - Example request: none.\n"
SHAPE = '- Shape: `{"error": {"code": "not_found", "message": "No item has the id it-99."}}`'
PHOTO_RESPONSE = ("    - Response (200):\n      - `photo` (JPEG image, required): the photo.\n")
PHOTO_EXAMPLE = "    - Example response: `{\"photo\": \"<the photo's JPEG bytes>\"}`"

# (row, the change: (old, new) in the API, (file, old, new), a list of those, or ("rm", a file); the FAIL it must
# print, its kind first; None means it passes)
ROWS = [
    ("right", None, None),
    # form
    ("no API file", ("rm", API), "form: no data/api-items-program.md"),
    ("a first line not `# API: <service>`", ("# API: Items program", "# Items program API"), "form: the first line"),
    ("a heading the form doesn't have", ("## Endpoints", "### Notes\n\n## Endpoints"),
     "form: a heading the form doesn't have"),
    ("text before `## Rules`", ("\n## Rules", "\nThe board's API.\n\n## Rules"), "form: text before `## Rules`"),
    ("the sections out of order", [(API, ERRORS, ""), (API, "## Rules", ERRORS + "## Rules")],
     "form: the sections are"),
    ("a section the form doesn't have", ("## Endpoints", "## Notes\n- none: none (default: none)\n\n## Endpoints"),
     "form: the sections are"),
    ("a rule line not in the form", ("## Errors", "Paths name things.\n\n## Errors"), "form: Rules: a line not"),
    ("a Shape field not in its form", ("  - `error` (object, required): what went wrong.",
                                       "  - `error` (object): what went wrong."), "form: Errors: a line not"),
    ("an endpoint's parts out of order", (GET_FAILS, "    - Example request: none.\n    - Fails: none.\n"),
     "form: `routes`'s endpoint `GET /items`: `Example request` where the form has `Fails`"),
    ("an endpoint with no example response", ('    - Example response: `{"id": "it-12", "added": "2026-12-03"}`\n',
                                              ""),
     "form: `routes`'s endpoint `POST /items` has no `Example response:` line"),
    ("a Response with no status on an HTTP route", ("    - Response (201):", "    - Response:"),
     "form: `routes`'s endpoint `POST /items`: `Response (<status>):` gives the status"),
    ("a status on a part that isn't the Response", ("    - Fails:\n      - 422", "    - Fails (422):\n      - 422"),
     "form: `routes`'s endpoint `POST /items`: `Fails (422)`: only the Response gives a status"),
    ("`Request:` with nothing under it", ("    - Request: none.\n", "    - Request:\n"),
     "form: `routes`'s endpoint `GET /items`: `Request:` with nothing under it"),
    ("a request field not in its form", ("`what` (string, required): what it is.", "`what` (string): what it is."),
     "form: `routes`'s endpoint `POST /items`: a request field not"),
    ("an example `none.` where its part isn't", ('    - Example request: `{"what": "A blue umbrella", "where": "Meeting '
                                                 'room 2", "photo": "<the photo\'s JPEG bytes>"}`',
                                                 "    - Example request: none."),
     "form: `routes`'s endpoint `POST /items`: `Example request:` is `none.` exactly when `Request:` is"),
    ("an example JSON where its part is none", ("    - Example request: none.", "    - Example request: `{}`"),
     "form: `routes`'s endpoint `GET /items`: `Example request:` is `none.` exactly when `Request:` is"),
    ("a failure without a code", ("      - 422 `invalid`: what it is", "      - 422: what it is"),
     "form: `routes`'s endpoint `POST /items`: a failure not"),
    ("a line under no component", ("## Endpoints\n", "## Endpoints\nThe board's calls.\n"),
     "form: Endpoints: a line under no component"),
    # service
    ("no system.md", ("rm", MD), "service: no data/system.md"),
    ("the title not the service", ("# API: Items program", "# API: Items"),
     "service: the title names `Items`, not `Items program`"),
    ("the service no Level 1 service", (MD, "`Items program` (service)", "`Items program` (infrastructure)"),
     "service: `Items program` is no Level 1 service"),
    ("no Level 1 arrow into the service", (MD, "- (1) `Board` -> `Items program`, HTTP",
                                           "- (1) `Items program` -> `Board`, HTTP"),
     "service: no Level 1 arrow brings calls into `Items program`"),
    ("a component line for a component no numbered arrow comes into", ("- `routes`: the items", "- `items`: the items"),
     "service: `items` is no component of Items program's Level 2 that a numbered arrow comes into"),
    ("the serving component with no line", ("- `routes`: the items", "- `items`: the items"),
     "service: `routes` takes Level 1's calls into Items program, and the API has no line for it"),
    ("an endpoint there twice", (PATCH, PHOTO + PATCH), "service: `GET /items/{id}/photo` is there twice"),
    # paths
    ("an action word as a path's last word", (PATCH, "  - `POST /items/{id}/claim`:"),
     "paths: `claim` in `POST /items/{id}/claim` says what is done"),
    ("an action word first, its last word singular", (PATCH, "  - `PATCH /items/{id}/mark-claimed`:"),
     "paths: `mark-claimed` in `PATCH /items/{id}/mark-claimed` says what is done"),
    ("an action word first, its last word plural, right", ("  - `GET /items/{id}/photo`:",
                                                           "  - `GET /items/{id}/read-batches`:"), None),
    ("a collection named in the singular", (PATCH, "  - `PATCH /item/{id}`:"), "paths: `/item` is a collection"),
    # methods
    ("a GET with a body field", ("      - `id` (string, required): the item's id.\n    - Response (200):\n      - `photo`",
                                 "      - `id` (string, required): the item's id.\n      - `size` (string, optional): "
                                 "how big.\n    - Response (200):\n      - `photo`"),
     "methods: `GET /items/{id}/photo` reads, yet takes `size` in a body"),
    ("a DELETE on a collection", (PATCH, "  - `DELETE /items`:"), "methods: `DELETE /items` acts on the whole collection"),
    ("a PATCH on a collection", (PATCH, "  - `PATCH /items`:"), "methods: `PATCH /items` acts on the whole collection"),
    ("a POST to one thing", (PATCH, "  - `POST /items/{id}`:"), "methods: `POST /items/{id}` posts to one thing"),
    ("a PATCH requiring a body field", ("`claimed` (boolean, optional)", "`claimed` (boolean, required)"),
     "methods: `PATCH /items/{id}` changes part, yet requires `claimed`"),
    ("a PUT with an optional body field", (PATCH, "  - `PUT /items/{id}`:"),
     "methods: `PUT /items/{id}` replaces the whole, yet `claimed` is optional"),
    ("one method and path twice", ("  - `GET /items/{id}/photo`:", "  - `GET /items?id=`:"),
     "methods: `GET /items` is there twice"),
    # statuses
    ("a GET answering 201", ("    - Response (200):", "    - Response (201):"),
     "statuses: `GET /items` answers 201: a GET answers 200"),
    ("a POST answering 200", ("    - Response (201):", "    - Response (200):"),
     "statuses: `POST /items` answers 200: a POST answers 201"),
    ("a DELETE answering 200", (PATCH, "  - `DELETE /items/{id}`:"),
     "statuses: `DELETE /items/{id}` answers 200: a DELETE answers 204"),
    ("a 204 with a body", [(API, PATCH, "  - `DELETE /items/{id}`:"),
                           (API, PATCH_RESPONSE, PATCH_RESPONSE.replace("(200)", "(204)"))],
     "statuses: `DELETE /items/{id}` answers 204, which has no body, yet declares a response"),
    ("a 200 with no body", [(API, PHOTO_RESPONSE, "    - Response (200): none.\n"),
                            (API, PHOTO_EXAMPLE, "    - Example response: none.")],
     "statuses: `GET /items/{id}/photo` answers 200 with nothing"),
    ("a failure status under 400", ("      - 404 `not_found`: no item of that id, or",
                                    "      - 302 `not_found`: no item of that id, or"),
     "statuses: `GET /items/{id}/photo` fails with `302`"),
    ("a 404 on a route with no {id}", (GET_FAILS, "    - Fails:\n      - 404 `not_found`: the box is gone.\n"
                                       "    - Example request: none.\n"),
     "statuses: `GET /items` fails with 404, but its path names nothing by id"),
    ("a 422 on a route that takes nothing", (GET_FAILS, "    - Fails:\n      - 422 `invalid`: the box is odd.\n"
                                             "    - Example request: none.\n"),
     "statuses: `GET /items` fails with 422, but it takes nothing"),
    ("a 409 on a GET", (GET_FAILS, "    - Fails:\n      - 409 `not_found`: the box is busy.\n"
                        "    - Example request: none.\n"),
     "statuses: `GET /items` fails with 409, but a GET changes nothing"),
    # errors
    ("no Shape", (SHAPE + "\n", ""), "errors: no `- Shape:"),
    ("two Shapes", (SHAPE, SHAPE + "\n" + SHAPE), "errors: two `Shape:` lines"),
    ("a Shape that isn't JSON", (SHAPE, "- Shape: `{error: not_found}`"), "errors: the error shape's example isn't JSON"),
    ("a Shape holding an undeclared field", ('{"code": "not_found", "message"', '{"code": "not_found", "status": 404, '
                                                                                  '"message"'),
     "errors: the error shape's example holds `error.status`"),
    ("a Shape leaving out a required field", (', "message": "No item has the id it-99."', ""),
     "errors: the error shape's example leaves out `error.message`"),
    ("a Shape holding no declared code", ('{"code": "not_found", "message"', '{"code": "missing", "message"'),
     "errors: the shape holds none of the declared codes"),
    ("a code declared twice", ("- `invalid` (422)", "- `not_found` (404): again.\n- `invalid` (422)"),
     "errors: the code `not_found` is declared twice"),
    ("a failure with an undeclared code", ("      - 422 `invalid`:", "      - 422 `empty`:"),
     "errors: `POST /items` fails with `empty`, which `## Errors` doesn't declare"),
    ("a failure's code under another status", ("      - 500 `not_saved`: the photo", "      - 503 `not_saved`: the photo"),
     "errors: `POST /items` answers `not_saved` with 503, but it is declared with 500"),
    ("a declared code nothing uses", ("- `invalid` (422)", "- `gone` (410): the item was claimed.\n- `invalid` (422)"),
     "errors: no failure answers with `gone`"),
    # examples
    ("an example that isn't JSON", ('Example response: `{"id": "it-12", "added": "2026-12-03"}`',
                                    "Example response: `{id: it-12}`"),
     "examples: `POST /items`'s example response isn't JSON"),
    ("an example that isn't an object", ('Example response: `{"id": "it-12", "added": "2026-12-03"}`',
                                         'Example response: `["it-12"]`'),
     "examples: `POST /items`'s example response isn't a JSON object"),
    ("an example holding an undeclared field", ('"what": "A blue umbrella", "where"',
                                                '"what": "A blue umbrella", "colour": "blue", "where"'),
     "examples: `GET /items`'s example response holds `items[].colour`, which isn't declared"),
    ("an example leaving out a required field in a list", ('"where": "Meeting room 2", "added"', '"added"'),
     "examples: `GET /items`'s example response leaves out `items[].where`, which is required"),
    ("an example leaving out an optional field, right", (', "photo": "<the photo\'s JPEG bytes>"}`\n    - Example '
                                                         'response: `{"id": "it-12"',
                                                         '}`\n    - Example response: `{"id": "it-12"'), None),
    ("a path's {id} not a required request field", ("      - `id` (string, required): the item's id.",
                                                     "      - `id` (string, optional): the item's id."),
     "examples: `GET /items/{id}/photo` takes `{id}`, which its request doesn't declare as a required field"),
    ("a query parameter not declared", ("  - `GET /items`:", "  - `GET /items?q=`:"),
     "examples: `GET /items?q=` takes `?q=`, which its request doesn't declare"),
    ("a query parameter declared, right", [(API, "  - `GET /items`:", "  - `GET /items?q=`:"),
                                           (API, "    - Request: none.\n    - Response (200):\n      - `items` (list",
                                            "    - Request:\n      - `q` (string, optional): words to look for.\n"
                                            "    - Response (200):\n      - `items` (list"),
                                           (API, "    - Example request: none.\n    - Example response: `{\"items\"",
                                            "    - Example request: `{\"q\": \"umbrella\"}`\n    - Example response: "
                                            "`{\"items\"")], None),
    # names
    ("a request field not snake_case", ("`what` (string, required): what it is.", "`whatItIs` (string, required): "
                                                                                  "what it is."),
     "names: `POST /items`'s request field `whatItIs` isn't snake_case"),
    ("a response field in a list not snake_case", ("`items[].added` (date", "`items[].addedOn` (date"),
     "names: `GET /items`'s response field `items[].addedOn` isn't snake_case"),
    ("an error shape field not snake_case", ("`error.message` (string", "`error.errorMessage` (string"),
     "names: the error shape's field `error.errorMessage` isn't snake_case"),
    ("an error shape key not snake_case", ('"message": "No item', '"Message": "No item'),
     "names: the error shape's key `Message` isn't snake_case"),
    ("an example key in a list not snake_case", ('"added": "2026-12-07", "photo": false',
                                                 '"added": "2026-12-07", "hasPhoto": false'),
     "names: `GET /items`'s example response key `hasPhoto` isn't snake_case"),
    ("a path parameter not snake_case", ("  - `GET /items/{id}/photo`:", "  - `GET /items/{itemId}/photo`:"),
     "names: `GET /items/{itemId}/photo`'s path parameter `{itemId}` isn't snake_case"),
    ("a query name not snake_case", ("  - `GET /items`:", "  - `GET /items?sortBy=`:"),
     "names: `GET /items?sortBy=`'s query parameter `?sortBy=` isn't snake_case"),
    ("a snake_case name of two words, right", [(API, "  - `GET /items`:", "  - `GET /items?sort_by=`:"),
                                              (API, "    - Request: none.\n    - Response (200):\n      - `items` (list",
                                               "    - Request:\n      - `sort_by` (string, optional): how the box is "
                                               "ordered.\n    - Response (200):\n      - `items` (list"),
                                              (API, "    - Example request: none.\n    - Example response: `{\"items\"",
                                               "    - Example request: `{\"sort_by\": \"where\"}`\n    - Example "
                                               "response: `{\"items\"")], None),
    # rests
    ("no requirements.md", ("rm", REQS), "rests: no "),
    ("an endpoint not ending with its ids", ("newest first, for In the box (A1, A2).", "newest first, for In the box."),
     "rests: `routes`'s endpoint `GET /items` doesn't end with the requirement ids"),
    ("an id that is no requirement", ("if there is one (A3).", "if there is one (A9)."),
     "rests: `routes`'s `POST /items` names A9, which is no requirement"),
    ("a rule resting on nothing", (" (default: the status says what happened before the body is read)", ""),
     "rests: the rule `answers` doesn't end"),
    ("a rule resting on prose", ("(default: the status says", "(the status says"), "rests: the rule `answers` doesn't end"),
    ("a rule resting on a question with prose after it", ("(default: one shape, so the board",
                                                          "(Q2 picked; one shape, so the board"),
     "rests: the rule `failures` doesn't end"),
    ("a rule resting on a Q decisions.md lacks", ("(default: one shape, so the board handles every failure the same way)",
                                                  "(Q7 picked)"),
     "rests: the rule `failures` rests on Q7 picked, but decisions.md has no Q7"),
    ("a rule resting on a question decisions.md has, right", ("(default: one shape, so the board handles every failure "
                                                              "the same way)", "(Q2 picked)"), None),
    ("a rule resting on the owner's words, right", ("(default: one shape, so the board handles every failure the same "
                                                    "way)", '(said: "On a small server the office already has")'), None),
    ("a new rule resting on a default with its reason, right",
     ("\n## Errors", "\n- photos: sent as the image the camera took (default: the phone sends what it has)\n\n## Errors"),
     None),
    # term
    ("a Ruled out term in an example", ('"what": "A blue umbrella"', '"what": "confirm first"'),
     "term: line"),
    ("a Ruled out term in a rule", ("and the board shows its message", "and the board shows its message, no confirm "
                                                                        "first"), "term: line"),
    ("no stands.md", ("rm", STANDS), "term: no stands.md"),
]


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


class TestCheckApi(unittest.TestCase):
    def test_rules(self):
        for name, change, want in ROWS:
            with self.subTest(name), tempfile.TemporaryDirectory() as root:
                c = os.path.join(root, "case")
                shutil.copytree(CASE, c)
                if change and change[0] == "rm":
                    os.remove(os.path.join(c, change[1]))
                elif change:
                    for one in change if isinstance(change, list) else [change]:
                        path, old, new = (API, *one) if len(one) == 2 else one
                        text = read(os.path.join(c, path))
                        self.assertIn(old, text)
                        with open(os.path.join(c, path), "w", encoding="utf-8") as f:
                            f.write(text.replace(old, new, 1))
                p = subprocess.run([sys.executable, SCRIPT, os.path.join(c, "system"), SERVICE,
                                    os.path.join(c, "design", "round-1"), os.path.join(c, "requirements")],
                                   capture_output=True, text=True)
                lines = p.stdout.splitlines()
                fails = [l[5:] for l in lines if l.startswith("FAIL ")]
                if want is None:
                    self.assertEqual(lines[-1:], ["FAILS: 0"], p.stdout + p.stderr)
                    self.assertEqual(p.returncode, 0)
                else:
                    self.assertTrue(any(f.startswith(want) for f in fails), f"{want!r} not in {fails}")
                    self.assertEqual(lines[-1], f"FAILS: {len(fails)}")
                    self.assertEqual(p.returncode, 1)

    def test_api_name(self):
        """An API's file is named from its service: lower case, each run of other characters one hyphen."""
        spec = importlib.util.spec_from_file_location("check_api", SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        for service, want in (("Items program", "api-items-program.md"), ("Board", "api-board.md"),
                              ("API & sync (v2)", "api-api-sync-v2.md")):
            self.assertEqual(mod.api_name(service), want)

    def test_usage(self):
        for args in ([], ["a"], ["a", "b", "c"], ["a", "b", "c", "d", "e"]):
            with self.subTest(args):
                p = subprocess.run([sys.executable, SCRIPT] + args, capture_output=True, text=True)
                self.assertEqual(p.returncode, 2)
                self.assertIn("Usage:", p.stdout)


if __name__ == "__main__":
    unittest.main()
