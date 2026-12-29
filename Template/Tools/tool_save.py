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
        if p.path.startswith("Code/") and p.kind in ("File", "Block") and p.text:
            lines, long = p.text.split("\n"), p.path.endswith(".py") and re.search(r"\"\"\"|'''", project._text(p.path) or "")
            out[p.id] = mark("\n".join(l.rstrip() for l in lines if l.strip() and (long or not re.match(r"\s*(//|#(?!\w)|/\*|\*|<!--|--- )", l))).encode())
    return out


def rows_of(project, name):
    """The short lines of the list, like: Old, Doc-015, Block-012, 8."""
    return [r[1:] for r in (l.rstrip("\r").split("\t") for l in (project._text(LIST) or "").split("\n")[1:]) if r[0] == name and len(r) < 6 and r[0] in ("Seal", "Code", "Old", "True", "Same", "In")]


def plain(text):
    """A text without the titles of its pointers: a better title somewhere else is not a change here."""
    return re.sub(r"\s+", " ", POINTER.sub(r"\1", text.split("\n", 1)[-1])).strip()


def meaning(project):
    """A code for everything that other places can depend on: the code of the app, the rules, the lessons and the pages."""
    out = code_marks(project)
    out.update((p.id, mark(plain(p.text).encode())) for p in project.pieces.values() if p.kind in ("Rule", "Lesson", "Doc") and not p.archived)
    out.update((i, mark("\n".join(names).encode())) for i, names in holding(project).items())
    return out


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
    """The code, rules, lessons and pages that mean something else than in the last version."""
    then = dict(r[:2] for r in rows_of(project, "Code"))
    return [i for i, c in meaning(project).items() if i in then and then[i] != c]


def follow_back(project, id):
    """What points to this directly, and says or does something because of it."""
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
        code = p.path.startswith("Code/") and p.path != "Code" and piece.kind == "Rule"      # code follows a rule
        text = (home.kind in ("Doc", "Rule", "Lesson", "Skill", "Flow", "Plan") and not (home.kind == "Plan" and is_idea(home)))
        if not p.archived and not project.is_test(p) and home.id != project.page(piece).id and (code or text):
            out.append(i)
    if piece.kind == "Rule" and not out:      # it counts for a whole folder, and nothing else names it. Then the folder is where to look
        out = [i for i in project.used_by.get(id, []) if project.pieces[i].kind == "Folder"]
    return out


def words_of(text):
    return re.findall(r"\w+", text.split("\n", 1)[-1].lower())


def same_words(project, before, place):
    """Did only a comma or a space change? Then nobody corrected anything. We only know that when we kept the old text."""
    piece = project.pieces.get(place)
    page = project.page(piece) if piece else None
    old = json.loads(before[page.id][4]) if page and page.id in before and before[page.id][4] else ""
    if piece and piece.kind == "Block":
        found = re.search(rf"(?ms)^#+ {piece.id}  .*?(?=^#+ (?:Block|Doc)-|\Z)", old)
        old = found.group(0) if found else ""
    return bool(old) and words_of(old) == words_of(piece.text)


def same_sentence(project, before, place, why):
    """Does the sentence that tells about the change still stand there as it was? Then somebody changed the page, but not that."""
    piece = project.pieces.get(place)
    page = project.page(piece) if piece else None
    old = json.loads(before[page.id][4]) if page and page.id in before and before[page.id][4] else ""
    if old and piece.kind == "Block":
        found = re.search(rf"(?ms)^#+ {piece.id}  .*?(?=^#+ (?:Block|Doc)-|\Z)", old)
        old = found.group(0) if found else ""
    said = sentence(project, place, why) if old else ""
    return bool(said) and said == sentence(project, place, why, old)


def doubts(project):
    """What we know and nobody looked at after something under it changed: {place: (what changed, since which version)}."""
    number, before, here = last(project)[0], last(project)[2], now(project)
    then, code = dict(r[:2] for r in rows_of(project, "Code")), meaning(project)
    same = {(r[0], r[1]) for r in rows_of(project, "Same") if len(r) > 1}      # somebody said: other words, and it means the same
    looked = {tuple(r[:3]) for r in rows_of(project, "True")}
    changed = [i for i in code if i in then and then[i] != code[i] and (i, code[i]) not in same]
    found = [(r[0], r[1], int(r[2])) for r in rows_of(project, "Old") if r[0] in here] + [(p, i, number + 1) for i in changed for p in follow_back(project, i)] + [(i, i, number + 1) for i in changed if i.startswith("Folder-")]
    out = {}
    for place, why, since in [f for f in found if (f[1], code.get(f[1])) not in same]:
        corrected = place in here and (place not in before or before[place][0] != here[place][0] and not same_words(project, before, place) and not (place in before and same_sentence(project, before, place, why)))      # or it was only written now
        if place in here and not corrected and (place, why, code.get(why, "-")) not in looked:
            out.setdefault(place, (why, since))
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


def show_doubts(project, old):
    """The list to look at, sorted by what changed. One answer can be enough."""
    out, whys = [], dict.fromkeys(w for w, _ in old.values())
    was, now_in = {r[0]: r[1].split("|") if r[1] else [] for r in rows_of(project, "In") if len(r) > 1}, holding(project)
    for why in [w for w in whys if old.get(w, ("",))[0] == w]:      # a folder with something else in it than before
        p, before, here = project.pieces[why], was.get(why), now_in.get(why, [])
        more = [f"new in it: {', '.join(x for x in here if x not in before)}"] * bool(before is not None and set(here) - set(before)) + [f"gone: {', '.join(x for x in before if x not in here)}"] * bool(before and set(before) - set(here))
        out.append(f"  {why}  {p.title}   ({p.path}{'; ' + '; '.join(more) if more else ''})\n      \"{first_words(p)}\"\n      Do its title and this sentence still say what it is for? Or does the new thing belong somewhere else?")
    for why in whys:
        if not [p for p, (w, _) in old.items() if w == why and p != why]:
            continue
        out.append(f"  {why}  {project.pieces[why].title if why in project.pieces else ''}  changed. This depends on it:")
        for place in [p for p, (w, _) in old.items() if w == why and p != why]:
            said = sentence(project, place, why)
            out.append(f"      {place}  {project.pieces[place].title}" + (f'   "{said}"' if said else ""))
    return "\n".join(out) + "\nNot right anymore? Correct it.\nStill right? Say: right <ID> \"<what you saw>\"\nDid you only change the words of the first one, and not what it means? Say for that one: right <ID> \"only other words\""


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
    extra = [("Seal", project.seal())] + [("Code", i, c) for i, c in sorted(meaning(project).items())] + [("In", i, was[i] if old.get(i, ("",))[0] == i and i in was else "|".join(names)) for i, names in sorted(holding(project).items())] + [("Old", i, why, str(v)) for i, (why, v) in sorted(old.items())]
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
                else "changed (only other words? then say nothing)" if old[4] and (old[3], plain(json.loads(old[4]))) != (p.title, plain(p.text)) else "" if places[:1] == then[:1] else "counts now" if not then else "found somewhere else now" if p.kind != "Rule" else "counts for something else now" if places[:1] != then[:1] else "")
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
    if not piece or piece.kind not in ("File", "Folder") or id not in before:
        return ""
    parts = before[id][1].split("/")[:-1]
    old = [p for n in range(1, len(parts) + 1) for p in project.pieces.values() if p.kind == "Folder" and p.path == "/".join(parts[:n])]
    new = {i for p in project.way(piece) + [piece] for i, *_ in p.pointers}
    gone = [i for p in old if p not in project.way(piece) for i, *_ in p.pointers if re.match("Rule|Lesson", i) and i in project.pieces and i not in new]
    return ". Its old folder also said this, and here nothing says it now. Is it still needed? Then add it: " + ", ".join(f"{i}  {project.pieces[i].title}" for i in dict.fromkeys(gone)) if gone else ""


def last_files(project):
    """The locations of all files in the last version."""
    try:
        with open(os.path.join(project.root, SAVES, f"Version-{last(project)[0]:03}.txt"), encoding="utf-8") as f:
            return {l.split("\t", 1)[1] for l in f.read().split("\n") if "\t" in l}
    except (OSError, ValueError, TypeError):
        return set()


def old_loads(project):
    """After a move: files of the app that still ask for the old location. Tests do not always see that."""
    was, out = last_files(project), []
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


def asked(text):
    """A plan without how far it is, and without when it comes."""
    return re.sub(r"\s+", " ", re.sub(r"(?m)(?:Busy since|Not seen yet:|Seen:|^When:).*$", "", POINTER.sub(r"\1", text.split("\n", 1)[-1]))).strip()


def decided(project, changed):
    """What was decided before and is different now. The owner does not have to say yes again, but has to hear it."""
    then = last(project)[2]
    ids = [(id, what) for id, what, *_ in changed if (re.match(r"Rule-|Doc-001$", id) or id in project.pieces and project.protected(project.pieces[id])) and what in ("changed", "gone", "archived", "changed and moved")]
    for id, what, *_ in changed:
        piece = project.pieces.get(id)
        if piece and piece.kind == "Plan" and what.startswith("changed") and id in then and then[id][4]:      # only what was agreed. How far it is, may always change
            old = json.loads(then[id][4])
            was = re.search(rf"(?m)^{APPROVED}:[ ]*(.*)$", old)
            if was and said_yes(was.group(1)) and asked(old) != asked(piece.text.strip()):
                ids.append((id, what))
    return [f"  {i}  {project.pieces[i].title if i in project.pieces else then[i][3]}: {what}" for i, what in dict(ids).items() if i not in project.pieces or i not in then or not then[i][4] or project.pieces[i].archived or plain(json.loads(then[i][4])) != plain(project.pieces[i].text.strip())]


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
            out.setdefault(re.search(ID, line)[0], f"{day.day} {day:%B}: {line.strip()}")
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
    for id, what, _, title, _ in differences(project):
        piece = project.pieces.get(id)
        around = {id} | ({w.id for w in project.way(piece)} | {project.page(piece).id} if piece else set())
        if piece and what not in ("moved", "new") and project.protected(piece) and known(piece) and not around & set(said):
            return f"{id}  {title} is protected: {project.protected(piece)}\nDid the owner agree? Then write that in a new history that points to it, with:  Approved: yes, <date>: \"<their words>\". If not, put it back."
    return ""


def why_not_stable(project):
    """What is wrong with this version. A stable one works, and its machinery is right. What nobody checked yet is no reason: you can see it."""
    from tool_check import problems
    from tool_test import command, passed
    out = problems(project)[0]
    if command(project) and any(f.startswith("Code/") and not f.endswith(".md") for f in project.files) and not passed(project):
        out.append("the tests didn't all pass for the code as it is now. Run: test")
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
        if project._text(path) != text:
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
    if told:
        print("\nThe owner agreed to these before, and they are different now. Tell them what changed, in a sentence:\n" + "\n".join(told))
    ids = {id for id, *_ in changed} or set(here)
    about = lambda r: (re.match(r"[A-Z][a-z]+-\d+", r) or [""])[0]      # only what changed, or what is about the whole project. The rest is in check, because nobody reads the same list twice
    look = shorter([r for r in problems(project)[1] if about(r) in ids or not about(r) and not r.startswith("In ")])
    if look:
        print("\nTo look at:\n" + "\n".join("  " + r for r in look[:6]) + (f"\n  and {len(look) - 6} more. See: check" if len(look) > 6 else ""))
    return 1 if wrong else 0


LOOK_AT = lambda id: re.match("Doc|Rule|Lesson|File|Folder", id)      # what somebody compares with the real thing


def right(project, id, words):
    """Somebody looked at it, and it is still right. Their words are kept."""
    old, code, piece = doubts(project), meaning(project), project.pieces.get(id)
    if not piece or len(words.split()) < 2:      # one word is no look
        print('Say what you checked, and what you saw, like: right <ID> "..."\nNobody checked yet: ' + (", ".join(old) or "nothing"))
        return 1
    if re.match(r"(?i)(only|just)\b", words) and id not in old:
        if id not in code:
            print("That is only for a rule, a lesson, a doc or code that you changed.")
            return 1
        write(project.root, LIST, f"Same\t{id}\t{code[id]}\t{words}\n", "a")
        print(f"Good. What is linked to {id} is still right, because it means the same.")
        return 0
    if id in old:
        write(project.root, LIST, "".join(f"True\t{id}\t{w}\t{code.get(w, '-')}\n" for w in {old[id][0]} | {c for c in code if id in follow_back(project, c)}), "a")
        if old[id][0] == id:      # from here on, this is what was in the folder
            write(project.root, LIST, f"In\t{id}\t{'|'.join(holding(project).get(id, []))}\n", "a")
    write(project.root, SEEN, f"{id}\t{datetime.date.today().isoformat()}\t{words}\n", "a")
    left = doubts(Project(project.root))
    print(f"Good, {id}  {piece.title} is noted. " + (f"Nobody checked yet: {', '.join(left)}" if left else "Everything that is linked to a change was checked."))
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
        return right(project, words[1] if len(words) > 1 else "", " ".join(" ".join(words[2:]).split()))
    if words[1:] == ["all"]:
        return oldest(project)
    if words[1:]:
        from tool_follow import run as follow_one
        return follow_one(root, words[1:])
    if not last(project)[2]:
        print("Nothing was saved yet, so there is nothing to compare with. First: save")
        return 1
    ours, theirs, shut = [], [], []
    for id, what, linked, title, place in differences(project):
        row = f"  {id}  {title}\n      {what}" + (f". Linked to: {', '.join(linked[:12])}" + (f", and {len(linked) - 12} more: follow {id}" if len(linked) > 12 else "") if linked else lost(project, id) if what == "moved" else "" if what == "new" else ". Nothing is linked to it")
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
    for p, users in counted_on(project):
        print(f"WHAT OTHERS COUNT ON CHANGED: {p.id}  {p.title}. These use it:\n" + "\n".join(f"  {u}  {project.pieces[u].title}" for u in users) + "\n")
    asks = old_loads(project)
    if asks:
        print("THIS WILL NOT WORK ANYMORE, because a file is somewhere else now\n" + "\n".join("  " + l for l in asks[:20]) + "\n")
    left = old_names(project)
    if left:
        print("THE OLD NAME IS STILL USED HERE, or something that is over. Is it still true?\n" + "\n".join("  " + l for l in left[:20]) + (f"\n  and {len(left) - 20} more" if len(left) > 20 else "") + "\n")
    print(f"{len(shut + ours + theirs)} changed." if shut or ours or theirs else "Nothing changed since the last save. What is linked to one thing: follow <ID>")
