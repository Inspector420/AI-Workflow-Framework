# Zip: the core, the template and the project in one file, beside the main folder. It never replaces a zip, and it
# never holds a real key. Of the old versions only the list goes along, and the last one whole.
import os, re, zipfile
from read_project import Project, is_empty, kept_files, made_by_program
from tool_check import secrets
from tool_save import differences, last


def goes_along(main):
    """Every folder of the main folder with its files, without what programs made, keys and logs."""
    for here, folders, files in os.walk(main):
        folders[:] = sorted(f for f in folders if not made_by_program(here, f))
        yield here, kept_files(here, files)


def run(root, words):
    project, main = Project(root), os.path.realpath(os.path.join(root, ".."))
    number = last(project)[0]
    if not is_empty(project) and (not number or differences(project)):
        print("Something changed since the last save. First: save")
        return 1
    packed = [os.path.join(here, f) for here, files in goes_along(main) for f in files]
    beside = [os.path.relpath(p, root).replace(os.sep, "/") for p in packed if not p.startswith(os.path.realpath(root) + os.sep)]      # what lies beside the project goes along too, and no save ever looked at it
    secret = secrets(project) + secrets(project, beside)
    if secret:
        print("No zip was made.\n" + "\n".join("  " + s for s in secret))
        return 1
    home = os.path.realpath(words[0]) if words else os.path.dirname(main)
    if (home + os.sep).startswith(main + os.sep):
        print("That is inside the project. Name a folder outside it, like: zip ../Versions")
        return 1
    from tool_stamp import stamp
    title = "Workflow-Framework" if is_empty(project) else re.sub(r"[^A-Za-z0-9]+", "-", project.readme.split("\n")[0]).strip("-") or "Project"
    name = f"{title}_version-{stamp(project)[0] if is_empty(project) else number:03}"
    path = os.path.join(home, name + ".zip")
    if os.path.exists(path):
        print(f"{path} is there already, and a zip is never replaced.")
        return 1
    os.makedirs(home, exist_ok=True)
    with zipfile.ZipFile(path, "x", zipfile.ZIP_DEFLATED) as box:
        saves = os.path.join(root, ".saves")
        for file in sorted(f for f in os.listdir(saves) if os.path.isfile(os.path.join(saves, f))) if os.path.isdir(saves) else []:
            box.write(os.path.join(saves, file), f"{title}/Project/.saves/{file}")
        last_one = os.path.join(saves, f"Version-{number:03}.txt")      # the last version goes along whole, so somebody can go back to it in the copy too
        if os.path.exists(last_one):
            with open(last_one, encoding="utf-8") as f:
                codes = {l.split("\t")[0] for l in f.read().split("\n") if l}
            for code in sorted(codes):
                box.write(os.path.join(saves, "files", code), f"{title}/Project/.saves/files/{code}")
        for file in packed:
            box.write(file, title + "/" + os.path.relpath(file, main).replace(os.sep, "/"))
    print(f"{path}\nUnpack it in a new place, and never over a folder that is in use.")
    return 0
