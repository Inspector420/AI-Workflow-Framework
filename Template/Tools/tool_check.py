# Check: the machinery. Does every ID exist, does every pointer lead to the right thing, and is there no password?
# It can't tell if something is true. Somebody has to look at the real thing for that.
import datetime, json, os, re
from read_project import APPROVED, ABOUT, ASKED, CODE, DOOR, FINE_TO_NAME, HEADER, ID, LOOKED, PURPOSE, REMARK, Project, approval, file_name, is_empty, line_of, page_of, said_yes, steps

WORD = r"['\"][A-ZÀ-Þ][a-zà-ÿ]+['\"]"      # one normal word, like the text on a button: password: "Wachtwoord"
KEY = r"(?:password|passwd|passphrase|passcode|pwd|secret|token|(?:api|secret|access|private|encryption|signing)[_-]?key)"
SECRET = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY|\b(?:ghp|gho|ghs|ghu|github_pat|glpat|npm|sk|pk|rk|whsec|xox[abprs]|syt|mct|mat|mar)[-_][A-Za-z0-9_-]{16,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[A-Za-z0-9_-]{30,}"
                    r"|\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}|\b[a-z][a-z0-9+]{2,}://[^\s:/@'\"`<>${}]+:[^\s/@'\"`<>${}]{6,}@"
                    rf"|(?i:{KEY}['\"]?\s*[:=]\s*(?!(?-i:{WORD}))['\"][^'\"\s]{{6,}}['\"])"
                    r"|(?i:\b[a-z0-9_]*_(?:pass|pw)['\"]?\s*[:=]\s*['\"][^'\"\s]{6,}['\"])"      # DB_PASS
                    r"|(?i:\b[a-z0-9_]+_key['\"]?\s*[:=]\s*['\"](?=[^'\"\s]*[0-9])(?=[^'\"\s]*[a-z])[a-z0-9+/=_.-]{16,}['\"])")      # OPENAI_KEY, when it looks like one
BARE = re.compile(rf"(?i)(?:{KEY}|\b[a-z0-9_]*_(?:pass|pw))\s*[:=]\s*[^\s'\"$<{{(\[]{{6,}}\s*$")      # in a file of settings, no quotes are needed
SAID = re.compile(rf"(?i)\b{KEY}\b\W{{0,3}}(?:[:=]|\bis\b)\W{{0,3}}(?=[^\s]*[0-9])(?=[^\s]*[A-Za-z])[A-Za-z0-9!@#$%^&*_+.-]{{8,}}[`'\"*.]*\s*$")      # in a page somebody just writes it down
SETTINGS = (".env", ".yml", ".yaml", ".ini", ".cfg", ".conf", ".toml", ".properties")
FAKE = "not a real key"      # write this on the line of a made-up key in a test
PATH = re.compile(r"(?<![\w/])(?:Code|Docs|Memory|Tools)/[\w-]+[\w./-]*")
HOME = {"Code", "Docs", "Memory", "Tools", "Skills", "Flows", "Archive"}
WHY = ("Rule", "Lesson", "History")      # a rule points to its lesson, a lesson to its history
LONG, LINES, NO_BLOCKS, MANY, DAYS = 1000, 600, 250, 10, 30      # words, lines of code, lines before blocks help, rules at one folder, days that an issue waits


def secrets(project, paths=None):
    """Lines that look like a password or a key, in the project or in these files."""
    out = []
    for path in project.files + project.hidden if paths is None else paths:
        settings = path in project.hidden or os.path.basename(path).startswith(".") or path.endswith(SETTINGS)
        for n, line in enumerate((project._text(path) or "").split("\n"), 1):
            if (SECRET.search(line) or settings and BARE.search(line) or path.endswith((".md", ".txt")) and SAID.search(line) and not re.search(rf"(?i){ID}", line)) and FAKE not in line:
                out.append(f"{path}, line {n} looks like a password or a key. A real one may only be in a file .env. Is it made up? Then write on that line: {FAKE}")
    return out


def how_exists(project, way):
    """Does this skill or flow exist? In the template and the core the name of the file is the ID."""
    name = re.sub(r"\.md$", "", way.split("  ")[0].strip(" `"))
    return re.fullmatch(ID, name) and name in project.pieces or name + ".md" in project.stock or name.startswith("Project/") and os.path.exists(os.path.join(project.root, name[8:] + ".md"))


def problems(project):
    """What is broken, and what to look at."""
    from tool_save import asked, dropped, last, old_loads
    from tool_stamp import code as code_of, stamp
    from tool_test import HOME as TESTS, missing
    fix, know, pieces, before = [], [], project.pieces, last(project)[2]
    fix += [f"{id} is used twice: {a or DOOR} and {b}" for id, a, b in project.twins]
    fix += [f"{p} has no ID in its first line" for p in project.nameless if p.startswith(("Docs/", "Memory/", "Skills/", "Flows/")) or os.path.basename(p) == ABOUT]
    rest = [p for p in project.nameless if p.startswith(("Code/", "Tools/")) and os.path.basename(p) != ABOUT]
    if rest:
        know.append(f"{len(rest)} file{'s have' if len(rest) > 1 else ' has'} no ID yet: {', '.join(rest[:4])}{' ...' if len(rest) > 4 else ''}. Give one to what you work on")
    if is_empty(project) and any(p.kind == "File" and p.path.startswith("Code/") for p in pieces.values()):
        know.append(f"Project/{DOOR} still says that this project is empty. Write there what it is")
    fix += [f"{f} stands in a folder that goes online as it is, so everybody could read it. Move what it says to the folder above" for f in project.files if project.goes_online(f) and os.path.basename(f) == ABOUT]
    for name in sorted({f.split("/")[0] for f in project.files if "/" in f and f.endswith(CODE)} - HOME):
        know.append(f"{name} has code, and it stands beside Code. The commands only look in Code and Tools")
    fix += [f"{path}, line {n}: there is code before the first block" for path, n in project.loose if any(p.kind == "Block" and p.path == path for p in pieces.values())]
    for p in pieces.values():
        if p.archived:
            continue
        name = f"{p.id} ({p.title})"
        for (line, file), ids in project.lines(p).items():
            fix += [f"{p.id} ({file}, line {line}) names {i} twice on one line" for i in dict.fromkeys(i for i in ids if ids.count(i) > 1)]
        for id, title, line, file in p.pointers:
            where = f"{p.id} ({file}, line {line})"
            if id not in pieces:
                fix.append(f"{where} points to {id}, which does not exist")
            elif pieces[id].archived and not file.startswith("Archive/") and p.kind not in WHY and pieces[id].kind not in FINE_TO_NAME:      # the reason behind a rule can be over
                fix.append(f"{where} points to {id}, which has ended")
            elif title and title != pieces[id].title:
                fix.append(f"{where} uses an old title for {id}. It should be: {pieces[id].title}")
        header = project.header(p)
        gone = [w for w in HEADER if not any(re.match(rf"^\W*(?:rem\b\W*)?{w}:", l, re.I) for l in header)] if header is not None else []
        if gone:
            fix.append(f"{name} doesn't say at the top: {', '.join(gone)}")
        if header is not None and project.users(p.id) and not any(re.match(r"^\W*(?:rem\b\W*)?Others count on:\s*\w", l) for l in header):
            know.append(f"{name} is used by other files, and doesn't say what they can count on. Write it behind: Others count on:")
        if p.kind in WHY and not any(not pieces[u].archived for u in project.used_by.get(p.id, [])):
            fix.append(f"Nothing points to {name}, so nobody will find it. Which location needs it?")
        if p.kind in ("Rule", "Lesson", "History", "Doc", "Plan", "Issue", "Idea", "Skill", "Flow") and os.path.basename(p.path) != file_name(p) + ".md":
            fix.append(f"{p.path} should be called {file_name(p)}.md")
        if p.kind in ("Doc", "Plan", "Rule", "Lesson"):
            know += [f"{p.id} names a file ({m}). With its ID, it is still found after a move" for m in PATH.findall(p.text) if os.path.isfile(os.path.join(project.root, m.rstrip("./")))]
        if p.kind in ("Skill", "Flow") and not p.archived and not project.met(p) and not any(not pieces[u].archived for u in project.used_by.get(p.id, [])):
            know.append(f"{name}: nothing points to it, so nobody finds it when they need it. Name it where its job begins, with the moment behind it, like: (if you upload), or in Project/README.md when it begins with what the owner wants")
        elif p.kind in ("Rule", "Lesson", "Skill", "Flow") and not p.archived and project.used_by.get(p.id) and not project.met(p):
            know.append(f"{name}: only a plan, an idea or a test names it, so nobody meets it in the work")
        if p.kind in ("Rule", "Lesson", "Skill", "Flow") and len(p.text.split()) > LONG:
            know.append(f"{name} has {len(p.text.split())} words. Can it be shorter, or split?")
        if p.kind == "Folder" and len([1 for i, *_ in p.pointers if re.search("Rule|Lesson", i)]) > MANY:
            know.append(f"{name} points to more than {MANY} rules and lessons. Can some move down, or be joined?")
        if p.kind == "File" and p.text and not p.path.endswith((".md", ".txt", ".html")):
            code = 0 if PURPOSE.search(p.text) else sum(1 for l in (project._text(p.path) or "").split("\n") if l.strip() and not REMARK.match(l))
            if code > LINES:
                know.append(f"{name} has {code} lines of code. Is it more than one thing?")
            elif code > NO_BLOCKS and not any(b.kind == "Block" and b.path == p.path for b in pieces.values()):
                know.append(f"{name} has {code} lines of code and no blocks")
        if p.kind in ("Folder", "File") and re.fullmatch(r"Code/[^/]+", p.path) and not any(project.page(pieces[i]).kind == "Doc" for i in [p.id] + project.used_by.get(p.id, []) + [u for q in pieces.values() if project.holds(p, q) for u in project.used_by.get(q.id, [])]):
            know.append(f"{name}: no doc tells how this part works")
        if p.kind in ("Skill", "Flow") and not (re.search(r"\*\*Begins with\*\* *[^\w(\n]*\w", p.text) and re.search(r"\*\*Leaves behind\*\* *\w", p.text)):
            know.append(f"{name} doesn't say what it begins with and what it leaves behind, so it can't be used together with the others")
        if p.kind == "Folder":
            how = line_of(p, "How")
            if how and how != "none" and not how_exists(project, how):
                fix.append(f"{page_of(p.path)} says How: {how}, and that is not there")
            if p.path.split("/")[0] in ("Code", "Tools") or p.path == "Docs":
                fix += [f"{page_of(p.path)} doesn't say: {a}. Every folder says it, also when there is nothing" for a in ASKED if project.section(p, a) is None]
            if p.path == "" and not is_empty(project):
                know += [f"{DOOR} doesn't say: {a}. What counts everywhere stands there, and none is also an answer" for a in ASKED if project.section(p, a) is None]
        ended, agreed = line_of(p, "Ended"), line_of(p, APPROVED)
        if ended is not None:
            fix.append(f"{name} says that it ended, and it isn't in Archive. Is it over? Use: end. Is it open again? Then take out its line \"Ended:\"")
        old = json.loads(before[p.id][4]) if p.id in before and before[p.id][4] else ""
        if p.kind == "Plan" and old and not approval(p) and f": {agreed}" in re.sub(r":\s+", ": ", old) and dropped(project, old, p.text):
            know.append(f"{name} changed after the owner said yes. Is it still what they want? Tell them what changed")
        if p.kind == "History" and old and asked(project, old) != asked(project, p.text.strip()):
            know.append(f"{name} changed. History tells what happened, so write something new beside it instead")
        if p.kind == "Plan" and not p.archived and agreed and not said_yes(agreed) and re.search(r"\d|\"", agreed) and not re.search(r"(?i)\b(no|not|declined|refused|later|wait\w*|maybe)\b", agreed):
            know.append(f"{name} says behind Approved: {agreed}. That is not read as a yes. Did the owner agree? Then write: yes, <date>: \"<their words>\"")
        if p.kind == "Plan" and not p.archived and re.search(r"(?m)^\W*Steps\b[^\n]*\n+[ ]*\S.*\w", p.text) and not steps(p):
            know.append(f"{name} has steps that can't be read. Write them as: 1. What works then")
        if p.kind == "Issue":
            since = re.fullmatch(r"(\d{4})-(\d\d)-(\d\d)", line_of(p, "Since") or "")
            if since and (datetime.date.today() - datetime.date(*map(int, since.groups()))).days > DAYS and not line_of(p, "When"):
                know.append(f"{name} is open for more than {DAYS} days. Ask the owner: now, later, or never?")
    soon = [pieces[i] for i in project.roadmap()["Now"] + project.roadmap()["Next"]]
    places = {p.id: [i for i, *_ in p.pointers if i in pieces and pieces[i].kind in ("Folder", "File", "Block")] for p in soon}
    for n, p in enumerate(soon):
        if p.kind == "Plan" and approval(p):
            know.append(f"{p.id} ({p.title}) comes now or next, but: {approval(p)}")
        for q in soon[n + 1:]:
            both = [a for a in places[p.id] for b in places[q.id] if project.holds(pieces[a], pieces[b]) or project.holds(pieces[b], pieces[a])]
            if both:
                know.append(f"{p.id} ({p.title}) and {q.id} ({q.title}) both change {both[0]}. Do they fit together?")
    for path in project.files + project.hidden:
        if not path.startswith("Archive/") and re.search(r"(?m)^\W*(File|Block|Folder)-new  ", project._text(path) or ""):
            fix.append(f"{path} still needs a number for its ID. \"save\" gives it")
    fix += secrets(project) + [f"{l}, and that file is somewhere else now" for l in old_loads(project)]
    know += [f"{l}, and that file was there in an older version" for l in old_loads(project, True) if l not in old_loads(project)]
    if missing(project):
        know.append(f"Nothing tells how to run the tests. Write it in {TESTS}, behind \"All tests:\"")
    unseen = [p.path or DOOR for p in pieces.values() if p.kind in ("Folder", "File") and not p.archived and LOOKED in p.text]
    if unseen:
        know.append(f"In {len(unseen)} location{'s' * (len(unseen) > 1)} it says \"{LOOKED}\": {', '.join(unseen[:4])}{' ...' if len(unseen) > 4 else ''}. Are you there anyway? Then look, and write what counts, or: none")
    main = os.path.join(project.root, "..")
    for path, text in list(project.stock.items()) + [("Project/" + DOOR, project.readme)]:
        for way in re.findall(r"`((?:\.\./)*[\w./-]+\.md)`", text):
            if way != ABOUT and not any(os.path.exists(os.path.normpath(os.path.join(main, start, way))) for start in (os.path.dirname(path), "")):
                fix.append(f"{path} leads to {way}, and that is not there")
    if project.stock and stamp(project)[1] != code_of(project):
        fix.append(f"The core, the template or AGENTS.md isn't the same anymore as version {stamp(project)[0]}. Nobody changes them inside a project. Put it back from the zip of the framework. Did the owner want something different? Then it is a line in Preferences.md, or a skill or flow of the project")
    return fix, know


def shorter(rows):
    """Of the same remark about many things, only the first, and how many more there are. Else nobody reads them."""
    groups = {}
    for r in rows:
        groups.setdefault(re.sub(r"\([^)]*\)|\S*\d\S*|\S*-\d+", "", r), []).append(r)
    return [r + (f"\n      and {len(g) - n - 1} more like this. All of them: check all" if n == 0 and len(g) > 2 else "") for g in groups.values() for n, r in enumerate(g[:1] if len(g) > 2 else g)]


def run(root, words):
    fix, know = problems(Project(root))
    know = know if words == ["all"] else shorter(know)
    for title, rows in (("TO REPAIR", fix), ("TO LOOK AT", know)):
        if rows:
            print(title + "\n" + "\n".join("  " + r for r in rows) + "\n")
    print(f"{len(fix)} to repair." if fix else "The machinery is right. If everything is true, only somebody who looks can tell.")
    return 1 if fix else 0
