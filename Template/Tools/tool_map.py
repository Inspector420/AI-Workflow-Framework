# Map: makes Map.html, one file to look at everything in a browser. Everything that is linked can be followed there.
# "save" makes it again, so it is as new as the last version.
import hashlib, html, json, os, re
from read_project import ASKED, LOOKED, CONTENTS, ROADMAP, Project
from tool_weight import FIRST, counts, tokens

HERE = os.path.dirname(os.path.abspath(__file__))
SKILLS = ("Explain", "Plan", "Build", "Maintain", "Optimize")
FRAME = (("", ("README.md", "AGENTS.md")), ("Core", ("README.md", "Structure.md", "Maintenance.md", "Goals.md")))
KNOWN = ("Docs/How-it-works", "Docs/Plans", "Docs/Ideas", "Docs/Issues", "Memory/Rules", "Memory/Lessons", "Memory/History")
ORDER = ("README.md", "Work-with-the-owner.md", "Look-after-the-project.md", "Default-preferences.md", "Good-work.md", "What-goes-where.md", "Work-together.md")      # what is dark in the list stands together, like in a project


def linked(path, text, names):
    """What a file of the framework leads to: the files it names, and the skills it uses."""
    out = []
    for name in re.findall(r"`([\w./-]+)`", text):
        here = os.path.dirname(path)
        for way in (os.path.normpath(os.path.join(here, name)).replace(os.sep, "/"), name):
            hit = next((n for n in (way, way + ".md") if n in names), None)
            if hit:
                out.append(hit)
                break
    said = re.sub(r"(?ms)```.*?```|^>[^\n]*$", "", text)
    out += [f"Template/Skills/{s}.md" for s in SKILLS if f"Template/Skills/{s}.md" in names and re.search(rf"\*\*{s}\*\*|(?<=[a-z,] ){s}\b|(?<=\*Used by ){s}\b", said)]
    return [n for n in dict.fromkeys(out) if n != path]


def boxed(text):
    """Code, as it is."""
    return "```\n" + text.replace("```", "\u02cb\u02cb\u02cb") + "\n```"


def data(project):
    """Everything for the page: the nodes, and the list on the left."""
    from tool_now import parts, saved, started
    main, nodes = os.path.join(project.root, ".."), {}
    texts = {p: t for p, t in project.stock.items()}
    for name in ("README.md", "AGENTS.md", "Template/Tools/README.md"):
        path = os.path.join(main, *name.split("/"))
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                texts[name] = f.read().replace("\r\n", "\n")
    own = {"Project/README.md": project.readme, "Project/Preferences.md": project.likes, "Project/" + ROADMAP: project._text(ROADMAP), "Project/" + CONTENTS: project._text(CONTENTS)}
    own = {p: t for p, t in own.items() if t}
    names = set(texts) | set(own)
    for path, text in {**texts, **own}.items():
        first = (re.search(r"(?m)^# (.*)", text) or [0, path])[1]
        base = os.path.basename(path)[:-3]
        nodes[path] = {"n": "README" if base == "README" else base.replace("-", " "), "s": "start here" if base == "README" and path.count("/") == 1 else first.partition(": ")[2] or ("" if first == base else first), "l": path.split("/")[0] if "/" in path else "", "p": path, "t": text, "to": linked(path, text, names)}
    if started(project):
        body = "\n\n".join(f"## {title}\n\n" + "\n".join("- " + r for r in rows) for title, rows in parts(project))
        nodes["now"] = {"n": "Now", "s": "where the project is", "l": "Project", "p": "what the command now shows", "t": f"# Now: where the project is\n\n{saved(project)}\n\n{body}", "to": []}
    key = lambda p: "Project/README.md" if p.id == "Folder-001" else p.id
    loaded = {}      # which files load this one
    for p in project.pieces.values():
        for path in project.loads(p.path) if p.kind == "File" and not p.archived else []:
            loaded.setdefault(path, []).append(p.id)
    for p in project.pieces.values():
        if p.id == "Folder-001" or p.kind == "Version":
            continue
        code = p.kind in ("File", "Block") and not p.path.endswith((".md", ".txt"))
        mine = [b for b in project.pieces.values() if b.kind == "Block" and b.path == p.path] if p.kind == "File" else []
        text = f"# {p.id}  {p.title}\n\n" + (boxed(p.text or "This is a picture or data, so there is nothing to read here.") if code else p.text.split("\n", 1)[-1].strip("\n"))
        if p.archived and len(text) > 1500:      # what is over is kept, and nobody has to read it
            text = text[:1500].rsplit("\n", 1)[0] + ("\n```" if code else "") + f"\n\nThe rest is in `Project/{p.path}`."
        around = [i for w in project.way(p) + ([project.page(p)] if p.kind == "Block" else []) for i, *_ in w.pointers if i.startswith(("Rule-", "Lesson-"))] if p.kind in ("Folder", "File", "Block") else []
        to = [i for i, *_ in p.pointers] + around
        how = re.search(r"(?m)^How:[ ]*(\S+)", p.text) if p.kind == "Folder" else None
        way = how.group(1) + ("" if how.group(1).endswith(".md") else ".md") if how else ""
        nodes[key(p)] = {"n": p.title, "s": "over" if p.archived else os.path.basename(p.path) if p.kind == "File" else p.id, "l": "Project", "p": f"Project/{p.path}" + (f", line {p.line}" if p.kind == "Block" else ""), "t": text,
                         "to": [key(project.pieces[i]) for i in dict.fromkeys(to) if i in project.pieces and i != p.id] + ([way] if way in nodes else [])}
        nodes[key(p)]["own"] = [i for i in dict.fromkeys(i for i, *_ in p.pointers) if i.startswith(("Rule-", "Lesson-", "History-")) and i in project.pieces and i != p.id] if p.kind in ("Folder", "File", "Block") else []
        if p.kind in ("Folder", "File", "Block") and not p.archived:      # what an AI reads before it changes something here
            always, sometimes = counts(project, p)
            how = project.how(p).split("  ")[0]
            nodes[key(p)].update(up=[key(w) for w in project.way(p) if w.path] + ([key(project.page(p))] if p.kind == "Block" else []), rules=always, maybe=sometimes, how=how + (".md" if "/" in how and not how.endswith(".md") else ""))
            nodes[key(p)]["more"] = [key(project.pieces[i]) for i in dict.fromkeys(project.depends(p.id) + loaded.get(p.path, [])) if p.kind != "Folder"]      # also who loads it, and the doc of its folder
        if mine:
            nodes[key(p)].update(blocks=[key(b) for b in mine], whole=tokens(project._text(p.path)))
        if p.kind == "Block":
            nodes[key(p)]["in"] = key(project.page(p))
    if "Folder-001" in project.pieces:      # the front of the project has rules of its own too: the ones that count everywhere
        nodes["Project/README.md"]["own"] = [i for i in dict.fromkeys(i for i, *_ in project.pieces["Folder-001"].pointers) if i.startswith(("Rule-", "Lesson-", "History-")) and i in project.pieces]
    for p in project.pieces.values():      # what a location says when it has none of its own
        if p.kind in ("Folder", "File") and not p.archived and key(p) in nodes:
            said = {a: project.section(p, a) for a in ASKED}
            nodes[key(p)]["says"] = {a: "unseen" if LOOKED in t else "none" for a, t in said.items() if t is not None and not re.search(r"(Rule|Lesson|History)-\d", t)}
    nodes["Project/README.md"]["to"] += [i for i, *_ in project.pieces["Folder-001"].pointers if i in nodes] if "Folder-001" in project.pieces else []
    # the tree on the left: a key, or a folder with what is in it
    def folder(name, inside, what="", node="", place=""):
        return {"n": name, "d": what, "k": node, "id": place or name, "in": inside}

    of = lambda start: sorted((p for p in texts if p.startswith(start) and p.count("/") == start.count("/")), key=lambda p: ORDER.index(os.path.basename(p)) if os.path.basename(p) in ORDER else 99)
    files = of("Template/")
    template = files + ([folder("Tools", [], "", "Template/Tools/README.md", "Template/Tools")] if "Template/Tools/README.md" in nodes else [])      # first what is read as files, then the folders that are something special
    template += [folder("Skills", [f"Template/Skills/{s}.md" for s in SKILLS if f"Template/Skills/{s}.md" in texts], "every project has them", place="Template/Skills"), folder("Flows", of("Template/Flows/"), "every project has them", place="Template/Flows")]
    pieces = [p for p in project.pieces.values() if p.id != "Folder-001" and p.kind not in ("Block", "Version") and not p.archived]
    made = {"Docs/How-it-works": CONTENTS, "Docs": ROADMAP}

    def tree(place, what=""):
        """A folder of the project, with what is in it."""
        page = next((p for p in pieces if p.kind == "Folder" and p.path == place), None)
        inside = [folder(os.path.basename(p.path), nodes[key(p)]["blocks"], "", key(p), p.path) if "blocks" in nodes[key(p)] else key(p) for p in pieces if p.kind != "Folder" and os.path.dirname(p.path) == place]
        for path in [f for f in project.nameless if os.path.dirname(f) == place][:200]:      # it has no ID yet, but you can see that it is there
            text = project._text(path) or ""
            nodes["Project/" + path] = {"n": os.path.basename(path), "s": "no ID yet", "l": "Project", "p": f"Project/{path}", "t": f"# {os.path.basename(path)}\n\n" + boxed(text if len(text) < 40000 else text[:40000] + "\n..."), "to": []}
            inside.append("Project/" + path)
        if place in made and "Project/" + made[place] in nodes:
            inside.insert(1 if "Doc-001" in inside else 0, "Project/" + made[place])
        below = sorted((f for f in project.folders if os.path.dirname(f) == place), key=lambda f: (KNOWN.index(f) if f in KNOWN else 99, f))
        return folder(os.path.basename(place), [t for t in map(tree, below) if t["in"] or t["k"]] + inside if place != "Docs" else inside + [tree(f) for f in below], what, key(page) if page else "", place)
    ended = [key(p) for p in project.pieces.values() if p.archived and key(p) in nodes and p.kind != "Block"]
    archive = tree("Archive")
    archive["in"] = ended
    mine = [n for n in ("Project/README.md", "Project/Preferences.md") if n in nodes] + [tree(f) for f in ("Docs", "Code", "Tools", "Memory")] + [tree("Skills", "only this project has them"), tree("Flows", "only this project has them")] + ([archive] if ended or archive["k"] else [])
    layers = [["Core", "how a project remembers, and stays true", [f"Core/{f}" for f in FRAME[1][1] if f"Core/{f}" in nodes]], ["Template", "how you and your AI make it", template], ["Project", "what you make", mine]]
    for n in nodes.values():
        n["z"] = n.pop("whole", None) or tokens(n["t"])      # how much it is to read, in tokens
    first = [k for k in ("AGENTS.md",) + FIRST + ("Project/README.md", "Project/Preferences.md") if k in nodes]
    return {"nodes": nodes, "first": first, "top": [n for n in ("now",) + FRAME[0][1] if n in nodes], "layers": layers, "start": "now" if "now" in nodes else "README.md",
            "name": project.readme.split("\n")[0].lstrip("# ").strip() if started(project) and not project.readme.startswith("# This project is still") else "Workflow Framework", "made": saved(project)}


def make(root):
    """Writes Map.html beside the project. Gives back its path."""
    all_ = data(Project(root))
    with open(os.path.join(HERE, "map-page.html"), encoding="utf-8") as f:
        page = f.read()
    page = page.replace("TITLE", html.escape(all_["name"]), 1).replace("/*DATA*/null", json.dumps(all_, ensure_ascii=False).replace("<", "\\u003c"))
    made = hashlib.sha256(page.encode("utf-8")).hexdigest()[:12]
    path, saves = os.path.join(root, "..", "Map.html"), os.path.join(root, ".saves")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(page.replace("/*MADE*/", made, 1))
    if os.path.isdir(saves):      # an open map looks here if there is a newer one. It comes last, so the new map is there already
        with open(os.path.join(saves, "map.js"), "w", encoding="utf-8", newline="\n") as f:
            f.write(f'window.mapNow = "{made}"\n')
    return os.path.realpath(path)


def run(root, words):
    print(make(root) + "\nOpen it in a browser.")
    return 0
