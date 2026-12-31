# Read the project: all files, for the other tools. This one changes nothing.
import hashlib, itertools, os, re

APPROVED = "(?:Approved|Agreed with the owner)"      # older projects say it with the second one
KINDS = "Rule|Lesson|History|Role|Skill|Flow|Folder|File|Block|Doc|Plan|Idea|Issue|Version|Handoff"      # a Handoff is only in the archive of older projects
ID = rf"(?:{KINDS})-\d{{3,}}"
ABOUT, DOOR, LIKES = "_ABOUT.md", "README.md", "Preferences.md"      # the page of a folder, the page of the whole project, and what the owner likes. With a _ it stands first, and stays off a website
ASKED = ("Rules", "Lessons", "History")      # what every folder and every file has to answer
LOOKED = "nobody looked yet"      # a tool writes this. Only somebody who looked changes it in "none"
SKIP = {".git", "node_modules", ".saves", "__pycache__", "dist", ".next", ".nuxt", ".svelte-kit", ".astro", ".output", ".vercel", ".turbo", ".cache", ".parcel-cache", "coverage", ".nyc_output",
        ".venv", "venv", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode", ".DS_Store"}      # made by programs, so nobody reads or explains them
MADE = re.compile(r"(?m)^Made by a program:[ ]*(.+)$")      # a folder can name more of them on its page
ONLINE = re.compile(r"(?m)^Goes online as it is:[ ]*(.+)$")      # a folder names them on its page. No notes of ours belong in there
KEYS = re.compile(r"(?!(?:example|sample|template)\.env$).*\.env(?:\.(?:local|dev\w*|prod\w*|staging|test))?|\.env\.(?!example$|sample$|template$)[\w.-]+|.*\.log", re.I)      # the only files that may hold a real key, and logs, because a program can write a key in them. No tool reads or keeps them
TALK = (DOOR,)
SEEN = ".saves/seen.txt"                      # when somebody looked at something, and what they saw
LETTERS = 2.5                                 # about so many letters are one token, for the newest models. For older ones it is more, so this is careful
DOWNLOADS = "downloads"                       # downloaded programs, in the folder of a tool
LIST = ".saves/last-save.txt"                # everything as it was at the last save
RESULTS = ".saves/test-results.txt"          # what was tested, where, and for which app
VISION, ROADMAP, CONTENTS = "Docs/Vision.md", "Docs/Roadmap.md", "Docs/How-it-works/All-parts.md"      # these have fixed names
MADE_BY_US = (ROADMAP, CONTENTS)      # the tools write these from the plans and the docs, so nobody keeps them right by hand
DRAWERS = ("Memory", "Skills", "Flows")      # the folders in here need no page of their own
KNOWN = ("Docs", "Memory", "Tools", "Archive", "Skills", "Flows", "Docs/Issues", "Docs/Ideas", "Docs/Plans", "Docs/How-it-works")      # the template tells what these are, so they only have a page when there is more to say
FINE_TO_NAME = ("Plan", "Idea", "Issue", "History")      # these may be over, and something can still say where it came from. A rule or a doc that is over would lead somebody wrong
STOCK = ("Core", "Template")      # the two levels under the project. They stand beside it
PURPOSE = re.compile(r"(?m)^\W*Big on purpose:[ ]*(\S.*?)\W*$")      # somebody looked at this file already, and it is fine that it is long
REMARK = re.compile(r"\s*(#|//|/\*|\*|--|<!--|;|%|::|@?rem\b)", re.I)
LOADS = re.compile(r"""["'`]([^"'`\n]{1,200})["'`]|^\s*(?:from|import)\s+([\w.]+)""", re.M)      # another file, in quotes or as an import
SHARES = re.compile(r"^(?:const|let|var|class|(?:async )?function\*?) +([A-Za-z_$][\w$]{2,})", re.M)      # in a page, every script sees the names that others make at the start of a line
HEADER = ("Rules", "Lessons", "History")      # every file of code has these lines, also when there is nothing to point to
ENDS = ("", ".js", ".mjs", ".cjs", ".ts", ".jsx", ".tsx", ".py", "/index.js", "/index.ts")
END = r"[\s*/>-]*"      # the end of a comment is not part of a title, but a question mark is
AFTER = r"""(?=$|  |\s*\(|[.,;:!?)\]"'|]|\s*(?:-->|\*/|\|))"""      # what can stand behind a title: so a pointer can be in the middle of a sentence too
NEXT = rf"[\s,;.]+(?:(?:and|or) )?{ID}(?![\w-])"      # more than one pointer can stand on a line
POINTER = re.compile(rf"(?<![\w-])({ID})(?![\w-])(?:  +(\S.*?)(?=  |\s*\((?:if|in) |\s*$|{NEXT}))?")


def said_yes(words):
    """Is this a yes? It begins with yes, and a date may stand before it. A date alone is none, because "27 December: no" has one too."""
    day = r"(?:mon|tues?|wed(?:nes)?|thurs?|fri|sat(?:ur)?|sun)(?:day)?|jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|\d+(?:st|nd|rd|th)?|on|at|utc"
    return bool(re.match(rf"(?i)(?:\W|\d+t(?=\d)|(?:{day})(?![a-z]))*yes\b(?!\s*(?:\?|or no\b))", words or "")) and not re.search(r"<date>|<their words>|<name>", words)      # copied, and not filled in


def approval(plan):
    """What is missing in the approval of a plan. Empty when the owner clearly said yes."""
    words = line_of(plan, APPROVED) or ""
    if not said_yes(words):
        return "not approved yet" + (f": {words}" if words and not re.match(r"(?i)not yet\W*$", words) else "")
    ours = re.sub(r"\"[^\"]*\"", "", words)      # what the owner said stands in quotes, and may have any word in it
    return f"part of it is not approved: {words}" if re.search(r"(?i)\bnot\b[^.;,]{0,25}\byet\b", ours) else ""


def steps(plan):
    """The steps of a plan: [(number, what, state, words)]. The state is open, busy, seen, or not seen yet."""
    part = re.search(r"(?ms)^(?:##+ |\*\*)?Steps\b[^\n]*\n(.*?)(?=^## |^[A-Z][^\n]{0,60}:[ ]*$|\n[ ]*\n(?![\s\d]|[-*] )|\Z)", plan.text)
    out, lines = [], part.group(1) if part else ""
    found = re.findall(r"(?ms)^\s*(\d+)[.)][ ]+(.*?)(?=^\s*\d+[.)][ ]|\Z)", lines) or [(n + 1, body) for n, body in enumerate(re.findall(r"(?ms)^[ ]*[-*][ ]+(.*?)(?=^[ ]*[-*][ ]|\Z)", lines))]      # numbers are the form, and a list with dashes is read too
    busy = r"\bBusy(?: since\b|:|(?= \())"
    for n, body in found:
        body = " ".join(body.split())
        for state, sign in (("not seen yet", r"\bNot seen yet:"), ("seen", r"\bSeen:"), ("busy", busy)):
            if re.search(sign, body):
                what, words = re.split(sign, body, maxsplit=1)
                out.append((int(n), re.split(busy, what)[0].strip(" ."), "open" if state == "seen" and not re.search(r"\w", words) else state, words.strip()))      # "Seen:" with nothing behind it says nothing
                break
        else:
            out.append((int(n), body.strip(" ."), "open", ""))
    return [s for s in out if s[1]]      # an empty line of the form is no step


def is_idea(plan):
    """An idea and a plan are the same thing, before and after the yes of the owner. Until then it stands in Ideas."""
    return plan.kind == "Plan" and (plan.path.startswith("Docs/Ideas/") or plan.id.startswith("Idea-")) and bool(approval(plan))


def busy_with(piece):
    """What somebody is making of it: [(step, what, since when)]. A small issue or plan has no steps, only the line that somebody has it: step 0."""
    alone = re.search(r"(?m)^\W*Busy since\W*(.+)", piece.text) if piece.kind in ("Plan", "Issue") and not steps(piece) else None
    return [(0, "", alone.group(1).strip())] if alone else [(n, what, words) for n, what, state, words in steps(piece) if state == "busy"]


def who_is_here(project, ids):
    """Says it when a step is being made in one of these locations."""
    busy = [(p, n, what, words) for p in project.about(ids) if p.kind in ("Plan", "Issue") and not p.archived for n, what, words in busy_with(p)]
    if busy:
        print("SOMEBODY IS BUSY HERE, or stopped halfway\n" + "\n".join(f"  {p.id}  {p.title}{f', step {n}: {what}' if n else ''}. Busy since {words}" for p, n, what, words in busy) + "\n")


def page_of(folder):
    """Where a folder tells about itself. The project itself does that at its door."""
    return f"{folder}/{ABOUT}" if folder else DOOR


def is_empty(project):
    """Is this the template, or a project that did not begin yet?"""
    return project.readme.startswith("# This project is still empty")


def remarks(lines):
    """Which lines are comment? Also every line of a longer one, between /* and */ or between <!-- and -->."""
    out, ends = [], None
    for text in lines:
        bare, inside = text.strip(), ends
        if ends:
            ends = None if ends in text else ends
        elif bare.startswith(("/*", "<!--")):
            close = "*/" if bare[0] == "/" else "-->"
            ends = None if close in bare[2:] else close
        out.append(bool(inside or REMARK.match(text)))
    return out


def filled_by(here, words=False):
    """What the _ABOUT.md of this folder names behind "Made by a program:"."""
    try:
        with open(os.path.join(here, ABOUT), encoding="utf-8") as f:
            named = MADE.search(f.read())
    except (OSError, UnicodeDecodeError):
        return []
    if words:      # a folder with data must never come in by mistake, so there every word counts, also without commas
        return re.split(r"[\s,/`]+", named.group(1)) if named else []
    return [w.strip().strip("`/") for w in re.sub(r"\(.*?\)", "", named.group(1)).split(",")] if named else []      # one name between two commas, so "bundle.js, by build.py" is only about the bundle


def made_by_program(here, folder):
    """Is this a folder that a program fills, like node_modules or a build? Then the tools skip it."""
    if folder in SKIP or os.path.exists(os.path.join(here, folder, "pyvenv.cfg")):
        return True
    if folder in ("build", "out", "target") and any(os.path.exists(os.path.join(here, f)) for f in ("package.json", "pyproject.toml", "Cargo.toml")):
        return True
    return folder in filled_by(here, True)


CODE = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro", ".html", ".css", ".scss", ".less", ".py", ".rb", ".php", ".go", ".rs", ".java", ".kt", ".swift", ".c", ".h", ".cpp", ".cs", ".sh", ".sql", ".yml", ".yaml", ".toml")


def can_say(path):
    """Can this file tell about itself? A picture, a .json or a list of packages can't, so its folder does."""
    return path.endswith(CODE + (".md", ".cmd", ".bat", ".ps1")) and not re.search(r"(?:^|/)(?:pnpm-lock\.yaml|[\w.-]+\.lock)$", path)


def online_folders(here):
    """The folders in here that a website copies as they are, like public/. A note in there would be online too."""
    out = {f for f in ("public", "static") if any(os.path.exists(os.path.join(here, p)) for p in ("package.json", "hugo.toml", "config.toml"))}
    try:
        with open(os.path.join(here, ABOUT), encoding="utf-8") as f:
            named = ONLINE.search(f.read())
    except (OSError, UnicodeDecodeError):
        named = None
    return out | ({w for w in re.split(r"[\s,/]+", named.group(1)) if w} if named else set())


def file_name(piece):
    """The file name for a rule, lesson and so on."""
    if piece.id == "Doc-001":
        return "Vision"
    name = re.sub(r"[^A-Za-z0-9]+", "-", piece.title.replace("'", "")).strip("-")
    return piece.id + "_" + (name if len(name) <= 50 else name[:51].rsplit("-", 1)[0])      # Windows wants short paths


def line_of(piece, name):
    """What is written behind a word at the start of a line, like "Kind:"."""
    match = re.search(rf"(?m)^{name}:[ ]*(.*)$", piece.text)
    return match.group(1).strip() if match else None


class Piece:
    def __init__(self, id, title, path, line, text):
        self.id, self.title, self.path, self.line, self.text = id, title, path, line, text
        self.kind = re.sub(r"-\d+$", "", id).replace("Idea", "Plan")      # older projects gave an idea its own kind of ID. It is the same thing
        self.archived = path.startswith("Archive/") and self.kind != "Folder"
        self.pointers = []      # (id, title or None, line, file)


def kept_files(here, files):
    """The files that belong to the project: not the ones for keys, no logs, nothing that a program fills, and no link that leads nowhere."""
    filled = filled_by(here)
    return sorted(f for f in files if not KEYS.fullmatch(f) and f not in filled and os.path.exists(os.path.join(here, f)))


class Project:
    def __init__(self, root):
        self.root, self.pieces, self.twins, self.nameless, self.loose = root, {}, [], [], []
        self.files, self.folders, self.readme, self.likes = [], [""], "", ""
        self.online = []      # folders that go online as they are
        self.hidden, self.downloads = [], []      # these need no header, but are checked too
        for here, folders, files in os.walk(root):
            folders[:] = sorted(f for f in folders if not made_by_program(here, f) and not (f == "workflow" and os.path.relpath(here, root) == "Archive"))      # an older workflow is only kept, never read
            files = [f for f in kept_files(here, files) if f not in SKIP]
            place = os.path.relpath(here, root).replace(os.sep, "/")
            place = "" if place == "." else place + "/"
            self.online += [place + f + "/" for f in folders if f in online_folders(here)] if place.startswith("Code/") else []
            for path in [place + f for f in sorted(files)]:
                parts = path.split("/")
                (self.downloads if DOWNLOADS in parts[:-1] else self.hidden if any(x.startswith(".") for x in parts) else self.files).append(path)
            self.folders += [p for p in (place + f for f in folders) if not any(x == DOWNLOADS or x.startswith(".") for x in p.split("/"))]
        for path in self.files:
            self._read(path)
        if "Folder-001" in self.pieces:      # every session reads the preferences at the start, just like the front. So what they point to is checked in the same way
            self._point(self.pieces["Folder-001"], self.likes.split("\n"), 1, LIKES)
        self.nameless = [p for p in self.nameless if not self.goes_online(p) or os.path.basename(p) == ABOUT]
        for path in self.nameless[:]:      # a picture cannot hold a header, so its folder names it
            folder, name = os.path.split(path)
            match = re.search(rf"^\W*({ID})  {re.escape(name)}\s*$", self._text(page_of(folder)) or "", re.M)
            if match and match.group(1) not in self.pieces:
                self.pieces[match.group(1)] = Piece(match.group(1), name, path, 1, "")
                self.nameless.remove(path)
        self.nameless = [p for p in self.nameless if can_say(p)]
        for p in self.pieces.values():      # what comes behind the title belongs to the sentence
            for n, (id, title, line, file) in enumerate(p.pointers):
                real = self.pieces[id].title if id in self.pieces else None
                if title and real and title != real and (re.match(re.escape(real) + AFTER, title) or title.startswith(real + " ") and self._in_sentence(file, line, id)):
                    p.pointers[n] = (id, real, line, file)
        self.stock = {}      # the pages of Core and Template: {"Core/Structure.md": text}
        for level in STOCK:
            for here, folders, files in os.walk(os.path.join(root, "..", level)):
                folders[:] = sorted(f for f in folders if f.lower() != "tools" and f not in SKIP)
                for file in sorted(files, key=lambda f: (f != DOOR, f)):
                    if file.endswith(".md"):
                        with open(os.path.join(here, file), encoding="utf-8") as f:
                            self.stock[os.path.relpath(os.path.join(here, file), os.path.join(root, "..")).replace(os.sep, "/")] = f.read().replace("\r\n", "\n")
        for level in STOCK:      # in the order in which the door of the level names them
            door = self.stock.get(f"{level}/{DOOR}", "")
            place = lambda path: (path.count("/"), path != f"{level}/{DOOR}", door.find(os.path.basename(path)[:-3]) % 10 ** 9)
            mine = sorted((p for p in self.stock if p.startswith(level + "/")), key=place)
            self.stock = {**{p: t for p, t in self.stock.items() if p not in mine}, **{p: self.stock[p] for p in mine}}
        self.used_by = {}
        for p in self.pieces.values():
            for id, _, _, _ in p.pointers:
                if p.id not in self.used_by.setdefault(id, []):
                    self.used_by[id].append(p.id)

    def _in_sentence(self, file, line, id):
        """Does this pointer stand in a sentence? Then more words can follow the title. In a list, other words are an old title."""
        text = self._line(file, line)
        return bool(re.search(r"\w", re.split(rf"(?<![\w-]){id}(?![\w-])", text, maxsplit=1)[0]) or re.search(r"[.!?:]\s*$", text))

    def _line(self, file, line):
        if not hasattr(self, "_lines"):
            self._lines = {}
        if file not in self._lines:
            self._lines[file] = (self._text(file) or "").split("\n")
        return self._lines[file][line - 1] if 0 < line <= len(self._lines[file]) else ""

    def goes_online(self, path):
        """Is this in a folder that a website copies as it is? Then it needs no header, no ID and no notes."""
        return any(path.startswith(f) for f in self.online)

    def bytes(self, path):
        with open(os.path.join(self.root, path), "rb") as f:
            return f.read()

    def _text(self, path):
        try:
            with open(os.path.join(self.root, path), encoding="utf-8") as f:
                return f.read().replace("\r\n", "\n")
        except (UnicodeDecodeError, OSError):
            return None

    def _add(self, id, title, path, line, lines, file=None):
        if id in self.pieces:
            self.twins.append((id, self.pieces[id].path, path))
            return
        piece = self.pieces[id] = Piece(id, title, path, line, "\n".join(lines))
        self._point(piece, lines, line, file or path)

    def _examples(self, lines):
        """The lines between ```. IDs in there are only examples."""
        inside, out = False, set()
        for n, text in enumerate(lines):
            if text.strip().startswith("```"):
                inside = not inside
            elif inside:
                out.add(n)
        return out

    def _point(self, piece, lines, line, file):
        words, examples = piece.kind == "Folder" or piece.path.endswith((".md", ".txt")), self._examples(lines)
        said = [] if words else remarks((self._text(file) or "").split("\n"))[line - 1:]
        for n, text in enumerate(lines[1:], line + 1):
            if n - line not in examples and (words or said[n - line]):      # in code, only a comment points
                piece.pointers += [(m.group(1), m.group(2), n, file) for m in POINTER.finditer(text) if m.group(1) != piece.id]

    def _read(self, path):
        folder, name = os.path.split(path)
        if path == DOOR:
            self.readme = self._text(path) or ""
            lines = self.readme.split("\n")
            self._add("Folder-001", "The whole project", "", 1, ["Folder-001  The whole project"] + lines[1:], path)
            return
        if path == LIKES:
            self.likes = self._text(path) or ""
            return
        if path in MADE_BY_US:      # what is in it comes from somewhere else, so it points to nothing itself
            return
        text = self._text(path)
        lines = (text or "").split("\n")
        if name == ABOUT:
            match = re.match(rf"# (Folder-\d{{3,}})  (.+?)\s*$", lines[0])
            if not match:
                self.nameless.append(path)
            else:
                self._add(match.group(1), match.group(2), folder, 1, lines, path)
            return
        start = next(((n, m) for n, l in enumerate(lines[:5]) for m in [re.match(rf"^\W*(?:rem\b\W*)?({ID})  (.+?){END}$", l)] if m), None)
        if text is None or not start:
            self.nameless.append(path)
            return
        first, match = start
        examples = self._examples(lines)
        page = path.endswith(".md")      # in a page, a block is a heading. In code, it is a comment with ---
        mark = r"^##+ " if page else r"^\W*(?:rem\b\W*)?--- "
        blocks = [(n, m) for n, l in enumerate(lines) if n not in examples for m in [re.match(mark + rf"(Block-\d{{3,}})  (.+?){END}$", l)] if m]
        end = blocks[0][0] if blocks else len(lines)
        self._add(match.group(1), match.group(2), path, first + 1, lines[first:end])
        if page:
            self.pieces[match.group(1)].text = "\n".join(lines[first:])      # you read a page as a whole
        elif blocks:
            last = max((n for n in range(first + 1, end) if lines[n].strip()), default=0)      # a line that opens what the block is in is fine
            said = remarks(lines)
            for n, l in enumerate(lines[first + 1:last if lines[last].rstrip().endswith("{") else end], first + 2):
                if l.strip() and not said[n - 1] and not re.match(r"\s*(#|//|/\*|\*|--|<!--|<!doctype|<html|<head|import\b|from\b|(const|let|var) .*require\(|['\"]use strict|@?(?:rem|echo off|setlocal)\b)", l, re.I):
                    self.loose.append((path, n))
                    break
        for (n, m), after in zip(blocks, blocks[1:] + [(len(lines), None)]):
            self._add(m.group(1), m.group(2), path, n + 1, lines[n:after[0]])

    def lines(self, piece):
        """The pointers of a header or a block, for each line that is only a list of them: {(line, file): [IDs]}."""
        out = {}
        for id, title, line, file in piece.pointers if piece.kind in ("File", "Block") else []:
            out.setdefault((line, file), []).append((id, title))
        return {at: [i for i, _ in both] for at, both in out.items() if len(set(both)) < len(both)}

    def find(self, words):
        """Find something by its ID, folder or file."""
        if words in self.pieces:
            return self.pieces[words]
        path = words.replace("\\", "/").strip("/").replace("./", "", 1)
        path = "" if path in (".", "", "Project") else path[8:] if path.startswith("Project/") else path      # you may stand in the main folder
        if not hasattr(self, "_places"):
            self._places = {}
            for p in self.pieces.values():
                if p.kind != "Block":
                    self._places.setdefault(p.path, p)
        return self._places.get(path)

    def page(self, piece):
        """The page or file that a block is in. Anything else is its own."""
        found = self.find(piece.path) if piece.kind == "Block" else piece
        return found if found and found.kind != "Folder" else piece

    def holds(self, a, b):
        """Is b the same place as a, or inside it?"""
        return a.id == b.id or a.kind == "Folder" and (a.path == "" or b.path.startswith(a.path + "/")) or a.kind not in ("Folder", "Block") and a.path == b.path

    def roadmap(self):
        """The plans in their order: {"Now": [IDs], "Next": [IDs], "Later": [IDs]}. Each plan says itself when it comes, like: When: next 2."""
        out = {"Now": [], "Next": [], "Later": []}
        for p in self.pieces.values():
            if not p.archived and (p.kind == "Plan" and not is_idea(p) or p.kind == "Issue" and line_of(p, "When")):      # an issue comes in the order when it says so too
                when = re.match(r"(?i)(now|next|later)\b\D*(\d*)", line_of(p, "When") or "later")
                out[when.group(1).capitalize() if when else "Later"].append((int(when.group(2) or 999) if when else 999, p.id))
        return {k: [i for _, i in sorted(v)] for k, v in out.items()}

    def changes(self):
        """What changed in every version, and how it was before: {number: text}."""
        if not hasattr(self, "_changes"):
            home, self._changes = os.path.join(self.root, ".saves"), {}
            for f in sorted(os.listdir(home)) if os.path.isdir(home) else []:
                if re.fullmatch(r"Changes-\d+\.md", f):
                    self._changes[int(f[8:-3])] = self._text(".saves/" + f) or ""
        return self._changes

    def how(self, piece):
        """Which skill belongs to the work here: said by the location itself, or by the nearest folder above it."""
        for p in [piece] + self.way(piece)[::-1]:
            said = line_of(p, "How") if p.kind == "Folder" else None
            if said and said != "none":
                return said
        return ""

    def depends(self, id):
        """What can become wrong if this changes: everything that points to it. Also the docs, plans and
        issues that point to the file or the folder it is in, because they are about it."""
        out = list(self.used_by.get(id, []))
        piece = self.pieces.get(id)
        if piece and piece.kind in ("Block", "File", "Folder"):
            around = [p for p in self.way(piece) if p.path] + [self.page(piece)]
            out += [i for p in around for i in self.used_by.get(p.id, []) if self.page(self.pieces[i]).kind in ("Doc", "Plan", "Idea", "Issue")]
        out = [i for i in out if not self.is_test(self.pieces[i])]      # tests have their own list
        return [i for i in dict.fromkeys(out) if i != id and self.pieces[i].kind != "Version" and not self.pieces[i].archived]

    def about(self, ids):
        """The issues and plans that are about these places, or about something in or around them."""
        places = [self.pieces[i] for i in ids if self.pieces[i].kind in ("Folder", "File", "Block")]
        def near(p):
            to = [self.pieces[i] for i, _, _, _ in p.pointers if i in self.pieces and self.pieces[i].kind in ("Folder", "File", "Block")]
            return any(self.holds(a, b) or self.holds(b, a) for a in to for b in places)
        return [p for p in self.pieces.values() if p.kind in ("Issue", "Idea", "Plan") and not p.archived and near(p)]

    def header(self, piece):
        """The lines of the header of a file with code, after its title. None for pages and for data."""
        if piece.kind != "File" or not piece.text or piece.archived or piece.path.endswith((".md", ".txt")):
            return None
        lines = (self._text(piece.path) or "").split("\n")      # from the first line, because a comment can begin above the ID
        return [l for l, _ in itertools.takewhile(lambda both: both[1], list(zip(lines, remarks(lines)))[piece.line - 1:])]

    def met(self, piece, users=None):
        """Where somebody meets a rule, lesson, skill or flow without looking for it, the widest location first: [words]. Plans, ideas, issues, history and tests don't count."""
        users = self.used_by.get(piece.id, []) if users is None else users
        from_ = [p for p in (self.pieces[i] for i in dict.fromkeys(users) if i in self.pieces) if not p.archived and not (self.is_test(p) and "test" in p.path.lower()) and not (p.path == "" and {x[3] for x in p.pointers if x[0] == piece.id} == {LIKES})]
        spots = sorted((p for p in from_ if p.kind in ("Folder", "File", "Block")), key=lambda p: (p.path.count("/") if p.path else -1, p.kind == "Block", p.path))
        spots = [p for n, p in enumerate(spots) if not any(self.holds(q, p) for q in spots[:n])]      # what counts for a folder counts for everything in it
        def when(p):
            words = [self.when(x) for x in p.pointers if x[0] == piece.id and x[3] != LIKES]      # the front says when, and the preferences only name it
            return f" ({words[0]})" if words and all(words) else ""
        if piece.kind in ("Skill", "Flow"):
            out = [("the front of the project, by every session" if not p.path else p.path if p.kind == "Folder" else f"{p.title}, in {p.path}") + when(p) for p in spots]
        else:
            out = ["the whole project, and every session reads it at the start" + when(p) if not p.path else f"everything in {p.path}" + when(p) if p.kind == "Folder" else f"{p.title}, in {p.path}" + when(p) for p in spots]
        out += [f"the {p.kind.lower()} {p.title}" for p in from_ if p.kind in ("Skill", "Flow") and p.id != piece.id]
        if re.search(rf"(?<![\w-]){piece.id}(?![\w-])", self.likes):
            out.insert(0, "the preferences, by every session")
        return out or [f"who reads {p.id}  {p.title}" for p in from_ if p.kind in ("Doc", "Rule", "Lesson")]

    def protected(self, piece):
        """Why this must not change without the owner, or None. It is in its header, or in a folder above it."""
        for p in [self.page(piece)] + self.way(piece)[::-1] + [piece]:
            match = re.search(r"(?m)^\W*Protected:[ ]*(\S.*?)\W*$", p.text) if p.kind in ("File", "Folder", "Doc") else None
            if match:
                return match.group(1)
        return None

    def is_test(self, piece):
        return piece.path.startswith("Tools/") and piece.kind in ("File", "Block")

    def loads(self, path):
        """The files of the project that this file loads, found in its code."""
        if not hasattr(self, "_loads"):
            self._loads, self._all = {}, set(self.files)
        if path not in self._loads:
            here, out = os.path.dirname(path), set()
            code = path.startswith(("Code/", "Tools/")) and not path.endswith((".md", ".txt", ".json"))
            for quoted, module in LOADS.findall(self._text(path) or "") if code else []:
                name = quoted if "." in quoted or "/" in quoted else module.replace(".", "/")
                if name:
                    place = os.path.normpath(os.path.join(here, name)).replace(os.sep, "/")
                    out |= {place + e for e in ENDS if place + e in self._all and place + e != path}
                    if path.startswith("Tools/") and not quoted.startswith(".") and "/" in name:      # a test often names a file from the app folder
                        out |= {f"Code/{name}{e}" for e in ENDS if f"Code/{name}{e}" in self._all}
            if path.endswith((".js", ".html")) and path.startswith("Code/"):
                makers = self._makers()
                text = "\n".join(l for l in (self._text(path) or "").split("\n") if not REMARK.match(l))
                if path in makers["files"] or path.endswith(".html"):
                    out |= {makers["names"][w] for w in set(re.findall(r"(?<![\w$.])([A-Za-z_$][\w$]{2,})(?=\s*[.(])", text)) if makers["names"].get(w, path) != path}
            self._loads[path] = out
        return self._loads[path]

    def _makers(self):
        """The names that scripts of a page share, and the file that makes each one. Modules with import or export do not share."""
        if not hasattr(self, "_shared"):
            names, files, twice = {}, set(), set()
            for path in self.files:
                text = self._text(path) or "" if path.startswith("Code/") and path.endswith(".js") else ""
                if text and not re.search(r"(?m)^(?:import|export)\b|^(?:module\.)?exports\b|=\s*require\(", text):
                    files.add(path)
                    for name in SHARES.findall(text):
                        twice |= {name} if name in names else set()
                        names[name] = path
            self._shared = {"names": {n: p for n, p in names.items() if n not in twice}, "files": files}
        return self._shared

    def code(self, path):
        """A file without its lines of comment, so a better comment is not a change of the app."""
        text = self.bytes(path).decode("latin-1").replace("\r\n", "\n")
        sign = {".js": "//", ".mjs": "//", ".cjs": "//", ".ts": "//", ".py": "#"}.get(os.path.splitext(path)[1])
        if sign == "#" and re.search(r"\"\"\"|'''|\\\n", text):      # a long text can have lines that start with #. So then every line counts
            sign = None
        out, marks = [], 0
        for line in text.split("\n") if sign else []:
            if marks % 2 or not line.lstrip(" \t").startswith(sign):      # inside a long text between ` it is no comment
                out.append(line)
                marks += line.count("`")
        return "\n".join(out) if sign and not marks % 2 else text      # a ` too many, so we cannot be sure: then every line counts

    def seal(self):
        """A code for the app and its tools: the same code means that a test result still counts. Not for comments, pages and
        downloads. The project can make the same code in its own test command, so the tools know what the owner tested."""
        if not hasattr(self, "_seal"):
            paths = sorted(p for p in self.files if p.startswith(("Code/", "Tools/")) and not p.endswith(".md"))
            rows = [f"{p} {hashlib.sha256(self.code(p).encode('latin-1')).hexdigest()}" for p in paths]
            self._seal = hashlib.sha256("\n".join(rows).encode()).hexdigest()[:16]
        return self._seal

    def section(self, piece, name):
        """What a folder says under one of its headings, like Rules. None when the heading is not there."""
        match = re.search(rf"(?ms)^## {name}\b[^\n]*\n(.*?)(?=^## |\Z)", piece.text) or re.search(rf"(?m)^{name}:[ ]*(.*(?:\n[ ]{{2,}}\S.*)*)", piece.text)
        return match.group(1).strip("\n") if match else None

    def prefer(self, name, otherwise):
        """What the owner likes, for a tool. Does nobody say it? Then the tool knows a good number itself."""
        match = re.search(rf"(?im)^.*(?:{name})(.*\d.*)$", self.likes)
        if not match:
            return otherwise
        timed = [float(n) * (60 if unit.lower().startswith("h") else 1) for n, unit in re.findall(r"(?i)(\d+(?:\.\d+)?)\s*(minutes?|mins?|hours?|hrs?|h|m)\b", match.group(1))]
        return round(max(timed) if timed else float(re.search(r"\d+(?:\.\d+)?", match.group(1)).group()))      # without minutes or hours behind it, the first number

    def inside(self, piece):
        """The paths of the files that this is, or that are in it."""
        return {piece.path} if piece.kind != "Folder" else {f for f in self.files if not piece.path or f.startswith(piece.path + "/")}

    def users(self, id):
        """The code that loads this. Its tests have their own list."""
        paths = self.inside(self.pieces[id])
        return [p.id for p in self.pieces.values() if p.kind == "File" and not self.is_test(p) and p.path not in paths and self.loads(p.path) & paths]

    def tests(self, id):
        """The tests and tools to run again if this changes: they point to it, or they load it."""
        piece = self.pieces.get(id)
        if not piece or self.is_test(piece) or piece.archived:
            return []
        paths = self.inside(piece) if piece.path.startswith("Code") else set()
        ids = {id} | {p.id for p in self.way(piece) + [self.page(piece)] if p.path.startswith("Code/")} if paths else {id}
        if paths and piece.kind != "Block":
            ids |= {p.id for p in self.pieces.values() if p.path in paths}
        out = [p.id for p in self.pieces.values() if self.is_test(p) and ids & {i for i, _, _, _ in p.pointers}]
        named = {self.pieces[i].path for i in out}
        for p in self.pieces.values():
            if p.kind == "File" and self.is_test(p) and p.path not in named:
                seen, todo = set(), [p.path]
                while todo:      # also what is loaded by what it loads
                    todo = [f for t in todo for f in self.loads(t) if f not in seen and not seen.add(f)]
                if seen & paths:
                    out.append(p.id)
        return out

    def when(self, pointer):
        """The "(if ...)" behind a pointer, so when it counts. Empty when it always counts."""
        id, _, line, file = pointer
        text = self._line(file, line)
        behind = re.split(rf"(?<![\w-]){id}(?![\w-])", text, maxsplit=1)[-1]
        match = re.match(rf"(?:(?!{ID}).)*?\((if .+)\)", behind)
        return match.group(1) if match else ""

    def way(self, piece):
        """The folders above something, from the root down."""
        parts = [] if piece.path == "" else piece.path.split("/")
        above = ["/".join(parts[:n]) for n in range(len(parts))]
        return [p for a in above for p in [self.find(a or ".")] if p and p is not piece]
