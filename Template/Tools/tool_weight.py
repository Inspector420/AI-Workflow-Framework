# Weight: how much somebody has to read before they can change something, and where that is the most. It only counts.
import os, re
from read_project import Project, DOOR, LETTERS, PURPOSE

SESSIONS = (200000, 1000000)      # how much sessions can hold, in tokens. A session knows better which one it is
STEPS = (90, 50, 25, 20, 15)      # percentages. What to do from each one is a preference of the owner


FIRST = ("Core/README.md", "Core/Structure.md", "Core/Maintenance.md", "Template/README.md", "Template/Flows/Work-with-the-owner.md", "Template/Default-preferences.md")      # AGENTS.md says to read these


def tokens(text):
    return round(len(text or "") / LETTERS)


def nice(number):
    """About. The last digits would only look exact."""
    return f"{round(number, -3 if number >= 10000 else -2):,}"


def start(project):
    """What everybody reads first."""
    if not hasattr(project, "_begin"):
        path = os.path.join(project.root, "..", "AGENTS.md")
        agents = open(path, encoding="utf-8").read() if os.path.exists(path) else ""
        project._begin = tokens(agents + project.readme + project.likes + "".join(project.stock.get(p, "") for p in FIRST))
    return project._begin


def counts(project, piece):
    """The rules and lessons that count at a place: always, and only "(if ...)". What the main folder says always is in the start already."""
    inside = [p for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path] if piece.kind == "File" else []
    always, sometimes = {}, {}
    for p in [w for w in project.way(piece)] + [project.page(piece), piece] + inside:
        for pointer in p.pointers:
            text = project.pieces.get(pointer[0])
            if text and text.kind in ("Rule", "Lesson") and not text.archived:
                when = project.when(pointer)
                if when or p.path:
                    (sometimes if when else always)[text.id] = when
    return list(always), [i for i in sometimes if i not in always]


def weigh(project, piece):
    """What you have to read for a place, in tokens, and what can come with it."""
    always, sometimes = counts(project, piece)
    text = lambda ids: sum(tokens(project.pieces[i].text) for i in ids)
    code = tokens(project._text(piece.path)) if piece.kind == "File" else tokens(piece.text)
    how = project.how(piece).split("  ")[0]
    skill = project.stock.get(how, project.stock.get(how + ".md", getattr(project.pieces.get(how), "text", "")))
    around = sum(tokens(w.text) for w in project.way(piece) if w.path) + tokens(skill) + (tokens(project.page(piece).text) if piece.kind == "Block" else 0)
    out = {"start": start(project), "texts": text(always), "how many": len(always), "around": around, "code": code}
    out["all"] = out["start"] + out["texts"] + out["around"] + out["code"]
    out["maybe"] = text(sometimes)
    return out


def open_here(project, piece):
    """The issues and plans that name this place itself, and not only the folder it is in."""
    ids = [piece.id] + [p.id for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path and piece.kind == "File"]
    return [project.pieces[i] for i in dict.fromkeys(i for id in ids for i in project.used_by.get(id, [])) if project.pieces[i].kind in ("Issue", "Idea", "Plan") and not project.pieces[i].archived]


def around(project, piece):
    """What a careful session also opens: pages that explain it, what is open there, its tests, and the code it uses."""
    ids = [piece.id] + [p.id for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path and piece.kind == "File"]
    points = {i for id in ids for i in project.used_by.get(id, []) if not project.pieces[i].archived}
    page = {project.page(project.pieces[i]).path for i in points}
    size = lambda paths: sum(tokens(project._text(p)) for p in paths)
    return {"docs": size(p for p in page if p.startswith("Docs/") and not p.startswith(("Docs/Issues", "Docs/Ideas", "Docs/Plans"))),
            "plans and issues": sum(tokens(p.text) for p in open_here(project, piece)),
            "its tests": size(p for p in page if p.startswith("Tools/")),
            "code that it uses": size(p for p in project.loads(piece.path) if p.startswith("Code/"))}


def on_purpose(piece):
    """Big on purpose: a list, or something that nobody has to read inside."""
    match = PURPOSE.search(piece.text)
    return match.group(1) if match else None


def heaviest(project):
    """All files of the app with their weight, the heaviest first."""
    files = [p for p in project.pieces.values() if p.kind == "File" and p.path.startswith("Code/") and p.text and not p.archived]
    return sorted(((weigh(project, p), p) for p in files), key=lambda both: -both[0]["all"])


def heavy(project, much=30000):
    """Only what asks for a lot of reading: [(tokens, file)]."""
    return [(int(round(w["all"], -3)), p) for w, p in heaviest(project) if w["all"] > much and not on_purpose(p)]


def part(number, whole):
    return f"{int(100 * number / whole)}%"


def run(root, words):
    project = Project(root)
    window = re.fullmatch(r"([\d.,]+)\s*(k|m)?", "".join(words).lower()) if words else None
    if words and not window:
        found = [project.find(w) for w in words]
        if None in found or any(p.kind not in ("File", "Block") for p in found):
            print("Give a file or a block. Or a number: how many tokens your session can hold. Or nothing, for the heaviest locations.")
            return 1
        for p in found:
            w, more = weigh(project, p), around(project, p)
            print(f"{p.id}  {p.title}\n\nTo read before you change something here\n  {nice(w['start']):>9}  the start: core, template and the front of the project\n  {nice(w['texts']):>9}  {w['how many']} rules and lessons that always count here\n"
                  f"  {nice(w['around']):>9}  the skill for the work here, and the folders around it\n  {nice(w['code']):>9}  its code\n  {nice(w['all']):>9}  together")
            if on_purpose(p):
                print(f"Big on purpose: {on_purpose(p)}")
            print("\nWhat can come with it\n" + "\n".join(f"  {nice(n):>9}  {what}" for what, n in [("rules and lessons with an \"(if ...)\"", w["maybe"])] + list(more.items()) if n))
            blocks = sorted((b for b in project.pieces.values() if b.kind == "Block" and b.path == p.path and p.kind == "File"), key=lambda b: -tokens(b.text))
            if blocks:
                print(f"\nIts {len(blocks)} blocks, the longest first\n" + "\n".join(f"  {nice(tokens(b.text)):>9}  {b.id}  {b.title}" for b in blocks[:8]))
            plans = [i for i in open_here(project, p) if i.kind == "Plan"]
            if plans:
                print("\nPlans about it\n" + "\n".join(f"  {i.id}  {i.title}" for i in plans))
            print()
        print("In tokens, about.")
        return 0
    every = heaviest(project)
    if not every:
        print("There is no code with an ID yet, so nothing is heavy.")
        return 0
    rows = [(w, p) for w, p in every if not on_purpose(p)]
    print(f"What a session has to read before it can change something, in tokens, about. The start alone is {nice(start(project))}.\n")
    hold = float(window.group(1).replace(",", "")) * {"k": 1000, "m": 1000000, None: 1}[window.group(2)] if window else None
    if hold:
        steps = {n: [p for w, p in rows if n <= 100 * w["all"] / hold < top] for n, top in zip(STEPS, (10 ** 9,) + STEPS)}
        print(f"Of the {hold:,.0f} that a session can hold: " + (", ".join(f"{len(ps)} from {n}%" for n, ps in steps.items() if ps) or "no location takes 15%") + f". There are {len(every)} files.\n")
    waits = lambda p: len(open_here(project, p))
    windows = [hold] if hold else SESSIONS
    share = lambda w: "".join(f"  {part(w['all'], h):>4}" for h in windows)
    print("The heaviest files, and how much that is of " + " and of ".join(f"{h:,.0f}" for h in windows))
    for w, p in rows[:10]:
        blocks = [weigh(project, b)["all"] for b in project.pieces.values() if b.kind == "Block" and b.path == p.path]
        print(f"  {nice(w['all']):>9}{share(w)}  {p.id}  {p.title}   {w['how many']} rules and lessons that always count, {waits(p)} open" + (f". Only one of its blocks: at most {nice(max(blocks))}" if blocks else ""))
    print(f"  {nice(sorted(w['all'] for w, _ in every)[len(every) // 2]):>9}{'      ' * len(windows)}  a file in the middle")
    places = [p for p in project.pieces.values() if p.kind in ("File", "Block") and p.path.startswith("Code/") and p.text and not p.archived]
    many = sorted(((weigh(project, p), p) for p in places if p.kind == "Block" or not any(b.kind == "Block" and b.path == p.path for b in places)), key=lambda both: -both[0]["how many"])
    if many and many[0][0]["how many"]:
        print("\nWhere the most rules and lessons come together")
        for w, p in many[:5]:
            print(f"  {w['how many']:>9}  {p.id}  {p.title}   {nice(w['texts'])} tokens" + (f", in {project.page(p).id}  {project.page(p).title}" if p.kind == "Block" else ""))
    quiet = [f"  {p.id}  {p.title}: {on_purpose(p)}" for _, p in every if on_purpose(p)]
    if quiet:
        print("\nBig on purpose, so not in the list\n" + "\n".join(quiet))
    print("\n\"Open\" are the plans and issues about it: a sign that somebody will work there.\nWhat it is made of: weight <ID>.")
    return 0
