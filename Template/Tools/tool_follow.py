# Follow one ID: everything that depends on it, step by step, and which tests to run.
from read_project import Project, is_idea, who_is_here


SHOWN = 25


def tests_of(project, ids):
    """The tests to run again if these change. A test can also be about a rule that counts here."""
    all = set(ids)
    for piece in [project.pieces[i] for i in ids if project.pieces[i].kind != "Block"]:      # changing a folder or a file means changing what is in it
        all |= {p.id for p in project.pieces.values() if p.path == piece.path or piece.kind == "Folder" and (p.path.startswith(piece.path + "/") or not piece.path)}
    rules = [i for l in sorted(all) for i, _, _, _ in project.pieces[l].pointers if i in project.pieces and project.pieces[i].kind == "Rule"]
    return list(dict.fromkeys(t for i in sorted(all) + rules for t in project.tests(i)))


def run(root, words):
    project = Project(root)
    ids = [p.id for p in [project.find(w) for w in words] if p]
    if not ids or len(ids) != len(words):
        print("Give the IDs of what you want to change, like: follow Folder-011")
        return 1
    seen, level, first = set(ids), [], True
    for id in ids:      # changing a folder or a file means changing what is in it
        piece = project.pieces[id]
        if piece.kind != "Block":
            seen |= {p.id for p in project.pieces.values() if p.path == piece.path or piece.kind == "Folder" and (p.path.startswith(piece.path + "/") or not piece.path)}
    who_is_here(project, ids)
    level, road = sorted(seen), project.roadmap()
    ideas = set(road["Later"]) | {p.id for p in project.pieces.values() if is_idea(p)}      # not started, so one line is enough
    waiting, far, step = set(), [], 0
    line = lambda i: f"  {i}  {project.pieces[i].title}"
    tests = tests_of(project, ids)
    users = [u for u in dict.fromkeys(u for i in ids if project.pieces[i].path.startswith("Code") for u in project.users(i)) if u not in seen]
    while level:
        found = {}
        for id in level:
            for user in project.depends(id):
                lists = project.pieces[user].kind == "Folder" and project.pieces[id].kind not in ("Rule", "Lesson")      # like a contents page
                if user in ideas:
                    waiting.add(user)
                elif user not in seen and not lists:
                    found.setdefault(user, []).append(id)
        step += 1
        if step > 2:      # further away it is a list of everything, so only the number
            far += list(found)
        elif found:
            print("Check these\n" if first else "\nAnd if those change, these too\n", end="")
            print("\n".join(f"  {u}  {project.pieces[u].title}{', and everything in it' if project.pieces[u].kind == 'Folder' else ''}   (because of {', '.join(why[:3])})" for u, why in found.items()))
        seen |= set(found)
        level, first = [u for u in found if project.pieces[u].kind not in ("Issue", "Idea", "Plan", "Folder") ], first and not found      # nothing changes because a plan does
    if far:
        print(f"\nAnd {len(far)} more, further away: {', '.join(far[:8])}{' ...' if len(far) > 8 else ''}")
    if waiting:
        print(f"{'' if first else chr(10)}And {len(waiting)} for later: " + ", ".join(sorted(waiting)[:6]))
    elif first:
        print("Nothing depends on it" + (", only lists point to it: " + ", ".join(u for i in ids for u in project.used_by.get(i, [])) if any(project.used_by.get(i) for i in ids) else ".") + ("" if not any(project.used_by.get(i) for i in ids) else "."))
    for title, rows in (("Code that uses it", users), ("Run these tests", tests)):
        if rows:
            print(f"\n{title}\n" + "\n".join(line(i) for i in rows[:SHOWN]) + (f"\n  and {len(rows) - SHOWN} more" if len(rows) > SHOWN else ""))
    print('\nTo run those tests: test ' + " ".join(ids)) if tests else None
    print('\nThis only knows pointers, and files that load each other. So search for the old name too, with find.')
