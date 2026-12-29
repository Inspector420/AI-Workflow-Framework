# New: a new doc, plan, issue, rule, lesson and so on, with the next free ID.
import datetime, os, re
from read_project import ABOUT, ASKED, ID, LOOKED, Project, HEADER, LIST, file_name
from tool_save import put

HOMES = {"Rule": "Memory/Rules", "Lesson": "Memory/Lessons", "History": "Memory/History", "Skill": "Skills", "Flow": "Flows",
         "Plan": "Docs/Ideas", "Doc": "Docs/How-it-works", "Issue": "Docs/Issues"}      # a plan begins as an idea. When the owner said yes, "save" moves it to Docs/Plans
LEFT = "\n\nCan go when: "
FILL = {"Rule": "\n\nWhy: " + LEFT, "Lesson": LEFT, "History": "\n\nWhy:\n\nWhat else was possible, and why not:", "Doc": "",
"Skill": "**Begins with** (what the owner says, or what is ready then)\n\n\n\n**Leaves behind** ", "Flow": "**Begins with** (what the owner says, or what is ready then)\n\n**Uses** \n\n1. \n\n**Leaves behind** ",
"Issue": "Since:  {today}\nAbout:  \n\nWhat somebody saw:\n\nRight again when:",
"Idea": "Approved:  not yet\nWhen:      later\n\nWhat the owner said:",
"Plan": """Approved:  not yet
When:      later

What the owner said:

What they get, and what stays the same:

The parts that change, and what others can count on:

Steps:
  1. 

What is still open:"""}
SMALL = {"this", "that", "with", "from", "have", "does", "when", "what", "will", "they", "more", "also", "than", "into"}


def next_id(project, kind):
    start = kind + "-"
    used = [int(i[len(start):]) for i in project.pieces if i.startswith(start)]
    path = os.path.join(project.root, *LIST.split("/"))
    if os.path.exists(path):      # never use an old ID again
        with open(path, encoding="utf-8") as f:
            used += [int(n) for n in re.findall(rf"(?m)^{start}(\d+)\t", f.read())]
    for old in project.changes().values():
        used += [int(n) for n in re.findall(rf"(?m)^{start}(\d+)  ", old)]
    return f"{start}{max(used, default=0) + 1:03}"


def alike(project, title):
    """What we may have already: something with at least half of the same words in its title."""
    words = lambda t: {w for w in re.findall(r"[a-z0-9]{4,}", t.lower())} - SMALL
    mine = words(title)
    return [p for p in project.pieces.values() if mine and p.kind in HOMES and len(mine & words(p.title)) > 1 and len(mine & words(p.title)) * 2 >= max(len(mine), len(words(p.title)))]


def make(project, kind, title, text=None, fill=None, home=None):
    """Writes the page, and gives back its ID and its path."""
    id, home = next_id(project, kind), home or HOMES[kind]
    if kind == "Doc" and "Doc-001" not in project.pieces:      # the first doc is always what it should be
        home = "Docs"
        if not re.search(r"(?i)vision", title):
            id = "Doc-002" if id == "Doc-001" else id
            home = HOMES[kind]
    path = f"{home}/{file_name(type('New', (), {'id': id, 'title': title}))}.md"
    text = text or FILL[fill or kind].replace("{today}", datetime.date.today().isoformat())
    os.makedirs(os.path.join(project.root, home), exist_ok=True)
    with open(os.path.join(project.root, path), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"# {id}  {title}\n\n{text.rstrip(chr(10))}\n")
    return id, path


def silent(root):
    """A folder with something in it that has an ID tells about itself too. It gets that file here, and somebody fills it in."""
    out, project = [], Project(root)
    known = [p.path for p in project.pieces.values() if p.kind == "File" and p.path.startswith(("Code/", "Tools/"))]
    for folder in [f for f in project.folders if f.startswith(("Code/", "Tools/")) and not project.goes_online(f + "/") and any(k.startswith(f + "/") for k in known)]:
        path = os.path.join(root, folder, ABOUT)
        if not os.path.exists(path):
            id = next_id(Project(root), "Folder")
            put(root, path, (f"# {id}  {re.sub(r'[-_]+', ' ', os.path.basename(folder)).strip().capitalize() or folder}\n\n(What is in this folder?)\n\n" + "".join(f"{a}:".ljust(11) + LOOKED + "\n" for a in ASKED)).encode("utf-8"))
            out.append(f"  {id}  {folder}: write in its {ABOUT} what it is for")
    return out


def number(root):
    """Gives an ID to everything that is called File-new, Block-new or Folder-new, and makes the files that a folder misses."""
    project, count = Project(root), 0
    taken = {k: int(next_id(project, k).split("-")[1]) for k in ("File", "Block", "Folder")}

    made = {}      # what got a number: {(kind, title): [IDs]}
    spot = re.compile(r"^(\W*(?:rem\b\W*)?(?:---\s+)?)(File|Block|Folder)-new  (.+?)([\s*/>-]*)$")

    def give(match):
        taken[match.group(2)] += 1
        id = f"{match.group(2)}-{taken[match.group(2)] - 1:03}"
        made.setdefault((match.group(2), match.group(3)), []).append(id)
        return f"{match.group(1)}{id}  {match.group(3)}{match.group(4)}"

    todo = [p for p in project.files if not p.startswith("Archive/") and b"-new  " in project.bytes(p)]
    read = lambda path: project.bytes(path).decode("utf-8", errors="surrogateescape").split("\n")
    texts, unclear = {p: read(p) for p in todo}, []
    for path, lines in texts.items():      # first the pieces themselves
        named = next((n for n, l in enumerate(lines[:5]) if re.match(rf"^\W*(?:rem\b\W*)?(?:{ID}|\w+-new)  ", l)), -1)      # only the first one is the file itself. What is under it are pointers
        for n, line in enumerate(lines):
            if spot.match(line) and (n == named or re.match(r"\W*(?:rem\b\W*)?--- |##+ ", line)):
                lines[n] = spot.sub(give, line)
    for path, lines in texts.items():      # then what points to them, by their title
        for n, line in enumerate(lines):
            for kind in re.findall(r"\b(File|Block|Folder)-new  ", line):
                at = lines[n].index(f"{kind}-new  ")
                rest = lines[n][at + len(kind) + 6:]
                fits = [ids for (k, title), ids in sorted(made.items(), key=lambda m: -len(m[0][1])) if k == kind and rest.startswith(title)][:1]
                if fits and len(fits[0]) == 1:
                    lines[n] = lines[n][:at] + f"{fits[0][0]}  " + rest
                else:
                    unclear.append(f"  {path}, line {n + 1}: {rest.strip()}")
                    break
        put(root, os.path.join(root, path), "\n".join(lines).encode("utf-8", errors="surrogateescape"))
    count = sum(map(len, made.values()))
    print(f"{count} new ID{'s' * (count > 1)}.") if count else None
    if unclear:
        print("These point to something new, but there is no such title, or more than one. Give them the right ID yourself:\n" + "\n".join(unclear))
    for p in list(Project(root).pieces.values()):      # a header always has the same lines
        header = project.header(p) or []
        job = next((l for l in header if re.search(ID, l)), None)
        missing = [w for w in HEADER if not any(re.match(rf"^\W*(?:rem\b\W*)?{w}:", l, re.I) for l in header)]
        if job and missing:
            text, line = project.bytes(p.path).decode("utf-8", errors="surrogateescape"), header[-1]
            left = re.match(r"^\W*(?:rem\b\W*)?", job if len(header) < 2 or not re.search(r"\w", header[1]) else header[1], re.I).group(0)
            right = re.search(r"\s*(?:-->|\*/)?$", job).group(0) if left.strip() in ("<!--", "/*") else ""
            close = re.search(r"\s*(?:-->|\*/)\s*$", line)
            if close and not re.match(r"^\W*(?:<!--|/\*)", line):      # the end of a longer comment: the new lines come before it
                right, end_of_all = "", close.group(0)
                bare = line[:close.start()]
            else:
                bare, end_of_all = line, ""
            end = "\r\n" if "\r\n" in text else "\n"
            put(root, os.path.join(root, p.path), text.replace(line, bare + "".join(end + left + f"{w}:".ljust(19) + LOOKED + right for w in missing) + end_of_all, 1).encode("utf-8", errors="surrogateescape"))
    given = silent(root)
    if given:
        print("New folders got their own ID:\n" + "\n".join(given))
    return 0


HEAD = """{id}  {title}
Others count on:   
Rules:             nobody looked yet
Lessons:           nobody looked yet
History:           nobody looked yet"""


def run(root, words):
    kind, title = (words[0].capitalize() if words else ""), " ".join(words[1:]).strip()
    fill = kind if kind == "Idea" else None
    kind = "Plan" if fill else kind
    if kind not in list(HOMES) + ["Folder", "File", "Block"] or not title:
        print('Give a kind and a title, like: new lesson "The bank can answer late"\nThe kinds are: idea, ' + ", ".join(k.lower() for k in list(HOMES) + ["Folder", "File", "Block"]))
        return 1
    project = Project(root)
    seen = alike(project, title)
    if kind in HOMES:
        id, path = make(project, kind, title, None, fill)
        print(f"{id}  {title}\nProject/{path}")
        if fill:
            print("When it grows, it becomes the plan: what changes, the steps, and what is still open. It keeps this ID.")
        if seen:
            print(("Does it replace one of these? Then end the older one:\n" if kind == "History" else "Is it one of these? Then use that one:\n") + "\n".join(f"  {p.id}  {p.title}{'   (over)' if p.archived else ''}" for p in seen[:5]) + ("\nIs it back, and that one is over? Then keep the new one, and say in it what is different now." if kind != "History" and any(p.archived for p in seen[:5]) else ""))
        return 0
    id = next_id(project, kind)
    print(("Put this at the top, as a comment. Look what counts here, and write it there. Is there nothing? Then write: none\n\n" if kind == "File" else "Put this above it, as a comment.\n\n" if kind == "Block" else "Put this in its " + ABOUT + ".\n\n") +
          HEAD.format(id={"Block": "--- ", "Folder": "# "}.get(kind, "") + id, title=title) + "\n\nPut it in before you ask for another one, or they get the same number.")
    return 0
