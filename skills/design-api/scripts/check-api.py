#!/usr/bin/env python3
"""Check design-api's output: one service's API, data/api-<service>.md, in its form, its paths named for things, each
method doing what it means, each answer's status the one that applies, one error shape for every failure, every
example built from the fields it declares, and every name its JSON and routes carry in snake_case.

Usage: python3 check-api.py <folder> <service> <round> <requirements folder>
  folder:              the system folder: data/system.md (from design-system), data/decisions.md, and the API,
                       data/api-<the service's name in lower case, each run of other characters one hyphen>.md
  service:             the Level 1 service the API is of, as system.md names it
  round:               the approved design round, <design folder>/round-<N>/, holding stands.md
  requirements folder: holds data/requirements.md, from write-requirements

The API's form:
  # API: <service>

  ## Rules
  - <what it covers>: <the rule, as this API follows it> (<A<n>, …> | <Q<n> picked> | said: "<words>" | default: <why>)

  ## Errors
  - Shape: `<one line of JSON: one failure, as every endpoint answers it>`
    - `<field>` (<type>, required | optional): <what it is>.
  - `<code>` (<status or error>): <when it is answered>.

  ## Endpoints
  - `<component>`: <what it serves>.
    - `<endpoint>`: <what it's for> (A<n>, …).
      - Request: none.                        (or `Request:` with its fields under it)
      - Response (<status>):                  (or `Response (<status>): none.`; an HTTP route always gives its status)
        - `<field>` (<type>, required | optional): <what it is>.
      - Fails: none.                          (or `Fails:` with its failures under it)
        - <status or error> `<code>`: <what the caller sees>.
      - Example request: `<one line of JSON>`  (or `none.` when the request is none)
      - Example response: `<one line of JSON>` (or `none.` when the response is none)
  Each line is indented as shown, less the two spaces this help adds: a component at the margin, its endpoints two
  spaces in, their parts four, their fields and failures six, as design-system's endpoint blocks were.
An endpoint is an HTTP route, `<METHOD> <path>`, its query parameters after `?` (`?feed=&sort=`), or a command or a
function. A field in an object is `<parent>.<field>`, in a list `<list>[].<field>`. A request field named `{<name>}`
in the path goes in the path, one named after `?` in the query, any other in the body.

Fails, each FAIL line starting with its kind:
  - form:     the file missing or not in the form above: its title, `## Rules`, `## Errors`, `## Endpoints` in that order
              and nothing else, each line in its section's form, an endpoint's parts in order, a Response with no
              status on an HTTP route, an example `none.` where its part isn't, or JSON where it is;
  - service:  no data/system.md; the title not the service; the service no Level 1 service, or no Level 1 arrow
              bringing calls into it; a component line naming no component of its Level 2 that a numbered arrow comes
              into, or one such component with no line or no endpoint; an endpoint there twice;
  - paths:    a path segment that is an action word (the method says what is done: name the thing), its last word or
              its first when its last isn't plural; a collection (a path some route continues with `/{<id>}`, or
              that a POST creates in) not named in the plural;
  - methods:  a GET with a body field (it reads: what it needs goes in the path or the query); a PUT, PATCH or DELETE
              on a collection rather than one thing by its `{<id>}` or a single resource; a POST to one thing rather
              than a collection; a PATCH body field required (it changes part: each field optional), a PUT body field
              optional (it replaces the whole); one method and path twice;
  - statuses: an answer's status not the one its method takes (GET, PUT and PATCH 200, POST 201, DELETE 204); a 204
              with a body, or no body on another; a failure status under 400; a 404 on a route with no `{<id>}`; a 422
              on a route that takes nothing; a 409 on a GET, which changes nothing;
  - errors:   no `Shape:` line, or more than one; a shape that isn't a JSON object of its declared fields, with every
              required one, holding one of the codes; a code declared twice; a failure whose code isn't declared,
              or is declared with another status; a code no failure answers with;
  - examples: an example that isn't a JSON object, holds a field its part doesn't declare, or leaves out a required
              one where its parent is; a path's `{<name>}` that isn't a required request field; a query parameter
              that isn't a request field;
  - names:    a name that isn't snake_case, lower case letters and digits, words joined by `_` (the owner, November
              19th, 2026: "snake_case for every JSON field, browser-facing APIs included"): a request or response
              field, a shape field, a key in an example or the shape as deep as it goes, a path's `{<name>}`, a query
              name; a field's path (`<list>[].<field>`) is checked a segment at a time;
  - rests:   an endpoint not ending with its requirement ids; a rule not ending with ids, `Q<n> picked`,
              `said: "<words>"` or `default: <why>`; an id that is no requirement; a `Q<n>` decisions.md lacks;
  - term:     a `## Ruled out` term of stands.md, as a whole word or phrase whatever its case, in the API.
What stands is read with design-app's own `check-design.py` (parse_stands, ruled_terms, terms_in, norm), and
system.md with design-system's own `check-system.py` (parse), never a copy.
Prints each FAIL, then `FAILS: <n>` last; exits 1 when n > 0.
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK_DESIGN = os.path.join(HERE, "..", "..", "design-app", "scripts", "check-design.py")
CHECK_SYSTEM = os.path.join(HERE, "..", "..", "design-system", "scripts", "check-system.py")
DECISIONS_PY = os.path.join(HERE, "..", "..", "write-requirements", "scripts", "decisions.py")
SECTIONS = ("Rules", "Errors", "Endpoints")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
REF = r'(?:A\d+|Q\d+ (?:picked|answered)|said: "(?:[^"\\]|\\.)+")'
REFS = re.compile(r"^" + REF + r"(?:, " + REF + r")*$")
IDS = re.compile(r"^A\d+(?:, A\d+)*$")
REQ = re.compile(r"^\*\*(A\d+)\. .+\.\*\*\s*$", re.M)
RULE = re.compile(r"^- ([^`:][^:]*): (\S.*)$")
SHAPE = re.compile(r"^- Shape: `([^`]*)`$")
CODE = re.compile(r"^- `([^`]+)` \(([^()\s]+)\): (\S.*?)\.?$")
COMPONENT = re.compile(r"^- `([^`]+)`: (\S.*?)\.?$")
ENDPOINT = re.compile(r"^  - `([^`]+)`: (\S.*?)\.?$")
PART = re.compile(r"^    - (Request|Response|Fails)(?: \(([^()\s]+)\))?:( none\.?)?$")
FIELD = re.compile(r"^      - `([^`\s]+)` \(([^,()]+), (required|optional)\): (\S.*?)\.?$")
SHAPE_FIELD = re.compile(r"^  - `([^`\s]+)` \(([^,()]+), (required|optional)\): (\S.*?)\.?$")
FAILURE = re.compile(r"^      - (\S+) `([^`]+)`: (\S.*?)\.?$")
EXAMPLE = re.compile(r"^    - Example (request|response): (?:`([^`]*)`|(none)\.?)$")
PARTS = ("Request", "Response", "Fails", "Example request", "Example response")
ROUTE = re.compile(r"^(" + "|".join(METHODS) + r") (/\S*)$")
# words that say what a request does rather than what it acts on: the method says that
ACTIONS = set("""accept activate add apply approve archive assign attach block calculate cancel change check claim clear
close compute confirm connect copy create deactivate decline delete detach disable disconnect do download duplicate
edit enable execute fetch find flag generate get hide insert invite join leave list load lock login logout make mark
merge modify move mute open pause perform post preview process publish purge put read refresh register reject reload
remove rename reorder replace reset resolve restore resume retrieve revoke run save search select send set share show
signin signout signup sort start stop submit subscribe suspend sync toggle trigger undo unlock unmark unmute unpublish
unstar unsubscribe update upload upsert validate verify write""".split())
SNAKE = re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*")
IRREGULAR = {"people", "children", "men", "women", "data", "media", "criteria", "feet", "teeth", "mice", "geese"}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def api_name(service):
    """The file a service's API is in: `api-<service, lower case, each run of other characters one hyphen>.md`."""
    return "api-" + (re.sub(r"[^a-z0-9]+", "-", service.lower()).strip("-") or "service") + ".md"


def tail_paren(s):
    """(text before, inside) of the parenthesis that closes s, matched by depth; (s, None) when s doesn't end ')'."""
    s = s.rstrip()
    if s.endswith(")."):
        s = s[:-1]
    if not s.endswith(")"):
        return s, None
    depth = 0
    for i in range(len(s) - 1, -1, -1):
        depth += {")": 1, "(": -1}.get(s[i], 0)
        if depth == 0:
            return s[:i].rstrip(), s[i + 1:-1]
    return s, None


def route(name):
    """(method, path, [query names]) of an HTTP route; None for a command or a function."""
    m = ROUTE.match(name)
    if not m:
        return None
    path, _, query = m.group(2).partition("?")
    return m.group(1), path, [q.split("=", 1)[0] for q in query.split("&") if q.split("=", 1)[0]]


def params(path):
    return re.findall(r"\{([^{}/]+)\}", path)


def where(ep, field):
    """Where a request field goes: `path`, `query` or `body`."""
    r = route(ep["name"])
    if r and field in params(r[1]):
        return "path"
    if r and field in r[2]:
        return "query"
    return "body"


def parse_endpoints(comp, lines):
    """The endpoint blocks under a component line, and the form FAILs found reading them."""
    eps, fails, ep, part = [], [], None, None

    def at():
        return f"form: `{comp}`'s endpoint `{ep['name']}`" if ep else f"form: `{comp}`'s endpoints"

    for l in lines:
        e, p, x = ENDPOINT.match(l), PART.match(l), EXAMPLE.match(l)
        if e:
            purpose, ids = tail_paren(e.group(2))
            ep = {"name": e.group(1), "for": purpose, "ids": [], "seen": [], "status": None, "none": set(),
                  "Request": [], "Response": [], "Fails": [], "component": comp}
            if ids is None or not IDS.match(ids):
                fails.append(f"rests: `{comp}`'s endpoint `{ep['name']}` doesn't end with the requirement ids it serves")
            else:
                ep["ids"] = ids.split(", ")
            eps.append(ep)
            part = None
        elif ep is None:
            fails.append(f"{at()}: a line before the first `  - `<endpoint>`: <what it's for> (<ids>).`: "
                         f"{l.strip()[:60]}")
        elif p or x:
            name = p.group(1) if p else f"Example {x.group(1)}"
            want = PARTS[len(ep["seen"])] if len(ep["seen"]) < len(PARTS) else None
            if name != want:
                fails.append(f"{at()}: `{name}` where the form has " + (f"`{want}`" if want else "nothing more")
                             + f" ({', '.join(PARTS)}, in that order)")
            ep["seen"].append(name)
            if p:
                if p.group(2) and name != "Response":
                    fails.append(f"{at()}: `{name} ({p.group(2)})`: only the Response gives a status")
                if name == "Response":
                    ep["status"] = p.group(2)
                if p.group(3):
                    ep["none"].add(name)
                part = None if p.group(3) else name
            else:
                ep[name] = None if x.group(3) else x.group(2)
                part = None
        elif part in ("Request", "Response") and l.startswith("      - "):
            f = FIELD.match(l)
            if f:
                ep[part].append({"name": f.group(1), "type": f.group(2).strip(), "required": f.group(3) == "required",
                                 "what": f.group(4)})
            else:
                fails.append(f"{at()}: a {part.lower()} field not `- `<field>` (<type>, required|optional): <what it "
                             f"is>.`: {l.strip()[:60]}")
        elif part == "Fails" and l.startswith("      - "):
            f = FAILURE.match(l)
            if f:
                ep["Fails"].append({"status": f.group(1), "code": f.group(2), "sees": f.group(3)})
            else:
                fails.append(f"{at()}: a failure not `- <status> `<code>`: <what the caller sees>.`: "
                             f"{l.strip()[:60]}")
        else:
            fails.append(f"{at()}: a line the form doesn't have: {l.strip()[:60]}")
    for ep in eps:
        for name in PARTS:
            if name not in ep["seen"]:
                fails.append(f"form: `{comp}`'s endpoint `{ep['name']}` has no `{name}:` line")
        for name in ("Request", "Response", "Fails"):
            if name in ep["seen"] and name not in ep["none"] and not ep[name]:
                fails.append(f"form: `{comp}`'s endpoint `{ep['name']}`: `{name}:` with nothing under it; write "
                             f"`{name}: none.`")
        for kind in ("request", "response"):
            part, x = kind.capitalize(), f"Example {kind}"
            if x in ep["seen"] and (ep.get(x) is None) != (part in ep["none"]):
                fails.append(f"form: `{comp}`'s endpoint `{ep['name']}`: `{x}:` is `none.` exactly when "
                             f"`{part}:` is")
        if route(ep["name"]) and "Response" in ep["seen"] and not ep["status"]:
            fails.append(f"form: `{comp}`'s endpoint `{ep['name']}`: `Response (<status>):` gives the status it "
                         f"answers with")
    return eps, fails


def parse(text):
    """The API as check-api.py reads it, and the form FAILs found reading it."""
    api = {"service": None, "rules": [], "shape": None, "shape_fields": [], "codes": [], "components": [],
           "endpoints": []}
    fails = []
    lines = text.splitlines()
    first = next((l for l in lines if l.strip()), "")
    m = re.fullmatch(r"# API: (\S.*)", first.rstrip())
    if m:
        api["service"] = m.group(1).strip()
    else:
        fails.append("form: the first line isn't `# API: <service>`")
    heads, cur, body = [], None, {}
    for l in lines[lines.index(first) + 1 if first in lines else 0:]:
        if l.startswith("#"):
            if l.startswith("## ") and not l.startswith("### "):
                cur = l[3:].strip()
                heads.append(cur)
                body.setdefault(cur, [])
            else:
                fails.append(f"form: a heading the form doesn't have: {l[:60]}")
        elif l.strip():
            if cur is None:
                fails.append(f"form: text before `## Rules`: {l[:60]}")
            else:
                body[cur].append(l.rstrip())
    if heads != list(SECTIONS):
        fails.append(f"form: the sections are {heads}, not {', '.join(SECTIONS)}, in that order")
    for l in body.get("Rules", []):
        r = RULE.match(l)
        if not r:
            fails.append(f"form: Rules: a line not `- <what it covers>: <the rule> (<what it rests on>)`: {l[:70]}")
            continue
        rule, inside = tail_paren(r.group(2))
        api["rules"].append({"what": r.group(1).strip(), "rule": rule, "rests": inside})
        if inside is None or not (REFS.match(inside) or re.match(r"^default: \S", inside)):
            fails.append(f"rests: the rule `{r.group(1).strip()}` doesn't end `(A<n>, …)`, `(Q<n> picked)`, "
                         f"`(said: \"<words>\")` or `(default: <why>)`")
    shape_seen = False
    for l in body.get("Errors", []):
        s, c, f = SHAPE.match(l), CODE.match(l), SHAPE_FIELD.match(l)
        if s:
            if api["shape"] is not None:
                fails.append("errors: two `Shape:` lines: one shape answers every failure")
            api["shape"], shape_seen = s.group(1), True
        elif f and shape_seen:
            api["shape_fields"].append({"name": f.group(1), "type": f.group(2).strip(),
                                        "required": f.group(3) == "required", "what": f.group(4)})
        elif c:
            shape_seen = False
            api["codes"].append({"code": c.group(1), "status": c.group(2), "when": c.group(3)})
        else:
            fails.append(f"form: Errors: a line not `- Shape: `<JSON>``, a shape field under it `  - `<field>` "
                         f"(<type>, required|optional): <what it is>.`, or `- `<code>` (<status>): <when>.`: {l[:70]}")
    if api["shape"] is None and "Errors" in body:
        fails.append("errors: no `- Shape: `<JSON>`` line: the one shape every failure answers with")
    under = []
    for l in body.get("Endpoints", []):
        if l.startswith("- "):
            c = COMPONENT.match(l)
            if not c:
                fails.append(f"form: Endpoints: a line not `- `<component>`: <what it serves>.`: {l[:70]}")
                under.append((None, []))
            else:
                under.append((c.group(1), []))
        elif l.startswith("  ") and under:
            under[-1][1].append(l)
        else:
            fails.append(f"form: Endpoints: a line under no component: {l.strip()[:70]}")
    for comp, block in under:
        if comp is None:
            continue
        eps, bad = parse_endpoints(comp, block)
        fails += bad
        api["components"].append({"name": comp, "endpoints": eps})
        api["endpoints"] += eps
    return api, fails


def refs(api):
    """(where, rests) for each line of the API that rests on something: each endpoint's ids, each rule's rests."""
    out = [(f"`{ep['component']}`'s `{ep['name']}`", ", ".join(ep["ids"])) for ep in api["endpoints"] if ep["ids"]]
    out += [(f"the rule `{r['what']}`", r["rests"]) for r in api["rules"] if r["rests"] and REFS.match(r["rests"])]
    return out


def plural(word):
    return word in IRREGULAR or (len(word) > 2 and word.endswith("s") and not word.endswith(("ss", "us", "is")))


def words(segment):
    return [w.lower() for w in re.split(r"[-_.]|(?<=[a-z0-9])(?=[A-Z])", segment) if w]


def collections(api):
    """Each path that is a collection: one some route continues with `/{<id>}`, or that a POST creates in."""
    out = set()
    for ep in api["endpoints"]:
        r = route(ep["name"])
        if not r:
            continue
        segs = r[1].rstrip("/").split("/")
        for i, s in enumerate(segs):
            if i and re.fullmatch(r"\{[^{}/]+\}", s) and not re.fullmatch(r"\{[^{}/]+\}", segs[i - 1]):
                out.add("/".join(segs[:i]))
        if r[0] == "POST" and not re.fullmatch(r"\{[^{}/]+\}", segs[-1]):
            out.add("/".join(segs))
    return out


def check_paths(api, colls):
    fails, seen = [], set()
    for ep in api["endpoints"]:
        r = route(ep["name"])
        if not r:
            continue
        for s in r[1].strip("/").split("/"):
            if not s or s.startswith("{") or s in seen:
                continue
            w = words(s)
            if w and (w[-1] in ACTIONS or (w[0] in ACTIONS and not plural(w[-1]))):
                seen.add(s)
                fails.append(f"paths: `{s}` in `{ep['name']}` says what is done, not what it is done to: the method "
                             f"says what is done; name the thing")
    for c in sorted(colls):
        last = c.rstrip("/").split("/")[-1]
        w = words(last)
        if w and not plural(w[-1]) and last not in seen:
            fails.append(f"paths: `{c}` is a collection (a route continues it with an id, or a POST creates in it): "
                         f"name it in the plural")
    return fails


def check_methods(api, colls):
    fails, seen = [], {}
    for ep in api["endpoints"]:
        r = route(ep["name"])
        if not r:
            continue
        method, path, _ = r
        key = f"{method} {path}"
        if key in seen:
            fails.append(f"methods: `{key}` is there twice")
        seen[key] = True
        body = [f["name"] for f in ep["Request"] if where(ep, f["name"].split(".")[0].split("[]")[0]) == "body"]
        last = path.rstrip("/").split("/")[-1]
        one = bool(re.fullmatch(r"\{[^{}/]+\}", last)) or path.rstrip("/") not in colls
        if method in ("GET", "HEAD") and body:
            fails.append(f"methods: `{ep['name']}` reads, yet takes `{body[0]}` in a body: send what a GET needs in "
                         f"the path or the query")
        if method in ("PUT", "PATCH", "DELETE") and not one:
            fails.append(f"methods: `{ep['name']}` acts on the whole collection `{path}`: {method} one thing, by its "
                         f"`{{<id>}}` or as a single resource")
        if method == "POST" and re.fullmatch(r"\{[^{}/]+\}", last):
            fails.append(f"methods: `{ep['name']}` posts to one thing: POST creates in a collection")
        top = [f for f in ep["Request"] if where(ep, f["name"]) == "body"]
        if method == "PATCH":
            for f in top:
                if f["required"]:
                    fails.append(f"methods: `{ep['name']}` changes part, yet requires `{f['name']}`: each field a "
                                 f"PATCH takes is optional")
        if method == "PUT":
            for f in top:
                if not f["required"]:
                    fails.append(f"methods: `{ep['name']}` replaces the whole, yet `{f['name']}` is optional: a PUT "
                                 f"sends every field")
    return fails


def check_statuses(api):
    fails = []
    want = {"GET": "200", "HEAD": "200", "PUT": "200", "PATCH": "200", "POST": "201", "DELETE": "204"}
    for ep in api["endpoints"]:
        r = route(ep["name"])
        if not r:
            continue
        method, path, query = r
        st = ep["status"]
        if st and method in want and st != want[method]:
            fails.append(f"statuses: `{ep['name']}` answers {st}: a {method} answers {want[method]}")
        if st == "204" and "Response" not in ep["none"]:
            fails.append(f"statuses: `{ep['name']}` answers 204, which has no body, yet declares a response")
        if st and st != "204" and "Response" in ep["none"]:
            fails.append(f"statuses: `{ep['name']}` answers {st} with nothing: only a 204 has no body")
        takes = [f for f in ep["Request"] if where(ep, f["name"]) != "path"]
        for f in ep["Fails"]:
            s = f["status"]
            if not re.fullmatch(r"\d{3}", s) or int(s) < 400:
                fails.append(f"statuses: `{ep['name']}` fails with `{s}`: a failure's status is 400 or above")
            elif s == "404" and not params(path):
                fails.append(f"statuses: `{ep['name']}` fails with 404, but its path names nothing by id")
            elif s == "422" and not takes:
                fails.append(f"statuses: `{ep['name']}` fails with 422, but it takes nothing that could be wrong")
            elif s == "409" and method in ("GET", "HEAD"):
                fails.append(f"statuses: `{ep['name']}` fails with 409, but a GET changes nothing")
    return fails


def objects(value, path=""):
    """Each JSON object in an example, with its path: ("", {...}) for the whole, ("feed", {...}), ("items[]", {...})
    for each object in a list, as deep as it goes."""
    if isinstance(value, dict):
        yield path, value
        for k, v in value.items():
            yield from objects(v, f"{path}.{k}" if path else k)
    elif isinstance(value, list):
        for v in value:
            yield from objects(v, path + "[]")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)


def check_example(at, kind, text, fields, prefix="examples"):
    """An example: JSON, an object, holding only the declared fields, and each required one wherever its parent is.
    (FAILs, the value or None)."""
    try:
        value = json.loads(text)
    except ValueError as err:
        return [f"{prefix}: {at}'s {kind} isn't JSON: {err}"], None
    if not isinstance(value, dict):
        return [f"{prefix}: {at}'s {kind} isn't a JSON object `{{…}}`"], None
    fails, declared = [], {f["name"] for f in fields}
    for path, obj in objects(value):
        for k in obj:
            name = f"{path}.{k}" if path else k
            if name not in declared:
                fails.append(f"{prefix}: {at}'s {kind} holds `{name}`, which isn't declared")
        for f in fields:
            parent, _, key = f["name"].rpartition(".")
            if f["required"] and parent == path and key not in obj:
                fails.append(f"{prefix}: {at}'s {kind} leaves out `{f['name']}`, which is required")
    return fails, value


def check_examples(api):
    fails = []
    for ep in api["endpoints"]:
        at = f"`{ep['name']}`"
        req = {f["name"]: f for f in ep["Request"]}
        r = route(ep["name"])
        for p in params(r[1] if r else ep["name"]):
            if not (p in req and req[p]["required"]):
                fails.append(f"examples: {at} takes `{{{p}}}`, which its request doesn't declare as a required field")
        for q in (r[2] if r else []):
            if q not in req:
                fails.append(f"examples: {at} takes `?{q}=`, which its request doesn't declare")
        for kind in ("request", "response"):
            text = ep.get(f"Example {kind}")
            if text is not None:
                fails += check_example(at, f"example {kind}", text, ep[kind.capitalize()])[0]
    return fails


def snake(name):
    """Whether a name is snake_case: lower case letters and digits, words joined by `_`; a field's path
    (`items[].feed_name`) is checked a segment at a time, each less its `[]`."""
    return all(SNAKE.fullmatch(s[:-2] if s.endswith("[]") else s) for s in name.split("."))


def check_names(api):
    """Every name the API's JSON or its routes carry is snake_case: each field, the error shape's fields and keys, each
    example's keys as deep as they go, each path's `{<name>}` and each query name."""
    fails, how = [], "write it in snake_case: lower case letters and digits, words joined by `_`"

    def keys(at, text):
        try:
            value = json.loads(text)
        except ValueError:
            return  # not JSON: the examples: or errors: check says so
        for path, obj in objects(value):
            for k in obj:
                if not snake(k):
                    fails.append(f"names: {at} key `{k}` isn't snake_case: {how}")

    for f in api["shape_fields"]:
        if not snake(f["name"]):
            fails.append(f"names: the error shape's field `{f['name']}` isn't snake_case: {how}")
    if api["shape"] is not None:
        keys("the error shape's", api["shape"])
    for ep in api["endpoints"]:
        at = f"`{ep['name']}`'s"
        r = route(ep["name"])
        for p in params(r[1] if r else ep["name"]):
            if not snake(p):
                fails.append(f"names: {at} path parameter `{{{p}}}` isn't snake_case: {how}")
        for q in (r[2] if r else []):
            if not snake(q):
                fails.append(f"names: {at} query parameter `?{q}=` isn't snake_case: {how}")
        for part in ("Request", "Response"):
            for f in ep[part]:
                if not snake(f["name"]):
                    fails.append(f"names: {at} {part.lower()} field `{f['name']}` isn't snake_case: {how}")
            if ep.get(f"Example {part.lower()}") is not None:
                keys(f"{at} example {part.lower()}", ep[f"Example {part.lower()}"])
    return list(dict.fromkeys(fails))


def check_errors(api):
    fails, codes = [], {}
    for c in api["codes"]:
        if c["code"] in codes:
            fails.append(f"errors: the code `{c['code']}` is declared twice")
        codes[c["code"]] = c["status"]
    if api["shape"] is not None:
        bad, value = check_example("the error shape", "example", api["shape"], api["shape_fields"], "errors")
        fails += bad
        if value is not None and not any(s in codes for s in strings(value)):
            fails.append("errors: the shape holds none of the declared codes: show one failure as it is answered")
    used = set()
    for ep in api["endpoints"]:
        for f in ep["Fails"]:
            used.add(f["code"])
            if f["code"] not in codes:
                fails.append(f"errors: `{ep['name']}` fails with `{f['code']}`, which `## Errors` doesn't declare: "
                             f"every failure answers in the one shape, with a declared code")
            elif codes[f["code"]] != f["status"]:
                fails.append(f"errors: `{ep['name']}` answers `{f['code']}` with {f['status']}, but it is declared "
                             f"with {codes[f['code']]}")
    for c in api["codes"]:
        if c["code"] not in used:
            fails.append(f"errors: no failure answers with `{c['code']}`: declare only the codes used")
    return fails


def check_rests(api, req_text, decisions):
    fails = []
    ids = set(REQ.findall(req_text))
    qs = {q["id"] for q in decisions["questions"]} if decisions else set()
    for at, rests in refs(api):
        for m in re.finditer(REF, rests):
            r = m.group(0)
            if r.startswith("said: "):
                continue
            rid = r.split(" ")[0]
            if rid.startswith("A") and rid not in ids:
                fails.append(f"rests: {at} names {rid}, which is no requirement")
            if rid.startswith("Q") and rid not in qs:
                fails.append(f"rests: {at} rests on {r}, but decisions.md has no {rid}")
    return fails


def check_service(api, service, sysm):
    """The API joined to system.md: its service, called over a Level 1 arrow, each component that serves it."""
    fails = []
    if api["service"] is not None and api["service"] != service:
        fails.append(f"service: the title names `{api['service']}`, not `{service}`")
    boxes = {b["name"]: b["kind"] for b in sysm["boxes"]}
    if boxes.get(service) != "service":
        return fails + [f"service: `{service}` is no Level 1 service in system.md"]
    if not any(a["to"] == service for a in sysm["arrows"]):
        return fails + [f"service: no Level 1 arrow brings calls into `{service}`: it has no API"]
    lv = next((lv for lv in sysm["levels"] if lv["service"] == service), None)
    comps = {c["name"] for c in lv["components"]} if lv else set()
    serving = [c["to"] for c in (lv["carried"] if lv else []) if c["to"] in comps]
    named = [c["name"] for c in api["components"]]
    for c in api["components"]:
        if c["name"] not in serving:
            fails.append(f"service: `{c['name']}` is no component of {service}'s Level 2 that a numbered arrow "
                         f"comes into")
        elif not c["endpoints"]:
            fails.append(f"service: `{c['name']}` serves no endpoint")
    for s in dict.fromkeys(serving):
        if s not in named:
            fails.append(f"service: `{s}` takes Level 1's calls into {service}, and the API has no line for it")
    names = [ep["name"] for ep in api["endpoints"]]
    for n in sorted({n for n in names if names.count(n) > 1}):
        fails.append(f"service: `{n}` is there twice")
    return fails


def check_terms(text, rnd, cd):
    p = os.path.join(rnd, "stands.md")
    if not os.path.isfile(p):
        return [f"term: no stands.md in {rnd}: what stands, from design-app"]
    st = read(p)
    head = re.match(r"# What stands: (.+?)\s*$", st.lstrip().splitlines()[0] if st.strip() else "")
    secs, form = cd.parse_stands(st, head.group(1) if head else "<app>")
    if form:
        return [f"term: stands.md isn't in its form: {form[0]}"]
    terms = cd.ruled_terms(secs)
    fails = []
    for n, line in enumerate(text.splitlines(), 1):
        found = cd.terms_in(cd.norm(line), terms) if terms else []
        if found:
            fails.append(f"term: line {n} uses a Ruled out term: {', '.join(found)}")
    return fails


def check(folder, service, rnd, req_folder):
    """(the FAILs, the API as read, or None when there is no file)."""
    data = os.path.join(folder, "data")
    try:
        text = read(os.path.join(data, api_name(service)))
    except OSError:
        return [f"form: no data/{api_name(service)}: {service}'s API"], None
    api, fails = parse(text)
    try:
        sysm, _ = load("check_system", CHECK_SYSTEM).parse(read(os.path.join(data, "system.md")))
        fails += check_service(api, service, sysm)
    except OSError:
        fails.append("service: no data/system.md: the service's Level 2, from design-system")
    try:
        req_text = read(os.path.join(req_folder, "data", "requirements.md"))
    except OSError:
        req_text = None
        fails.append(f"rests: no {os.path.join(req_folder, 'data', 'requirements.md')}")
    try:
        decisions = load("decisions", DECISIONS_PY).parse(read(os.path.join(data, "decisions.md")))
    except OSError:
        decisions = None
    colls = collections(api)
    fails += check_paths(api, colls) + check_methods(api, colls) + check_statuses(api) + check_errors(api)
    fails += check_examples(api) + check_names(api)
    if req_text is not None:
        fails += check_rests(api, req_text, decisions)
    fails += check_terms(text, rnd, load("check_design", CHECK_DESIGN))
    return fails, api


if __name__ == "__main__":
    args = sys.argv[1:]
    if len(args) != 4:
        print(__doc__)
        sys.exit(2)
    fails, _ = check(args[0], args[1], args[2].rstrip("/") or "/", args[3])
    for f in fails:
        print(f"FAIL {f}")
    print(f"FAILS: {len(fails)}")
    sys.exit(1 if fails else 0)
