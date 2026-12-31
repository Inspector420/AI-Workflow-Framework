# Save, follow, right and back. It keeps the whole project as it is now, so you can see later what changed since then,
# what is linked to that and nobody checked yet, and you can go back.
import datetime, hashlib, json, os, re, zlib
from read_project import ABOUT, AFTER, APPROVED, CONTENTS, DOOR, DOWNLOADS, ID, LIKES, LIST, MADE_BY_US, kept_files, POINTER, RESULTS, SEEN, VISION, ROADMAP, Project, approval, file_name, is_idea, line_of, made_by_program, page_of, said_yes, steps

KEEP = ("Rule", "Lesson", "History", "Role", "Skill", "Flow", "Doc", "Plan", "Idea", "Issue")      # their old texts are kept


def mark(data):
    return hashlib.sha256(data).hexdigest()[:16]


def now(project):
    """Everything in the project: {ID or path: (fingerprint, place, pointers, title)}."""
    out, held = {}, set()
    for p in project.pieces.values():
        if p.kind in ("Version", "Handoff"):
            continue
        text = "\n".join(line.rstrip() for line in p.text.strip().split("\n")).encode()
        plain = p.kind == "File" and not p.text      # a picture or data file
        out[p.id] = (mark(project.bytes(p.path) if plain else text), p.path or ".", " ".join(dict.fromkeys(i for i, _, _, _ in p.pointers)), p.title)
        held.add(p.path)
    out[LIKES] = (mark(project.likes.strip().encode()), LIKES, "", "what the owner prefers")
    for path in [h for h in project.hidden if "/.start-" not in h]:
        out[path] = (mark(project.bytes(path)), path, "", "(no ID)")
    for path in project.files:      # a new file counts from the first moment, also when it has no ID yet
        if path.startswith(("Code/", "Tools/")) and path not in held and os.path.basename(path) != ABOUT:
            out[path] = (mark(project.bytes(path)), path, "", "(no ID yet)")
    for folder in sorted({p[:p.index(DOWNLOADS + "/") + len(DOWNLOADS)] for p in project.downloads}):
        out[folder] = (mark("".join(p + mark(project.bytes(p)) for p in project.downloads if p.startswith(folder + "/")).encode()), folder, "", "(downloads)")
    return out


def work_code(project, only=("",)):
    """A code for the project as it is now. Test results do not count."""
    return mark(json.dumps(sorted((k, v[:2]) for k, v in now(project).items() if v[1].startswith(only))).encode())


def app_code(project):
    """The same, but only for the code of the app and its tools. So correcting a text does not make a test result old."""
    return project.seal()


def code_marks(project):
    """A code for every part of the app, without its comments: {ID: code}."""
    out = {}
    for p in project.pieces.values():
        if (p.path.startswith("Code/") or p.path.startswith("Tools/") and "test" not in p.path.lower()) and p.kind in ("File", "Block") and p.text:
            lines, long = p.text.split("\n"), p.path.endswith(".py") and re.search(r"\"\"\"|'''", project._text(p.path) or "")
            out[p.id] = mark("\n".join(l.rstrip() for l in lines if l.strip() and (long or not re.match(r"\s*(//|#(?!\w)|/\*|\*|<!--|--- )", l))).encode())
    return out


def rows_of(project, name):
    """The short lines of the list, like: Old, Doc-015, Block-012, 8."""
    return [r[1:] for r in (l.rstrip("\r").split("\t") for l in (project._text(LIST) or "").split("\n")[1:]) if r[0] == name and len(r) < 6 and r[0] in ("Seal", "Code", "Old", "True", "Same", "In")]


def names(project):
    """The title of everything, as it is now and as it was in the last version: {ID: {titles}}."""
    if not hasattr(project, "_names"):
        project._names = {i: {p.title} for i, p in project.pieces.items()}
        for i, row in last(project)[2].items():
            project._names.setdefault(i, set()).add(row[3])
    return project._names


def bare(project, text):
    """A text without its first line, and without the titles of its pointers: a better title somewhere else is not a change here. What comes behind the title is one."""
    def cut(m):
        rest = m.group(2) or ""
        title = max((t for t in names(project).get(m.group(1), ()) if rest.startswith(t)), key=len, default="")
        return m.group(1) + " " + rest[len(title):]
    return POINTER.sub(cut, text.split("\n", 1)[-1])


def plain(project, text):
    return re.sub(r"\s+", " ", bare(project, text)).strip()


def says(project, kind, text):
    """What it says, for who depends on it. How far a plan is, and its steps, change all the time and mean nothing to others."""
    return asked(project, re.sub(r"(?ms)^(?:##+ |\*\*)?Steps\b.*?(?=^## |^[A-Z][^\n]{0,60}:[ ]*$|\Z)", "", text)) if kind == "Plan" else plain(project, text)


TEXTS = ("Rule", "Lesson", "Doc", "Skill", "Flow", "Plan")      # their old text is kept, so we compare that


def meaning(project):
    """A code for everything that other places can depend on: the code, the rules, the lessons, the docs, the skills, the flows and the agreed plans."""
    out = code_marks(project)
    out.update((p.id, mark(says(project, p.kind, p.text.strip()).encode())) for p in project.pieces.values() if p.kind in TEXTS and not p.archived and not is_idea(p))
    out.update((i, mark("\n".join(names).encode())) for i, names in holding(project).items())
    out[LIKES] = mark(plain(project, project.likes.strip()).encode())
    return out


def meant(project):
    """The same codes, as they were in the last version."""
    then = dict(r[:2] for r in rows_of(project, "Code"))
    for id, row in last(project)[2].items():
        if id.split("-")[0] in TEXTS and row[4] and not row[1].startswith(("Docs/Ideas/", "Archive/")):
            then[id] = mark(says(project, id.split("-")[0], json.loads(row[4])).encode())
        elif id == LIKES and row[4]:
            then[id] = mark(plain(project, json.loads(row[4])).encode())
    return then


def holding(project):
    """What stands directly in every folder of the code and the tools: {ID: [names]}. A title says what a folder is for, so when something
    comes or goes, somebody has to look if it is still right. Tests get new files all the time, so they are left out."""
    out = {p.id: [] for p in project.pieces.values() if p.kind == "Folder" and p.path.startswith(("Code/", "Tools/")) and "test" not in p.path.lower()}
    spots = {project.pieces[i].path: i for i in out}
    for path in project.files + [f for f in project.folders if f]:
        folder, name = os.path.split(path)
        if folder in spots and name != ABOUT:
            out[spots[folder]].append(name)
    return {i: sorted(names) for i, names in out.items()}


def what_changed(project):
    """Everything that means something else than in the last version."""
    then = meant(project)
    return [i for i, c in meaning(project).items() if i in then and then[i] != c]


def follow_back(project, id):
    """What points to this directly, and says or does something because of it."""
    if id == LIKES:      # what the changed lines point to, and what says itself that it goes by the preferences
        was, new = [set(t.split("\n")) for t in (json.loads(last(project)[2].get(LIKES, ("",) * 5)[4] or '""'), project.likes.strip())]
        named = {m.group(1) for l in was ^ new for m in POINTER.finditer(l)}
        return [p.id for p in project.pieces.values() if p.kind in ("Rule", "Skill", "Flow", "Doc", "Lesson") and not p.archived and (p.id in named or re.search(r"\bPreferences(?:\.md)?\b", p.text))]
    piece, out = project.pieces[id], []
    from_app = piece.path.startswith("Code/")
    ids = project.used_by.get(id, []) + (project.used_by.get(project.page(piece).id, []) if from_app else [b for p in project.pieces.values() if p.kind == "Block" and p.path == piece.path for b in project.used_by.get(p.id, [])] if piece.kind == "Doc" else [])
    if from_app and not any(project.page(project.pieces[i]).kind == "Doc" and not project.pieces[i].archived for i in ids):      # no page tells about this file. Then the page about its folder does
        for folder in project.way(piece)[::-1]:
            pages = [i for i in project.used_by.get(folder.id, []) if project.page(project.pieces[i]).kind == "Doc" and not project.pieces[i].archived] if folder.path not in ("", "Code") else []
            if pages:
                ids = ids + pages
                break
    for i in dict.fromkeys(ids):
        p = project.pieces[i]
        home = project.page(p)
        code = p.path.startswith("Code/") and p.path != "Code" and (piece.kind == "Rule" or from_app and p.kind in ("File", "Block") and i in project.used_by.get(id, []))      # code follows a rule, and code that names other code counts on it
        text = (home.kind in ("Doc", "Rule", "Lesson", "Skill", "Flow", "Plan") and not (home.kind == "Plan" and is_idea(home)))
        if not p.archived and not project.is_test(p) and home.id != project.page(piece).id and (code or text):
            out.append(i)
    if from_app and piece.kind != "Folder":      # a lesson that stands at this code tells how it is
        out += [i for i in dict.fromkeys(x[0] for x in piece.pointers) if i in project.pieces and project.pieces[i].kind == "Lesson" and not project.pieces[i].archived and i not in out]
    if piece.kind == "Rule" and not out:      # it counts for a whole folder, and nothing else names it. Then the folder is where to look
        out = [i for i in project.used_by.get(id, []) if project.pieces[i].kind == "Folder"]
    return out


def words_of(text):
    return re.findall(r"\w+", text.split("\n", 1)[-1].lower())


def old_text(project, before, place):
    """How a place was in the last version. Empty when its old text wasn't kept, like for code."""
    piece = project.pieces.get(place)
    page = project.page(piece) if piece else None
    old = json.loads(before[page.id][4]) if page and page.id in before and before[page.id][4] else ""
    found = re.search(rf"(?ms)^#+ {piece.id}  .*?(?=^#+ (?:Block|Doc)-|\Z)", old) if old and piece.kind == "Block" else None
    return (found.group(0) if found else "") if old and piece.kind == "Block" else old


def same_words(project, before, place):
    """Did only a comma or a space change? Then nobody corrected anything. We only know that when we kept the old text."""
    old = old_text(project, before, place)
    return bool(old) and words_of(old) == words_of(project.pieces[place].text)


def old_sentence(project, before, place, why):
    """The sentence that told about it in the last version."""
    old = old_text(project, before, place)
    return sentence(project, place, why, old) if old else ""


def same_sentence(project, before, place, why):
    """Does the sentence that tells about the change still stand there as it was? Then somebody changed the page, but not that."""
    said = old_sentence(project, before, place, why)
    return bool(said) and said == sentence(project, place, why)


def doubts(project):
    """What nobody looked at after something under it changed: {place: [(what changed, since which version, is that new)]}. Every reason stays until somebody looked at that one. The newest come first."""
    number, before, here = last(project)[0], last(project)[2], now(project)
    then, code = meant(project), meaning(project)
    same = {(r[0], r[1]) for r in rows_of(project, "Same") if len(r) > 1}      # somebody said: other words, and it means the same
    looked = {tuple(r[:3]) for r in rows_of(project, "True")}
    changed = [i for i in code if i in then and then[i] != code[i] and (i, code[i]) not in same]
    found = {(r[0], r[1]): int(r[2]) for r in rows_of(project, "Old") if r[0] in here and not (r[0] in project.pieces and project.pieces[r[0]].archived)}      # what has ended is over, so nobody has to look at it
    for pair in [(p, i) for i in changed for p in follow_back(project, i) + [i] * i.startswith("Folder-")]:
        found.setdefault(pair, number + 1)      # was it open already? Then it is open since then
    out = {}
    for new, since, place, why in sorted(((w in changed, v, p, w) for (p, w), v in found.items()), key=lambda f: (not f[0], -f[1])):
        edited = place in here and (place not in before or before[place][0] != here[place][0] and not same_words(project, before, place))
        if edited and place in before and place != why:      # somebody changed something in it. Was it this? If we can't see that, it stays
            edited = bool(old_sentence(project, before, place, why)) and not same_sentence(project, before, place, why)
        if new and not edited and place in here and place in before and why in project.pieces:      # does it only point there since now? Then somebody just wrote that, and there is nothing to ask
            spot = {why, project.page(project.pieces[why]).id} | {w.id for w in project.way(project.pieces[why]) if w.path not in ("", "Code")}
            edited = bool(spot & set(here[place][2].split())) and not spot & set(before[place][2].split())
        if place in here and not edited and not {(place, why, c) for c in [code.get(why, "-")] + [then.get(why, "-")] * (not new)} & looked:
            out.setdefault(place, []).append((why, since, new))
    return out


def sentence(project, place, why, text=None):
    """The line in which a place points to something, or the words before it when the pointer stands alone."""
    lines = [l.strip() for l in (project.pieces[place].text if text is None else text).split("\n") if l.strip()]
    ids = {why, project.page(project.pieces[why]).id} | {w.id for w in project.way(project.pieces[why]) if w.path not in ("", "Code")} if why in project.pieces else {why}
    n = next((n for n, l in enumerate(lines) if any(re.search(rf"(?<![\w-]){i}(?![\w-])", l) for i in ids)), None)
    if n is None:
        return ""
    line = re.sub(r"^\W*(?:Rules|Lessons|History|Tests):\s*", "", lines[n]).strip("/#* -")
    alone = POINTER.fullmatch(line)
    line = lines[n - 1].strip("/#* -") if alone and n and lines[n - 1][0] != "#" and not re.match(r"\W*(Rules|Lessons|History|Others count on):", lines[n]) else "" if alone else line
    if alone and (POINTER.search(line) or re.match(r"(Rules|Lessons|History|Tests|How|Others count on):", line)):      # a list of pointers says nothing
        return ""
    return line if len(line) < 150 else line[:147] + "..."


def answered(whys):
    """What one "right" is about: the new reasons. Who looks at a change thinks of that one, so older reasons stay, and get their own look."""
    return [w for w in whys if w[2]] or whys


def show_doubts(project, old):
    """The list to look at: every place once, with all its reasons. What is new comes first, with the sentence that tells about it. Older ones are one line."""
    out, older = [], []
    was, now_in = {r[0]: r[1].split("|") if r[1] else [] for r in rows_of(project, "In") if len(r) > 1}, holding(project)
    title = lambda i: f"{i}  {project.pieces[i].title}" if i in project.pieces else i
    for place, whys in old.items():
        p, rest = project.pieces.get(place), [w for w, *_ in answered(whys) if w != place]
        before = [w for w, *_ in whys if w not in rest and w != place]
        because = "   (" + "; ".join([f"because of {', '.join([title(w) for w in rest[:3]] + rest[3:])}"] * bool(rest) + [f"from before: {', '.join(before)}"] * bool(before)) + ")" if rest or before else ""      # all of them, because "right" takes away what stood here
        if place in [w for w, *_ in whys]:      # a folder with something else in it than before
            had, here = was.get(place), now_in.get(place, [])
            more = [f"new in it: {', '.join(x for x in here if x not in had)}"] * bool(had is not None and set(here) - set(had)) + [f"gone: {', '.join(x for x in had if x not in here)}"] * bool(had and set(had) - set(here))
            out.append(f"  {title(place)}   ({p.path}{'; ' + '; '.join(more) if more else ''}){because}\n      \"{first_words(p)}\"\n      Do its title and this sentence still say what it is for? Or does the new thing belong somewhere else?")
        elif not whys[0][2]:
            older.append(f"  {title(place)}{because}")
        else:
            said = [s for s in dict.fromkeys(sentence(project, place, w) or (first_words(p) if p.kind == "Lesson" else "") for w in rest) if s]
            out.append(f"  {title(place)}{because}" + "".join(f'\n      "{s}"' for s in said[:3]))
    return "\n".join(out + ["Still open from before:"] * bool(older) + older) + "\nNot right anymore? Correct it.\nStill right? Say: right <ID> \"<what you saw>\". That is for what stands behind \"because of\". What stands behind \"from before\" is asked after that\nDid you only change the words of something, and not what it means? Say for that one: right <ID> \"only other words\""


def look_once(project):
    """What belongs to a change too, and needs no answer: the rules that count there, the issues about it, and the plans under a new vision. [(title, [rows])]"""
    same, code = {(r[0], r[1]) for r in rows_of(project, "Same") if len(r) > 1}, meaning(project)      # somebody said already: only other words
    changed, row = [project.pieces[i] for i in what_changed(project) if i in project.pieces and (i, code[i]) not in same], lambda i: f"  {i}  {project.pieces[i].title}"
    code = [p for p in changed if p.path.startswith("Code/") and p.kind in ("File", "Block")]
    kinds = lambda places, kind: list(dict.fromkeys(i for p in places for i, *_ in p.pointers if i in project.pieces and project.pieces[i].kind == kind and not project.pieces[i].archived))
    rules = kinds([q for p in code for q in (p, project.page(p))], "Rule")
    around = [i for i in kinds([w for p in code for w in project.way(p) if w.path], "Rule") if i not in rules]
    open_ = lambda places: [i for i in dict.fromkeys(i for p in places for i in project.used_by.get(p.id, [])) if project.pieces[i].kind == "Issue" and not project.pieces[i].archived]
    issues = open_(code)
    near = [i for i in open_([project.page(p) for p in code]) if i not in issues]
    out = [("DOES IT STILL FOLLOW THESE? They count for what you changed", [row(i) for i in rules] + ([f"  and {len(around)} more from the folders around it: find {project.page(code[0]).id}" + " and so on" * (len({project.page(p).id for p in code}) > 1)] if around else []))]
    out += [("IS THIS STILL OPEN? It is about what you changed", [row(i) for i in issues] + ([f"  and {len(near)} more about the same file: {', '.join(near[:8])}"] if near else []))]
    by = {p.id: [i for i in project.used_by.get(p.id, []) if project.pieces[i].path.startswith("Code/") and project.pieces[i].kind in ("File", "Block")] for p in changed if p.kind == "Lesson"}
    out += [("DOES THIS CODE DO WHAT THE LESSON SAYS NOW?", [f"{row(i)}: {', '.join(at[:12])}" for i, at in by.items() if at])]
    out += [("THE VISION CHANGED", ["  Does every agreed plan still fit? See: find plans"])] if any(p.id == "Doc-001" for p in changed) and any(p.kind == "Plan" and not p.archived and not is_idea(p) for p in project.pieces.values()) else []
    return [(title, rows) for title, rows in out if rows]


def last(project):
    """The last version: its number, when it was saved, and everything in it."""
    path = os.path.join(project.root, *LIST.split("/"))
    rows = open(path, encoding="utf-8").read().split("\n") if os.path.exists(path) else []
    head = rows[0].split("\t") if rows and rows[0].startswith("Version\t") else ["", "0", ""]
    return int(head[1]), head[2].strip(), {r[0]: tuple(r[1:]) for r in (l.rstrip("\r").split("\t") for l in rows[1:]) if len(r) > 4 and r[0] not in ("Same", "True")}


def version(project):
    return last(project)[:2]


def snapshot(project, number, time):
    """The text of the list: everything in the project, and the texts that we keep."""
    texts = {p.id: json.dumps(p.text.strip(), ensure_ascii=False) for p in project.pieces.values() if p.kind in KEEP and not p.archived}
    texts[LIKES] = json.dumps(project.likes.strip(), ensure_ascii=False)
    old, was = doubts(project), {r[0]: r[1] for r in rows_of(project, "In") if len(r) > 1}      # as long as nobody looked at a folder, it keeps what stood in it before
    extra = [("Seal", project.seal())] + [("Code", i, c) for i, c in sorted(meaning(project).items())] + [("In", i, was[i] if i in [w for w, *_ in old.get(i, [])] and i in was else "|".join(names)) for i, names in sorted(holding(project).items())] + [("Old", i, why, str(v)) for i, whys in sorted(old.items()) for why, v, _ in whys]
    return "\t".join(("Version", str(number), time)) + "\n" + "".join("\t".join(r) + "\n" for r in extra) + "".join("\t".join((id,) + row + (texts.get(id, ""),)) + "\n" for id, row in sorted(now(project).items()))


def differences(project, before=None):
    """What changed since the last version: [(ID, what, what to check, title, place)]."""
    before, here, out = before or last(project)[2], now(project), []
    if not before:
        return out
    for id in sorted(set(before) | set(here)):
        old, new = before.get(id), here.get(id)
        if old and new and old[:2] == new[:2] or old and not new and old[3] == "(no ID yet)" and any(n[1] == id for n in here.values()):      # or it only got its ID
            continue
        archived = new and id in project.pieces and project.pieces[id].archived
        what = ("new" if not old else "gone" if not new else "archived" if archived and old[1] != new[1]
                else "moved" if old[0] == new[0] else "changed and moved" if old[1] != new[1] else "changed")
        linked = [] if what in ("moved", "new") else (new or old)[2].split() + project.depends(id) + project.tests(id) + (old[2].split() if old else [])      # also what it pointed to before
        out.append((id, what, [i for i in dict.fromkeys(linked) if i in here and i != id], (new or old)[3], (new or old)[1]))
    return out


def kept_text(project, path):
    """A file as it was in the last version. Empty before the first one, and None when it can't be read."""
    number = last(project)[0]
    try:
        with open(os.path.join(project.root, SAVES, f"Version-{number:03}.txt"), encoding="utf-8") as f:
            code = next((l.split("\t", 1)[0] for l in f.read().split("\n") if l.endswith("\t" + path)), None)
        with open(os.path.join(project.root, SAVES, "files", code), "rb") as f:
            return zlib.decompress(f.read()).decode("utf-8").replace("\r\n", "\n")
    except (OSError, TypeError, ValueError, zlib.error):
        return None if number else ""


def counts_now(project, before):
    """What counts from now on, and didn't at the last save, or counts for something else: [lines]. The location comes from the pointers, so it is always true."""
    out, here = [], now(project)
    for id, p in project.pieces.items():
        if p.kind not in ("Rule", "Skill", "Flow"):
            continue
        old, places = before.get(id), project.met(p)
        where = ("Found at " if p.kind != "Rule" else "Counts for ") + places[0] + (f", and {len(places) - 1} more" if len(places) > 1 else "") if places else "Nobody meets it, because nothing points to it"
        then = project.met(p, [i for i, row in before.items() if id in row[2].split()])
        what = ("over" if old and p.archived and not old[1].startswith("Archive/") else "" if p.archived else "new" if not old
                else "changed (only other words? then say nothing)" if old[4] and (old[3], plain(project, json.loads(old[4]))) != (p.title, plain(project, p.text.strip())) else "" if places[:1] == then[:1] else "counts now" if not then else "found somewhere else now" if p.kind != "Rule" else "counts for something else now" if places[:1] != then[:1] else "")
        if what:
            out.append(f"  {p.kind}, {what}: {id}  {p.title}" + ("" if what == "over" else f". {where}"))
    out += [f"  {id.split('-')[0]}, gone: {id}  {row[3]}" for id, row in before.items() if re.match("Rule|Skill|Flow", id) and id not in here and not row[1].startswith("Archive/")]
    likes = json.loads(before[LIKES][4]) if LIKES in before and before[LIKES][4] else kept_text(project, LIKES)
    if likes is not None:
        lines = lambda t: [re.sub(r"^[-*|\s]+|[*|]|[\s.|]+$", "", l) for l in t.split("\n")[1:] if re.search(r"\w", l) and l[:1] != "#" and "Default-preferences.md" not in l]
        was, new = lines(likes), lines(project.likes)
        out += [f"  Preference, new: {l}. Every session reads it at the start" for l in new if l not in was] + [f"  Preference, gone: {l}" for l in was if l not in new]
    return out


def lost(project, id):
    """After a move: what the old folders said, and the new ones do not. Said once, and not for each block."""
    piece, before = project.pieces.get(id), last(project)[2]
    if not piece or piece.kind not in ("File", "Folder", "Block") or id not in before:
        return ""
    if piece.kind == "Block":      # what the old file said counted for it too
        file = next((i for i, row in before.items() if i.startswith("File-") and row[1] == before[id][1]), "")
        new = {i for p in project.way(piece) + [piece, project.page(piece)] for i, *_ in p.pointers}
        gone = [i for i in (before[file][2].split() if file else []) if re.match("Rule|Lesson", i) and i in project.pieces and i not in new]
        return ". Its old file also said this, and here nothing says it now. Is it still needed? Then add it: " + ", ".join(f"{i}  {project.pieces[i].title}" for i in gone) if gone else ""
    parts = before[id][1].split("/")[:-1]
    old = [p for n in range(1, len(parts) + 1) for p in project.pieces.values() if p.kind == "Folder" and p.path == "/".join(parts[:n])]
    new = {i for p in project.way(piece) + [piece] for i, *_ in p.pointers}
    gone = [i for p in old if p not in project.way(piece) for i, *_ in p.pointers if re.match("Rule|Lesson", i) and i in project.pieces and i not in new]
    return ". Its old folder also said this, and here nothing says it now. Is it still needed? Then add it: " + ", ".join(f"{i}  {project.pieces[i].title}" for i in dict.fromkeys(gone)) if gone else ""


def last_files(project, number=None):
    """The locations of all files in the last version, or in another one."""
    try:
        with open(os.path.join(project.root, SAVES, f"Version-{number or last(project)[0]:03}.txt"), encoding="utf-8") as f:
            return {l.split("\t", 1)[1] for l in f.read().split("\n") if "\t" in l}
    except (OSError, ValueError, TypeError):
        return set()


def old_loads(project, ever=False):
    """After a move: files of the app that still ask for the old location. Tests do not always see that. Or for a location from any version before."""
    was, out = set().union(*(last_files(project, n) for n in range(1, last(project)[0] + 1))) if ever else last_files(project), []
    for path in [p for p in project.files if p.startswith("Code/") and p.endswith((".html", ".js", ".mjs", ".css", ".ts", ".jsx", ".tsx"))] if was else []:
        for name in dict.fromkeys(re.findall(r"""["'(`]\s*((?:\./|\.\./)*[\w@/.-]+\.\w{1,5})\s*["')`?#]""", project._text(path) or "")):
            place = os.path.normpath(os.path.join(os.path.dirname(path), name)).replace(os.sep, "/")
            if place in was and not os.path.exists(os.path.join(project.root, place)):
                out.append(f"{path} still asks for {place}")
    return out


def old_names(project):
    """Places that still use a title, a path or a file name that is gone: ["file, line 7: the old name"]. A pointer has an ID, so
    the tools follow it. A name that somebody just wrote down stays behind, and nothing points to it."""
    before, here, words = last(project)[2], now(project), set()
    titles, names = {p.title for p in project.pieces.values() if not p.archived}, {os.path.basename(p) for p in project.files + project.hidden + project.folders}
    for id, (_, place, _, title, *_) in before.items():
        gone = id not in here or project.pieces.get(id) and project.pieces[id].archived and not place.startswith("Archive/")      # after the save, nobody is asked again
        if id in here and gone and id.startswith(("Plan-", "Issue-")):      # it is over, and a sentence like "wait until Issue-010 is solved" stays behind
            words.add(id)
        if (gone or here[id][3] != title) and " " in title and title[0] != "(" and title not in titles:
            words.add(title)
        if "/" in place and not os.path.exists(os.path.join(project.root, place)):
            name = os.path.basename(place)
            words.add(place)
            if name not in names and "." in name:
                stem = re.sub(rf"^{ID}_", "", name.rsplit(".", 1)[0])
                words |= {name} | {w for w in (stem, stem.partition("-")[2]) if "-" in w and not any(w in n for n in names)}
    if not words:
        return []
    return names_in(project, words)


def names_in(project, words):
    """The lines in the project that have one of these words: [\"file, line 7: the word\"]."""
    find, out = re.compile(r"(?<![\w/-])(" + "|".join(map(re.escape, sorted(words, key=len, reverse=True))) + r")(?![\w-])"), []
    for path in project.files:
        if not path.startswith(("Archive/", "Memory/History/")) and path not in MADE_BY_US:
            for n, line in enumerate((project._text(path) or "").split("\n"), 1):
                hits = list(dict.fromkeys(find.findall(line)))
                out += [f"{path}, line {n}: {w}" for w in hits if not any(h != w and h in project.pieces and project.pieces[h].title == w for h in hits) and "The owner tries: " not in line]      # "end" wrote that one itself
    return out


def asked(project, text):
    """A plan without how far it is, and without when it comes."""
    return re.sub(r"\s+", " ", re.sub(r"(?m)(?:Busy since|Not seen yet:|Seen:|^When:|^Built already:).*$", "", bare(project, text))).strip()


def dropped(project, old, new):
    """The sentences that were agreed, and that aren't there anymore, or say something else now. What only came in isn't one, and what was still open or built already neither."""
    words = lambda text: re.sub(r"\W+", " ", text).strip().lower()
    def keep(text):
        text = re.sub(r"(?m)(?:Busy since|Not seen yet:|Seen:|^When:|^Ended:|^Built already:).*$", "", bare(project, text))
        text = re.sub(r"(?ims)^\W*what is (?:still )?open\b.*?(?=^[#* ]*[A-Z][^\n]{0,60}:\W*$|\Z)", "", text)
        return re.sub(r"(?<=[^\s:])[ ]*\n[ ]*(?=\w)(?!\d+[.)] |\w+:)", " ", text)      # a sentence can go on in the next line
    there = f" {words(re.sub(r'(?m)^[ ]*[0-9]+[.)] ', '', keep(new)))} "
    said = [s.strip() for l in keep(old).split("\n") for s in re.split(r"(?<=[.!?]) +(?=[A-Z\"*])", re.sub(r"^\W*(?:\d+[.)] )?\s*", "", l))]
    return [s for s in said if words(s) and f" {words(s)} " not in there]


def decided(project, changed):
    """What was decided before and is different now. The owner does not have to say yes again, but has to hear it."""
    then = last(project)[2]
    ids = [(id, what) for id, what, *_ in changed if (re.match(r"Rule-|Doc-001$", id) or id in project.pieces and project.protected(project.pieces[id])) and what in ("changed", "gone", "archived", "changed and moved")]
    more = {}
    for id, what, *_ in changed:
        old, piece = json.loads(then[id][4]) if id in then and then[id][4] else "", project.pieces.get(id)
        yes = re.search(rf"(?m)^{APPROVED}:[ ]*(.*)$", old)
        if id.startswith("Flow-") and old and re.search(rf"(?m)^{APPROVED}:[ ]*yes\b", old) and (not piece or piece.archived or plain(project, old) != plain(project, piece.text.strip())):
            ids.append((id, what))
            more[id] = ". It holds a lasting yes of the owner" + ("" if piece and not piece.archived else ", and that is over now")
        if not re.match("Plan-|Idea-|History-", id) or then.get(id, ("", ""))[1].startswith("Archive/") or not yes or not said_yes(yes.group(1)):
            continue      # nobody agreed to it, or it was over already
        less, when = dropped(project, old, piece.text) if piece else [], lambda text: (re.search(r"(?mi)^When:[ ]*(now|next|later)", text) or ["", "later"])[1].lower()
        ended = piece and piece.archived and (re.findall(r"(?m)^Ended: \S+ (.*)$", piece.text) or [""])[-1]
        if not piece or less or ended is not None and ended is not False and not re.match(r"(?i)built\b", ended) or when(old) != "later" and when(piece.text) == "later":
            ids.append((id, what))
            more[id] = (f". It ended: {ended}" if ended and not re.match(r"(?i)built\b", ended) else "") + (". It comes later now" if piece and not piece.archived and when(old) != "later" and when(piece.text) == "later" else "") + (". Not in it anymore: " + "; ".join(f'"{l}"' for l in less[:2]) + (f", and {len(less) - 2} more" if len(less) > 2 else "") if less else "")
    return [f"  {i}  {project.pieces[i].title if i in project.pieces else then[i][3]}: {what}{more.get(i, '')}" for i, what in dict(ids).items() if i in more or i not in project.pieces or i not in then or not then[i][4] or project.pieces[i].archived or plain(project, json.loads(then[i][4])) != plain(project, project.pieces[i].text.strip())]


def their_words(project, line):
    """The yes that stands beside a change of something protected, so the owner sees if it was really theirs."""
    id, said = (re.search(ID, line) or [""])[0], agreed_now(project)
    piece = project.pieces.get(id)
    page = next((said[i] for i in [id] + ([project.page(piece).id] + [w.id for w in project.way(piece)] if piece else []) if i in said), "")
    return line + (f". The yes beside it: {line_of(project.pieces[page], APPROVED)}" if page else "")


def should_know(project, days=7):
    """What was decided before and changed in the last week, the newest first: [lines]. One session can forget to tell it, and then the next one still can. What is new is not here, because those are the owner's own words."""
    out, today = {}, datetime.date.today()
    for _, text in sorted(project.changes().items(), reverse=True):
        head = re.match(r"# Version \d+, (\d{4}-\d\d-\d\d)[^\n]*\n\n" + KNOW + r"\n((?:  .*\n)+)", text)
        day = datetime.date.fromisoformat(head.group(1)) if head else None
        for line in head.group(2).rstrip("\n").split("\n") if head and (today - day).days <= days else []:
            out.setdefault(line.strip(), f"{day.day} {day:%B}: {line.strip()}")
    return list(out.values())


def agreed_now(project):
    """What the owner agreed with since the last version: {place: the history page that says it}."""
    before = last(project)[2]
    return {i: p.id for p in project.pieces.values() if p.kind == "History" and p.id not in before and said_yes(line_of(p, APPROVED)) for i, _, _, _ in p.pointers}


def before_text(project, path):
    """A file as it was in the last version."""
    try:
        with open(os.path.join(project.root, SAVES, f"Version-{last(project)[0]:03}.txt"), encoding="utf-8") as f:
            code = next((l.split("\t")[0] for l in f.read().split("\n") if l.endswith("\t" + path)), "")
        with open(os.path.join(project.root, SAVES, "files", code), "rb") as f:
            return zlib.decompress(f.read()).decode("utf-8", errors="replace").replace("\r\n", "\n")
    except (OSError, zlib.error):
        return None


def counted_on(project):
    """Code that says something else now about what others can count on, with who uses it: [(piece, [IDs])]."""
    out, says = [], lambda text: (re.search(r"(?m)^\W*Others count on:[ ]*(.*?)[ ]*$", text or "") or ["", ""])[1]
    for id, what, *_ in differences(project):
        p = project.pieces.get(id)
        if p and p.kind == "File" and what.startswith("changed") and says(before_text(project, p.path)) and says(before_text(project, p.path)) != says(p.text):
            users = [u for u in project.users(id) if u != id]
            out += [(p, users)] if users else []
    return out


def guarded(project):
    """What only the owner may change, and changed without their yes."""
    said, known = agreed_now(project), lambda p: any("Protected:" in (before_text(project, f) or "Protected:") for f in [project.page(p).path if p.kind != "Folder" else page_of(p.path)] + [page_of(w.path) for w in project.way(p) if "Protected:" in w.text])      # a protection that is new now doesn't count yet
    before = last(project)[2]
    for id, what, _, title, _ in differences(project):      # what was protected stays protected, also in another file
        piece, place = project.pieces.get(id), before.get(id, ("", ""))[1]
        if not place or place.startswith("Archive/") or not re.match(rf"{ID}$", id) or piece and (piece.archived or project.protected(piece)):
            continue
        parts = place.split("/")
        pages = [page_of(place) if id.startswith("Folder-") else place] + [page_of("/".join(parts[:n])) for n in range(len(parts))]
        why = next((m.group(1) for m in (re.search(r"(?m)^\W*Protected:[ ]*(\S.*?)\W*$", before_text(project, f) or "") for f in pages) if m), "")
        old = project.find(place)
        around = {id} | {p.id for q in (piece, old) if q for p in project.way(q) + [q, project.page(q)]}
        moved = piece and piece.path != place and not id.startswith("Folder-")      # a yes for moving it isn't a yes for taking the protection away
        if why and (moved or not around & set(said)):
            return f"{id}  {title} was protected: {why}\n" + ("Now nothing says that. Did it move? Then write \"Protected:\" there too." if piece else "Now it is gone.") + ("" if moved else "\nDid the owner agree to it? Then write that in a new history that points to it, with:  Approved: yes, <date>: \"<their words>\". If not, put it back.")
    for id, what, _, title, _ in differences(project):
        piece = project.pieces.get(id)
        around = {id} | ({w.id for w in project.way(piece)} | {project.page(piece).id} if piece else set())
        if piece and what not in ("moved", "new") and project.protected(piece) and known(piece) and not around & set(said):
            return f"{id}  {title} is protected: {project.protected(piece)}\nDid the owner agree? Then write that in a new history that points to it, with:  Approved: yes, <date>: \"<their words>\". If not, put it back."
    return ""


def why_not_stable(project):
    """What is wrong with this version. A stable one works, and its structure is right. What nobody checked yet is no reason: you can see it."""
    from tool_check import problems
    from tool_test import command, passed, wrong_at
    out = problems(project)[0]
    if command(project) and any(f.startswith("Code/") and not f.endswith(".md") for f in project.files) and not passed(project):
        out.append(f"the tests went wrong for exactly this code, at: {', '.join(wrong_at(project))}. Look why, and run them again there" if wrong_at(project) else "the tests didn't all pass for the code as it is now. Run: test")
    return out


KNOW = "The owner should know:"
SAVES = ".saves"      # every version as a whole, also the thing itself. A file that did not change is kept only once


def keep_all(root, number):
    home, rows = os.path.join(root, SAVES), []
    os.makedirs(os.path.join(home, "files"), exist_ok=True)
    for here, folders, files in os.walk(root):
        folders[:] = sorted(f for f in folders if not made_by_program(here, f))
        for file in kept_files(here, files):      # a real key is never copied
            with open(os.path.join(here, file), "rb") as f:
                data = f.read()
            code = hashlib.sha256(data).hexdigest()[:32]
            place = os.path.join(home, "files", code)
            if not os.path.exists(place) or not os.path.getsize(place):
                put(root, place, zlib.compress(data, 6))
            rows.append(f"{code}\t{os.path.relpath(os.path.join(here, file), root).replace(os.sep, '/')}")
    write(root, f"{SAVES}/Version-{number:03}.txt", "\n".join(rows) + "\n")


def all_there(home, found):
    return all(os.path.exists(os.path.join(home, "files", code)) for code, _ in found)


def back(root, words):
    """Puts files or folders back as they were, one after the other."""
    if len(words) > 2:
        return max([back_one(root, [words[0], w], True) for w in words[1:]]) or max([back_one(root, [words[0], w]) for w in words[1:]])      # first look if all of it can go back
    return back_one(root, words)


def back_one(root, words, look=False):
    """Puts one file or folder back as it was. How it is now is kept first."""
    home = os.path.join(root, SAVES)
    all = sorted(v for v in os.listdir(home) if v.startswith("Version-")) if os.path.isdir(home) else []
    name = next((v for v in all if words and words[0].isdigit() and v == f"Version-{int(words[0]):03}.txt"), "")
    if len(words) != 2 or not name:
        print("Bring files or folders back, like: back 3 Code/payment.js\nThe versions:\n" + ("\n".join(f"  {int(n):>4}  {time}   {state}   {what}" for n, time, state, what in versions(Project(root))[-40:]) or "  none yet"))
        return 1
    place = words[1].replace("\\", "/").strip("/")
    place = place[8:] if place.startswith("Project/") else place
    known = Project(root).pieces.get(place)      # an ID is fine too
    place = (known.path if known.kind != "Folder" or known.path else place) if known else place
    with open(os.path.join(home, name), encoding="utf-8") as f:
        rows = [l.split("\t", 1) for l in f.read().split("\n") if l]
    found = [(code, path) for code, path in rows if (path == place or path.startswith(place + "/")) and ".." not in path.split("/")]
    if not found:
        same = [p for _, p in rows if os.path.basename(p) == os.path.basename(place)]
        print(f"There was no {place} in version {int(words[0])}." + ("\nIt can have been somewhere else then: " + ", ".join(same[:5]) if same else ""))
        return 1
    if not all_there(home, found):
        print("The old files aren't in this copy of the project, only the list of them. They are where the project was saved.")
        return 1
    kept, data = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d-%H%M%S"), {}
    for code, file in found:      # first read all of it, so a damaged copy changes nothing
        try:
            with open(os.path.join(home, "files", code), "rb") as f:
                data[code] = zlib.decompress(f.read())
        except zlib.error:
            print(f"The kept copy of {file} is damaged, so nothing was changed. Try another version.")
            return 1
    if look:
        return 0
    for code, file in found:
        path = os.path.join(root, *file.split("/"))
        if os.path.exists(path):
            old = os.path.join(home, "Before-going-back", kept, *file.split("/"))
            os.makedirs(os.path.dirname(old), exist_ok=True)
            os.replace(path, old)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write(data[code])
    twice = [t for t in Project(root).twins if t[1] in dict((p, 1) for _, p in found) or t[2] in dict((p, 1) for _, p in found)]
    if twice:
        print("It was moved after that version, so now it is there twice. Take away the one that you don't want:\n" + "\n".join(f"  {i}: {a} and {b}" for i, a, b in twice[:10]))
    newer = [f for f in Project(root).files if f.startswith(place + "/") and f not in {p for _, p in found}]
    if newer:
        print("These came later, and are still there: " + ", ".join(newer[:8]) + (f", and {len(newer) - 8} more" if len(newer) > 8 else ""))
    print(f"{len(found)} file{'s are' if len(found) > 1 else ' is'} back as in version {int(words[0])}. How it was just now is kept in Project/{SAVES}/Before-going-back/{kept}.\nGoing back is a change too, so: follow")
    return 0


def versions(project):
    """All versions: [number, when, stable or not, what changed]."""
    return [r for r in (l.split("\t") for l in (project._text(f"{SAVES}/versions.txt") or "").split("\n")) if len(r) == 4]


def put(root, path, data):
    """Writes a file next to it first, and then puts it in its place at once. So a save that is cut off never leaves half a file."""
    half = os.path.join(root, SAVES, "being-written")
    os.makedirs(os.path.dirname(half), exist_ok=True)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(half, "wb") as f:
        f.write(data)
    if os.path.exists(path):
        os.chmod(half, os.stat(path).st_mode)
    os.replace(half, path)


def write(root, path, text, how="w"):
    path = os.path.join(root, *path.split("/"))
    if how == "w":
        put(root, path, text.encode("utf-8"))
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, how, encoding="utf-8", newline="\n") as f:
        f.write(text)


def correct_titles(project):
    """A better title goes to every pointer, and to the name of the file. Only when the old one is the title of the last version, so nothing else is touched."""
    before, count = last(project)[2], 0
    for id, piece in project.pieces.items():
        old = before[id][3] if id in before else None
        if old and old != piece.title and not piece.archived:
            named = re.compile(rf"(?<![\w-])({id}  +){re.escape(old)}(?:{AFTER}|(?=\W*$))")
            for path in sorted({f for p in project.pieces.values() if not p.archived for i, _, _, f in p.pointers if i == id}):
                lines = project.bytes(path).decode("utf-8", errors="surrogateescape").split("\n")
                for line in {n for p in project.pieces.values() for i, _, n, f in p.pointers if i == id and f == path}:
                    lines[line - 1], n = named.subn(lambda m: m.group(1) + piece.title, lines[line - 1])
                    count += n
                put(project.root, os.path.join(project.root, path), "\n".join(lines).encode("utf-8", errors="surrogateescape"))
    for piece in project.pieces.values():
        if piece.kind in KEEP and not piece.archived and piece.path.endswith(".md") and os.path.basename(piece.path) != file_name(piece) + ".md":
            os.replace(os.path.join(project.root, piece.path), os.path.join(project.root, os.path.dirname(piece.path), file_name(piece) + ".md"))
            count += 1
    if count:
        print("A title changed, so its pointers and its file name did too.")


def move_agreed(project):
    """An idea that the owner said yes to is a plan now. It keeps its ID."""
    for p in project.pieces.values():
        if p.kind == "Plan" and p.path.startswith("Docs/Ideas/") and not is_idea(p):
            os.makedirs(os.path.join(project.root, "Docs", "Plans"), exist_ok=True)
            os.replace(os.path.join(project.root, p.path), os.path.join(project.root, "Docs", "Plans", os.path.basename(p.path)))
            print(f"{p.id}  {p.title} is agreed, so it stands in Plans now.")


def far(plan):
    """How far a plan is, in a few words."""
    all_ = steps(plan)
    count = lambda state: len([1 for s in all_ if s[2] == state])
    parts = [f"{count('seen')} of {len(all_)} steps seen working"] * bool(all_) + [f"step {n} is being made" for n, _, state, _ in all_ if state == "busy"] + [f"{count('not seen yet')} not seen yet"] * bool(count("not seen yet"))
    return ", ".join(parts)


def first_words(piece):
    """The first sentence of a doc."""
    line = next((l.strip() for l in piece.text.split("\n")[1:] if l.strip() and not re.match(r"[#>|`\-*]|\w+:", l.strip())), "")
    line = POINTER.sub(lambda m: m.group(2) or "", line)
    return re.split(r"(?<=[.!?]) ", line)[0]


def write_lists(project):
    """The roadmap and the list of all parts. They come from the plans and the docs, so they are always right."""
    row = lambda p, more: f"- {p.id}  {p.title}" + (f"\n  {more}" if more else "")
    open_, road = [p for p in project.pieces.values() if not p.archived], project.roadmap()
    ideas, issues = [p for p in open_ if is_idea(p)], [p for p in open_ if p.kind == "Issue"]
    parts = [(k, [row(project.pieces[i], far(project.pieces[i])) for i in road[k]]) for k in ("Now", "Next", "Later")]
    parts += [("Ideas, not agreed yet", [row(p, "") for p in ideas]), ("Wrong, or not known", [row(p, "") for p in issues])]
    note = "*Made by `save`, from the {}. So don't change it here.*\n"
    out = {ROADMAP: "# Roadmap: which plan comes now, next and later\n\n" + note.format("plans") + "".join(f"\n## {k}\n\n" + ("\n".join(rows) or "Nothing.") + "\n" for k, rows in parts)}
    docs = [p for p in open_ if p.kind == "Doc" and p.path.startswith("Docs/How-it-works/")]
    out[CONTENTS] = "# All parts: what there is, in one list\n\n" + note.format("docs") + "\n" + ("\n".join(row(p, first_words(p)) for p in docs) or "Nothing yet.") + "\n"
    for path, text in out.items():
        have = project._text(path)
        if have != text:
            known = set(((before_text(project, path) or "") + "\n" + text + "\n" + note).split("\n"))
            typed = [l.strip() for l in (have or "").split("\n") if l.strip() and l not in known] if last(project)[0] and before_text(project, path) else []
            if typed:
                print(f"Somebody wrote this in {path} by hand, and that list is made again at every save. Is it a wish? Then put it in a plan, an idea or a doc:\n" + "\n".join("  " + l for l in typed[:10]))
            elif last(project)[0] and before_text(project, path) and have is not None and have.strip() != before_text(project, path).strip():
                print(f"Somebody changed {path} by hand: another order, or a line that is gone. That list is made again at every save. Is it a wish? Then change it where the list comes from: the plans, or the docs.")
            write(project.root, path, text)


def save(root):
    """Always keeps it, because what isn't kept can be lost. It says honestly if this version is stable."""
    from tool_check import secrets, problems, shorter
    from tool_new import number as give_numbers
    from tool_map import make as make_map
    give_numbers(root)
    correct_titles(Project(root))
    move_agreed(Project(root))
    project = Project(root)
    stop = "\n".join("  " + s for s in secrets(project)) or guarded(project)
    if stop:
        print("Not saved.\n" + stop)
        return 1
    write_lists(project)
    number, _, before = last(project)
    changed, time = differences(project), datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    wrong, old = why_not_stable(project), versions(project)
    state = "not stable" if wrong else "stable"
    tell = lambda: print(f"\nVersion {last(Project(root))[0]} is NOT STABLE. Repair this, and save again:\n" + "\n".join("  " + w for w in shorter(wrong)[:20])) if wrong else None
    if before and not changed:
        if old and old[-1][2] != state:      # for example: now the tests passed
            old[-1][2] = state
            write(root, f"{SAVES}/versions.txt", "".join("\t".join(r) + "\n" for r in old))
        make_map(root)
        print(f"Nothing changed, so this is still version {number}" + (", stable." if not wrong else "."))
        tell()
        return 1 if wrong else 0
    number, here = number + 1, now(project)
    different = [their_words(project, t) for t in decided(project, changed)] if before else []
    once = [f"What others count on changed: {p.id}  {p.title}. These use it: " + ", ".join(users) for p, users in counted_on(project)] + ["The vision changed. Does every agreed plan still fit? See: find plans"] * any(t.startswith("THE VISION") for t, _ in look_once(project)) if before else []
    told = [t for t in different if not t.startswith("  Rule-")]      # the rules are told under what counts
    agreed = counts_now(project, before)
    if before:
        lines = []
        for id, what, _, title, _ in changed:
            was, new = before.get(id), here.get(id)
            lines.append(f"{id}  {title}: {what}")
            if was and was[1] != (new or was)[1]:
                lines.append(f"    was in: {was[1]}")
            if was and was[2] != (new or ("", "", ""))[2]:
                lines.append(f"    pointed to: {was[2] or 'nothing'}")
            if was and was[4] and what not in ("moved", "archived"):
                lines += ["    " + l for l in json.loads(was[4]).split("\n")]
        write(root, f"{SAVES}/Changes-{number:03}.md", f"# Version {number}, {time}: what changed, and how it was before\n\n" + (KNOW + "\n" + "\n".join(different) + "\n\n" if different else "") + "```\n" + "\n".join(lines).replace("```", "...") + "\n```\n")
    text, today = snapshot(project, number, time), time[:10]
    keep_all(root, number)      # first the files, and at the very end the list that says that they are kept. So a save that is cut off is done again
    write(root, SEEN, "".join(f"{id}\t{today}\twritten\n" for id, what, *_ in (changed or [(i, "new") for i in here]) if what in ("new", "changed", "changed and moved") and LOOK_AT(id)), "a")
    names = [f"{title}" for id, what, _, title, _ in changed if id == LIKES or id in project.pieces and project.pieces[id].kind != "Folder"] if before else ["the first one"]
    old = [r for r in old if r[0] != str(number)] + [[str(number), time, state, ", ".join(names[:4]) + (f", and {len(names) - 4} more" if len(names) > 4 else "")]]
    write(root, f"{SAVES}/versions.txt", "".join("\t".join(r) + "\n" for r in old))
    write(root, LIST, text)
    make_map(root)
    print(f"Saved as version {number}" + ("." if wrong else ", stable."))
    tell()
    if agreed:
        print("\nWHAT COUNTS HAS CHANGED. Does the owner know it? If not, tell them:\n" + "\n".join(agreed[:8]) + (f"\n  and {len(agreed) - 8} more. See: find kept" if len(agreed) > 8 else ""))
    left = doubts(Project(root))
    if left:
        print(f"\nNobody checked yet: {', '.join(f'{i}  {project.pieces[i].title}' for i in list(left)[:5])}{f', and {len(left) - 5} more' if len(left) > 5 else ''}. See: follow")
    if once:
        print("\n" + "\n".join(once))
    if told:
        print("\nThe owner agreed to these before, and they are different now. Tell them what changed, in a sentence:\n" + "\n".join(told))
    ids = {id for id, *_ in changed} or set(here)
    about = lambda r: (re.match(r"[A-Z][a-z]+-\d+", r) or [""])[0]      # only what changed, or what is about the whole project. The rest is in check, because nobody reads the same list twice
    look = shorter([r for r in problems(project)[1] if about(r) in ids or not about(r) and not r.startswith("In ")])
    if look:
        print("\nTo look at:\n" + "\n".join("  " + r for r in look[:6]) + (f"\n  and {len(look) - 6} more. See: check" if len(look) > 6 else ""))
    print("\nThe map is new. Did you send it in this chat? What the owner has there is an old copy, so send Map.html again, once, at the end of your answer. In their browser it updates itself. Do they want it only there, or only when they ask? Then send nothing.")
    return 1 if wrong else 0


LOOK_AT = lambda id: re.match("Doc|Rule|Lesson|Skill|Flow|File|Folder", id)      # what somebody compares with the real thing


def right(project, id, words):
    """Somebody looked at it, and it is still right. Their words are kept."""
    old, code, piece = doubts(project), meaning(project), project.pieces.get(id)
    if not piece and id != LIKES or len(words.split()) < 2:      # one word is no look
        print('Say what you checked, and what you saw, like: right <ID> "..."\nNobody checked yet: ' + (", ".join(old) or "nothing"))
        return 1
    if re.fullmatch(r"(?i)(?:only|just) (?:in )?(?:other|different) words\W*", words):      # only exactly this, because it takes away all that is linked to the change
        saved = [p for p, whys in old.items() for w, v, new in whys if w == id and not new and v == last(project)[0]]      # it was changed and saved already
        if id not in what_changed(project) and not saved:
            print("That is only for something that you changed.")
            return 1
        write(project.root, LIST, f"Same\t{id}\t{code[id]}\t{words}\n" if id in what_changed(project) else "".join(f"True\t{p}\t{id}\t{code.get(id, '-')}\n" for p in saved), "a")
        print(f"Good. What is linked to {id} is still right, because it means the same.")
        return 0
    if not piece:
        print(f"{LIKES} itself is asked nowhere, only what goes by it. See: follow")
        return 1
    whys = [w for w, *_ in answered(old.get(id, []))]
    write(project.root, LIST, "".join(f"True\t{id}\t{w}\t{code.get(w, '-')}\n" for w in whys), "a") if whys else None
    if id in whys:      # from here on, this is what was in the folder
        write(project.root, LIST, f"In\t{id}\t{'|'.join(holding(project).get(id, []))}\n", "a")
    write(project.root, SEEN, f"{id}\t{datetime.date.today().isoformat()}\t{words}\n", "a")
    left = doubts(Project(project.root))
    print(f"Good, {id}  {piece.title} is noted{', for: ' + ', '.join(whys) if whys else ''}. " + (f"Nobody checked yet: {', '.join(left)}" if left else "Everything that is linked to a change was checked."))
    return 0


def oldest(project):
    """What nobody looked at for the longest time. For when you go through the whole project."""
    seen = {}
    for r in (l.split("\t") for l in (project._text(SEEN) or "").split("\n")):
        if len(r) == 3:
            seen[r[0]] = (r[1], r[2])
    rows = sorted(((seen.get(p.id, ("never", ""))[0], p) for p in project.pieces.values() if LOOK_AT(p.id) and not p.archived and not project.is_test(p) and not (p.kind == "Folder" and p.path and not p.path.startswith(("Code/", "Tools/")))), key=lambda r: ("" if r[0] == "never" else r[0], r[1].id))
    print("NOBODY LOOKED AT THESE FOR THE LONGEST TIME\n" + ("\n".join(f"  {when:<12}{p.id}  {p.title}" for when, p in rows[:25]) or "  There are no docs, rules or lessons yet.") + (f"\n  and {len(rows) - 25} more" if len(rows) > 25 else ""))
    print('\nCompare each one with the real thing. Still right? Say: right <ID> "<what you saw>"')
    return 0


def run(root, words):
    project = Project(root)
    if words[0] == "back":
        return back(root, words[1:])
    if words[0] == "save":
        return save(root)
    if words[0] == "right":
        from tool_new import number as give_numbers
        if any(b"-new  " in project.bytes(f) for f in project.files if f.startswith(("Code/", "Docs/", "Tools/"))):      # without a number, a new block still counts as a part of the one above it. Then the answer would be for something else
            give_numbers(root)
            project = Project(root)
        return right(project, words[1] if len(words) > 1 else "", " ".join(" ".join(words[2:]).split()))
    if words[1:] == ["all"]:
        return oldest(project)
    if words[1:]:
        from tool_follow import run as follow_one
        return follow_one(root, words[1:])
    if not last(project)[2]:
        print("Nothing was saved yet, so there is nothing to compare with. First: save")
        return 1
    ours, theirs, shut, heard = [], [], [], set()
    for id, what, linked, title, place in differences(project):
        left = lost(project, id) if "moved" in what else ""
        left, heard = "" if left in heard else left, heard | {left}      # several blocks can leave the same behind
        if what == "gone" and place.startswith(("Code/", "Tools/")):      # nothing else leads there now
            about = [i for i in dict.fromkeys(last(project)[2][id][2].split()) if i in project.pieces and re.match("Rule|Lesson" + "|File|Block" * place.startswith("Tools/"), i)]
            left = ". It was about: " + ", ".join(f"{i}  {project.pieces[i].title}" for i in about) if about else ""
        row = f"  {id}  {title}: {what}" + (left if left or "moved" in what else "" if linked or what == "new" or id == LIKES else ". Nothing is linked to it")
        why = project.protected(project.pieces[id]) if id in project.pieces and what != "moved" else None
        if why:
            yes = next((agreed_now(project)[i] for i in [id] + [w.id for w in project.way(project.pieces[id])] if i in agreed_now(project)), None)
            row += f"\n      Protected: {why}" + (f"\n      The owner agreed: {yes}  {project.pieces[yes].title}" if yes else "")
        (shut if why else ours if id == "Folder-001" else theirs).append(row)
    if shut:
        print("PROTECTED, BUT CHANGED. Did the owner agree?\n" + "\n".join(shut) + "\n")
    if ours:
        print("THE FRONT OF THE PROJECT CHANGED. Does it still tell the whole?\n" + "\n".join(ours) + "\n")
    if theirs:
        print("CHANGED SINCE THE LAST SAVE\n" + "\n".join(theirs) + "\n")
    old = doubts(project)
    if old:
        print("CHECK THESE, because something that they are linked to changed\n" + show_doubts(project, old) + "\n")
    from tool_follow import tests_of
    from tool_test import command
    again = [i for i in dict.fromkeys(project.page(project.pieces[i]).id if i.startswith("Block-") else i for i in what_changed(project) if i in project.pieces) if tests_of(project, [i])] if command(project) else []
    if again:
        print(f"ITS TESTS\n  test {' '.join(again[:12])}\n")
    for title, rows in look_once(project):
        print(title + "\n" + "\n".join(rows) + "\n")
    for p, users in counted_on(project):
        print(f"WHAT OTHERS COUNT ON CHANGED: {p.id}  {p.title}. These use it:\n" + "\n".join(f"  {u}  {project.pieces[u].title}" for u in users) + "\n")
    asks = old_loads(project)
    if asks:
        print("THIS WILL NOT WORK ANYMORE, because a file is somewhere else now\n" + "\n".join("  " + l for l in asks[:20]) + "\n")
    left = old_names(project)
    if left:
        print("THE OLD NAME IS STILL USED HERE, or something that is over. Is it still true?\n" + "\n".join("  " + l for l in left[:20]) + (f"\n  and {len(left) - 20} more" if len(left) > 20 else "") + "\n")
    print(f"{len(shut + ours + theirs)} changed." if shut or ours or theirs else "Nothing changed since the last save. What is linked to one thing: follow <ID>")
