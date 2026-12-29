# Stamp: gives the core and the template together one version number, and knows if a copy is still the same.
# Only for who makes the framework. In a project, nobody changes these two.
import hashlib, os
from read_project import Project, SKIP, STOCK, is_empty

STAMP = "Template/Tools/version.txt"


def code(project):
    """One code for everything in Core and Template, and for AGENTS.md. It does not matter how lines end, so a copy on Windows stays the same."""
    main, rows = os.path.join(project.root, ".."), []
    for level in STOCK:
        for here, folders, files in os.walk(os.path.join(main, level)):
            folders[:] = sorted(f for f in folders if f not in SKIP)
            for file in files:
                path = os.path.relpath(os.path.join(here, file), main).replace(os.sep, "/")
                if path != STAMP and file not in SKIP:
                    with open(os.path.join(here, file), "rb") as f:
                        rows.append(path + " " + hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest())
    try:
        with open(os.path.join(main, "AGENTS.md"), "rb") as f:
            rows.append("AGENTS.md " + hashlib.sha256(f.read().replace(b"\r\n", b"\n")).hexdigest())
    except OSError:
        rows.append("AGENTS.md is not there")
    return hashlib.sha256("\n".join(sorted(rows)).encode()).hexdigest()[:16]


def stamp(project):
    """The number and the code that were written down."""
    try:
        with open(os.path.join(project.root, "..", *STAMP.split("/")), encoding="utf-8") as f:
            words = f.read().split()
        return int(words[1]), words[2]
    except (OSError, IndexError, ValueError):
        return 0, ""


def run(root, words):
    project = Project(root)
    number, old = stamp(project)
    if old == code(project):
        print(f"This is version {number} of Core and Template, and nothing in it changed.")
        return 0
    if not is_empty(project):
        print("The core or the template was changed in this project. A new number is only given where the framework is made. Put it back from the zip of the framework.")
        return 1
    with open(os.path.join(root, "..", *STAMP.split("/")), "w", encoding="utf-8", newline="\n") as f:
        f.write(f"Version {number + 1} {code(project)}\n")
    print(f"Core and Template are version {number + 1} now.")
    return 0
