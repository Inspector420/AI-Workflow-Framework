# Find: what something is, what you have to know there, and what is planned or wrong. It also searches.
import os, re
from read_project import LIKES, Project, approval, is_idea, who_is_here
from tool_save import doubts


PLACES = (("Code/", "the work itself"), ("Docs/Issues", "an issue: this is wrong, or not known"), ("Docs/Ideas", "an idea: not agreed, and not there"), ("Docs/Plans", "a plan: agreed, and not all of it is there"), ("Docs/Vision", "the vision: this is how it should be"), ("Docs", "a doc: this is how it is"),
          ("Memory", "memory"), ("Skills", "a skill of this project"), ("Flows", "a flow of this project"), ("Tools", "a tool, or a test"), ("Archive", "over: this is only kept"))


def fits(piece):
    """In which part of the project this stands."""
    if piece.kind == "Plan" and not piece.archived:
        return "[an idea: not agreed, and not there]" if is_idea(piece) else f"[a plan: {approval(piece)}]" if approval(piece) else "[a plan: agreed, and not all of it is there]"
    return next((f"[{what}]" for place, what in PLACES if (piece.path + "/").startswith(place)), "[the whole project]")


def title_of(path, text):
    return text.split("\n", 1)[0].lstrip("# ").strip() or path


def show_list(project, which):
    """All ideas, issues or plans that are open. The plans in the order of the roadmap."""
    open_ = [p for p in project.pieces.values() if not p.archived]
    if which == "plans":
        for part, ids in project.roadmap().items():
            if ids:
                print(part + "\n" + "\n".join(f"  {i}  {project.pieces[i].title}" + (f"   ({approval(project.pieces[i])})" if project.pieces[i].kind == "Plan" and approval(project.pieces[i]) else "") for i in ids))
        rows = [i for ids in project.roadmap().values() for i in ids]
    else:
        rows = [p for p in open_ if (is_idea(p) if which == "ideas" else p.kind == "Issue")]
        print("\n".join(f"  {p.id}  {p.title}" for p in rows))
    if not rows:
        print("There are none.")
    return 0


def show_agreed(project, which, short=False):
    """What counts from now on, and for what: the widest first."""
    if which == "kept":
        for part in ("preferences", "flows", "skills", "rules"):
            print(f"{part.upper()}")
            show_agreed(project, part, True)
            print()
        return 0
    if which == "preferences":
        print("Every session reads these at the start.\n\n" + project.likes.strip())
        return 0
    groups, small = {}, []
    for p in project.pieces.values():
        if p.kind.lower() + "s" == which and not p.archived:
            groups.setdefault((project.met(p) or ["nothing: nobody meets it"])[0], []).append(p)
    if short:      # the ones for one file are many, and seldom what the owner means
        small = [g for g in groups if ", in " in g]
        many = sum(len(groups.pop(g)) for g in small)
    for place in sorted(groups, key=lambda g: (not g.startswith("the whole"), g.startswith("nothing"), g.count("/"), g)):
        print(("Nobody meets these, because nothing points to them" if place.startswith("nothing:") else ("Found at " if which in ("skills", "flows") else "Counts for ") + place) + "\n" + "\n".join(f"  {p.id}  {p.title}" + (f"   (and in {len(project.met(p)) - 1} more)" if len(project.met(p)) > 1 else "") for p in groups[place]))
    if small:
        print(f"And {many} in single files. All of them: find {which}")
    if not groups and not small:
        print("There are none.")
    return 0


def run(root, words):
    project = Project(root)
    if len(words) > 1 and all(w in project.pieces for w in words):
        return max(run(root, [w]) or print("\n" + "=" * 60) or 0 for w in words)
    whole_texts, words = words[-1:] == ["full"], words[:-1] if words[-1:] == ["full"] else words      # also the rules and lessons that always count, word for word
    text = " ".join(words)
    if not text:
        print("Say what, like: find bank, find Lesson-004, or find Code/pay/bank.js. Where the project is: now")
        return 1
    if text.lower() in ("kept", "rules", "lessons", "skills", "flows", "preferences"):
        return show_agreed(project, text.lower())
    if text.lower() in ("ideas", "issues", "plans"):
        return show_list(project, text.lower())
    piece = project.find(text)
    named = [p for p in project.pieces.values() if not piece and "/" not in text and p.kind in ("File", "Folder") and p.path and not p.archived and text.lower() in (os.path.basename(p.path).lower(), os.path.basename(p.path).rsplit(".", 1)[0].lower())]      # the real name on the disk comes first
    if len(named) == 1 or len([p for p in named if p.path.startswith("Code/")]) == 1:
        piece = next((p for p in named if p.path.startswith("Code/")), named[0])
    elif named:
        print("WITH THAT NAME\n" + "\n".join(f"  {p.id}  {p.title}   {p.path}" for p in named[:15]) + "\n")
    own = next((p for p in project.pieces.values() if p.kind in ("Skill", "Flow") and not p.archived and text.lower() == p.title.lower()), None) if not piece else None
    piece = piece or own
    page = next((f for f, t in project.stock.items() if text.lower() in (f.lower(), f.lower()[:-3], os.path.basename(f)[:-3].lower(), title_of(f, t).lower(), title_of(f, t).split(":")[0].lower())), None) if not piece else None
    if page:      # a page of the two levels under the project
        print(f"[{'a template skill' if '/Skills/' in page else 'a template flow' if '/Flows/' in page else 'the ' + page.split('/')[0].lower()}]\n{page}\n\n{project.stock[page].strip()}")
        return 0
    if not piece:
        whole = re.compile(rf"(?<![\w-]){re.escape(text)}(?![\w-])", re.I) if text else None
        first = lambda p: (p.archived, not (whole.search(p.title) or p.kind == "Doc" and whole.search(p.text)), not whole.search(p.text), p.path.startswith(("Code/", "Tools/")))      # what is over comes last. Then whole words and the docs first, and the code after that
        below = [(f, next(l.strip() for l in t.split("\n") if text.lower() in l.lower())) for f, t in project.stock.items() if text and text.lower() in t.lower()]
        left, found = 0, sorted((p for p in project.pieces.values() if text and text.lower() in (p.title + " " + p.text).lower()), key=first)
        if any(whole.search(p.title + " " + p.text) for p in found):
            found = [p for p in found if whole.search(p.title + " " + p.text)]
        left, found = max(0, len(found) - 40), found[:40]
        if not found and not below and text:      # not in these words. Then: which have most of the words, in any order
            parts = [re.escape(w[:-1] if len(w) > 4 and w.endswith("s") else w) for w in re.findall(r"\w{3,}", text.lower())]
            count = {p.id: (sum(bool(re.search(w, (p.title + " " + p.text).lower())) for w in parts), sum(bool(re.search(w, p.title.lower())) for w in parts)) for p in project.pieces.values()}
            best = max((c for c, _ in count.values()), default=0)
            found = sorted((p for p in project.pieces.values() if best and best * 2 > len(parts) and count[p.id][0] == best), key=lambda p: -count[p.id][1])
            if found:
                print(f"Not in exactly these words. These have {'all' if best == len(parts) else best} of them, the best first:")
            left, found = len(found) - 15, found[:15]
            text = parts and next((w for w in re.findall(r"\w{3,}", text.lower())), text)
        def where(p):      # the line that holds the word, unless it is the title
            line = next((l for l in p.text.split("\n") if text.lower() in l.lower()), "").strip()
            return "" if text.lower() in p.title.lower() else "\n      " + (line if len(line) < 120 else line[:117] + "...")
        liked = [l.strip() for l in project.likes.split("\n")[1:] if text and whole.search(l)] if text else []
        if liked:
            print("In the preferences\n" + "\n".join("  " + (l if len(l) < 150 else l[:147] + "...") for l in liked[:6]) + "\n")
        print("\n".join(f"  {p.id}  {p.title}{'   (over)' if p.archived else '   (an idea)' if is_idea(p) else '   (a plan)' if p.kind == 'Plan' else ''}{where(p)}" for p in found) if found else "Nowhere else in the project." if liked else "Not in the project itself." if below else "Nothing found. Give a word, an ID, a file or a folder.")
        if left > 0:
            print(f"  And {left} more. Use another word to find less.")
        if below and not found:      # how we work is seldom what you look for
            print("\nIn Core and Template\n" + "\n".join(f"  {f}\n      {l if len(l) < 120 else l[:117] + '...'}" for f, l in below[:12]))
        return 0 if found or below or liked else 1
    who_is_here(project, [piece.id])
    old = doubts(project)
    for id in [piece.id] + ([p.id for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path and p.path.endswith(".md")] if piece.kind == "Doc" else []):
        if id in old:
            print(f"NOT CHECKED YET: {', '.join(w + '  ' + project.pieces[w].title if w in project.pieces else w for w, *_ in old[id])} changed, and nobody looked at {id} after that.\n")
    print(fits(piece))
    print(f"{piece.id}  {piece.title}\n{piece.path or 'README.md'}" + (f", line {piece.line}" if piece.kind == "Block" else ""))
    has_way = piece.kind in ("Folder", "File", "Block", "Doc", "Plan", "Issue", "Idea", "Skill", "Flow") and not piece.archived
    lines, always = [], []
    if has_way:
        way = project.way(piece)
        if piece.kind == "Block":
            way.append(project.page(piece))
        lines, always = [], [i for p in way + [piece] for i, *_ in p.pointers if i in project.pieces and project.pieces[i].kind in ("Rule", "Lesson")]
        always = [i for i in dict.fromkeys(always) if any(not project.when(pointer) for p in way + [piece] for pointer in p.pointers if pointer[0] == i)]
        for p in way:
            for pointer in [x for x in p.pointers if x[3] != LIKES or not any(y[0] == x[0] and y[3] != LIKES for y in p.pointers)]:      # the front says when, and the preferences only name it
                id, when = pointer[0], project.when(pointer)
                if re.sub(r"-\d+$", "", id) in ("Rule", "Lesson", "Skill", "Flow") and id in project.pieces:
                    lines.append(f"  {id}  {project.pieces[id].title}{f'   ({when})' if when else ''}   from {p.id}")
    if piece.kind in ("Rule", "Lesson", "Skill", "Flow") and not piece.archived:
        print(("Found at: " if piece.kind in ("Skill", "Flow") else "Counts for: ") + ("; ".join(project.met(piece)) or "nothing yet. Nobody meets it, because nothing points to it"))
    if piece.kind in ("Folder", "File", "Block") and project.how(piece):
        print("How to work here: " + project.how(piece))
    guarded = {project.protected(q) for q in [piece] + [project.pieces[i] for i, *_ in piece.pointers if i in project.pieces and piece.kind in ("Issue", "Idea", "Plan") and project.pieces[i].kind in ("Folder", "File", "Block")]} - {None}
    if guarded and not piece.archived:
        print("\nPROTECTED. Ask the owner before you change " + ("this" if piece.kind in ("Folder", "File", "Block", "Doc") else "the location that this is about") + ":\n" + "\n".join(f"  {g}" for g in guarded))
    lines_in, top = piece.text.strip().split("\n"), project.header(piece) or []
    if piece.kind == "File" and not piece.path.endswith(".md") and top and len(lines_in) > 60:      # who wants to change it, opens the file. Here you see what counts
        print("\n" + "\n".join(top) + f"\n\n({len(lines_in)} lines. Open the file to read them)")
    else:
        print("\n" + piece.text.strip())
    if lines:
        print("\nALSO COUNTS HERE, from around it\n" + "\n".join(dict.fromkeys(lines)))
    if whole_texts and always:
        print("\nWORD FOR WORD\n" + "\n\n".join(project.pieces[i].text.strip() for i in always))
    blocks = [p for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path and piece.kind == "File"]
    if blocks:
        print("\nIts blocks\n" + "\n".join(f"  {p.id}  {p.title}   line {p.line}" + "".join(f"\n      {i}  {project.pieces[i].title}" for i in dict.fromkeys(x[0] for x in p.pointers) if i in project.pieces and project.pieces[i].kind in ("Rule", "Lesson")) for p in blocks))
    old = [n for n, text in project.changes().items() if re.search(rf"(?m)^{piece.id}  ", text)]
    if old:
        print("\nIt changed in version " + ", ".join(map(str, old)) + f". How it was before: Project/.saves/Changes-{old[-1]:03}.md")
    if piece.kind in ("Folder", "File", "Block"):      # what is planned or open: for this itself, for what is in it, and for what it is in
        mine, groups = {piece.id} | {b.id for b in blocks}, {"PLANNED OR WRONG HERE": [], "PLANNED OR WRONG IN IT": [], "PLANNED OR WRONG AROUND IT": []}
        whole = []
        for p in project.about([piece.id]):
            to = [project.pieces[i] for i, *_ in p.pointers if i in project.pieces and project.pieces[i].kind in ("Folder", "File", "Block")]
            here_or_in = any(t.id in mine or project.holds(piece, t) for t in to)
            if not here_or_in and all(t.path in ("", "Code") for t in to if project.holds(t, piece)):      # about everything, so also about this. One line is enough
                whole.append(p)
                continue
            groups["PLANNED OR WRONG HERE" if any(t.id in mine for t in to) else "PLANNED OR WRONG IN IT" if any(project.holds(piece, t) for t in to) else "PLANNED OR WRONG AROUND IT"].append(p)
        for title, all_ in groups.items():
            all_.sort(key=lambda p: 2 if is_idea(p) else ("Plan", "Issue", "Idea").index(p.kind))      # an idea hides no issue
            most = len(all_) if whole_texts else 12
            if all_:
                print(f"\n{title}\n" + "\n".join(f"  {p.id}  {p.title}" + ("   (an idea, not agreed yet)" if is_idea(p) else f"   ({approval(p)})" if p.kind == "Plan" and approval(p) else "") for p in all_[:most]) + (f"\n  and {len(all_) - most} more. To see all of them, put \"full\" behind it" if len(all_) > most else ""))
        if whole:
            print("\nPLANNED OR WRONG FOR THE WHOLE\n" + ("\n".join(f"  {p.id}  {p.title}" + ("   (an idea, not agreed yet)" if is_idea(p) else f"   ({approval(p)})" if p.kind == "Plan" and approval(p) else "") for p in whole) if len(whole) < 6 or whole_texts else "  " + ", ".join(p.id for p in whole)))
    around = [piece.id] + [p.id for p in blocks] + ([w.id for w in project.way(piece) + [project.page(piece)] if w.path not in ("", "Code")] if piece.path.startswith("Code/") else [])
    told = [i for a in around for i in project.used_by.get(a, []) if project.page(project.pieces[i]).kind == "Doc" and not project.pieces[i].archived] if piece.path.startswith("Code/") else []
    for title, ids in (("Points to", [i for i, _, _, _ in piece.pointers] if piece.kind in ("Folder", "File", "Block") else []), ("Explained in", told), ("Used by", [i for i in project.used_by.get(piece.id, []) if i not in told and not (piece.kind in ("Folder", "File", "Block") and project.pieces[i].kind in ("Plan", "Idea", "Issue") and not project.pieces[i].archived)])):
        if ids:
            print(f"\n{title}\n" + "\n".join(f"  {i}  {project.pieces[i].title if i in project.pieces else '(does not exist)'}{'   (over)' if i in project.pieces and project.pieces[i].archived else ''}" + (f"   in {project.page(project.pieces[i]).id}  {project.page(project.pieces[i]).title}" if title == "Explained in" and project.page(project.pieces[i]).id != i else "") for i in dict.fromkeys(ids)))
