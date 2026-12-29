# End: something is built, solved or over. It says why, leaves the lists, and is kept in Archive. It stops when
# something still points to it, because that would lead to nothing.
import datetime, os, re
from read_project import FINE_TO_NAME, ID, Project, approval, is_idea, steps
from tool_new import HOMES
from tool_save import differences, last, names_in
from tool_test import command, passed


def not_its_test(project, issue, shown):
    """What to say when none of these tests is about what the issue is about. Another block of the same file is near enough, a rule or a folder that both have is not."""
    said = [project.pieces[i] for i in re.findall(ID, project.section(issue, "About") or "") if i in project.pieces and project.pieces[i].path.startswith(("Code/", "Tools/"))]
    about = [project.page(p) for p in said]
    if not about:
        return ""      # it is not about the work itself, so nothing can be compared
    near = {issue.id} | {p.id for p in project.pieces.values() if any(project.holds(a, p) for a in about)}
    for test in [project.page(project.pieces[t]) for t in shown]:
        to = {i for p in project.pieces.values() if p.path == test.path for i, _, _, _ in p.pointers if i in project.pieces}
        named = [i for i in to if project.pieces[i].path.startswith(("Code/", "Tools/"))]
        if to & near or test.id in {i for i, _, _, _ in issue.pointers} or not named and any(project.page(project.pieces[t]).id == test.id for p in about for t in project.tests(p.id)):      # a test that names nothing says it by what it loads
            return ""
    test, first = project.pieces[shown[0]], said[0]
    return f"{test.id}  {test.title} doesn't say that it tests what this issue is about: {first.id}  {first.title}.\nDoes it really? Then write that in the test, like: Tests: {first.id}  {first.title}\nWas the repair somewhere else? Then add that location to the issue, behind About."


def untouched(project, issue, shown):
    """Did nothing change in what the issue is about, and also not in the test, since the version where it came? Then nothing was repaired there."""
    now = differences(project)
    came = max([n for n, text in project.changes().items() if re.search(rf"(?m)^{issue.id}  .*: new$", text)] + [10 ** 6 for i, what, *_ in now if i == issue.id and what == "new"], default=0)      # from before the first list, or not even saved yet
    about = [project.page(project.pieces[i]) for i in re.findall(ID, project.section(issue, "About") or "") if i in project.pieces and project.pieces[i].path.startswith(("Code/", "Tools/"))]
    if not about or not last(project)[0]:
        return False      # nobody can say it
    spots = about + [project.page(project.pieces[t]) for t in shown]
    near = {p.id for p in project.pieces.values() if any(project.holds(a, p) for a in spots)}.union(*(project.inside(a) for a in spots))      # a file without an ID goes by its path
    then = {i for n, text in project.changes().items() if n >= came for i in re.findall(r"(?m)^(\S.*?)  .*: (?:new|changed|changed and moved|gone|archived)$", text)} | {i for i, what, *_ in now if what != "moved"}
    return not near & then


def run(root, words):
    project = Project(root)
    piece, why = project.pieces.get(words[0] if words else ""), " ".join(" ".join(words[1:]).split())
    if not piece or piece.kind not in tuple(HOMES) + ("Idea", "Role") or not why:
        print('Say what, and why it ends, like: end <ID> "solved: ..."')
        return 1
    if piece.archived:
        print(f"{piece.id} was ended before.")
        return 1
    if piece.id == "Doc-001":
        print("The vision never ends. Change it instead.")
        return 1
    users = [p for p in (project.pieces[i] for i in project.used_by.get(piece.id, [])) if not p.archived] if piece.kind not in FINE_TO_NAME else []      # a doc may still say which plan it came from
    if users:
        print(f"These still point to {piece.id}. First change them:\n" + "\n".join(f"  {p.id}  {p.title}   in Project/{next((x[3] for x in p.pointers if x[0] == piece.id), p.path)}" for p in users))
        return 1
    if piece.kind == "Plan" and not re.match(r"(?i)(built|stopped)\b", why):
        print(f'Begin with built or stopped, like: end {piece.id} "built, <the doc> tells it"   or: end {piece.id} "stopped: ..."')
        return 1
    built = piece.kind == "Plan" and re.match(r"(?i)built\b", why)
    if built and (approval(piece) or is_idea(piece)):
        print(f"{piece.id}  {piece.title}: {approval(piece) or 'still an idea'}.\nDid the owner say yes? Then write:  Approved: yes, <date>: \"<their words>\". If not, ask them first.")
        return 1
    if built and not steps(piece):
        print(f"{piece.id} has no steps that can be read, so nobody can see if it was built. Write them in the plan, like:\n\nSteps:\n  1. A button to pay.  Seen: clicked it, and the order was there\n\nIs it over without being built? Then say that, like: end {piece.id} \"stopped: ...\"")
        return 1
    if built and command(project) and not passed(project):
        print("The tests didn't all pass yet for the code as it is now. First: test")
        return 1
    told = [project.pieces[w] for w in re.findall(r"Doc-\d+", why) if w in project.pieces and not project.pieces[w].archived]
    if built and told and not any(re.search(r"\w", d.text.partition("\n")[2]) for d in told):
        print(f"{told[0].id}  {told[0].title} is still empty. First write how it works now.")
        return 1
    if built and not told:
        print(f'Which doc tells how it works now? Name it, like: end {piece.id} "built, <the doc> tells it"')
        return 1
    solved = piece.kind == "Issue" and not re.match(r"(?i)stopped\b", why)
    left = [f"  step {n}: {what} ({'not seen yet: ' + words if state == 'not seen yet' else 'somebody has it' if state == 'busy' else 'nobody wrote what they saw'})" for n, what, state, words in steps(piece) if state != "seen" and what] if built or solved else []
    if left:
        print(f"Not every step was seen, so it isn't {'built' if built else 'solved'} yet:\n" + "\n".join(left) + "\nDid you or the owner see it? Then write behind the step: Seen: and what. Doesn't it have to come anymore? Take the step out." + ("" if built else f'\nIs it over without being solved? Then say: end {piece.id} "stopped: ..."'))
        return 1
    goal = " ".join(re.search(r"(?ims)^(?:right again|solved) when:\s*(.*?)(?=\n\s*\n|\Z)", piece.text + "\n\n").group(1).split()) if solved and re.search(r"(?im)^(?:right again|solved) when:", piece.text) else ""
    if solved and re.match(r"(?i)(?:it(?:'s| is) )?(solved|repaired|fixed|done|resolved)\b", why):
        shown = [w for w in re.findall(r"(?:File|Block)-\d+", why) if w in project.pieces and project.is_test(project.pieces[w])]
        if not shown and len(why.split()) < 4:
            print("How do you know? Say what you did and what you saw, or name the test that went wrong before and is good now." + (f"\nThe issue says that it is right again when: {goal}" if goal else ""))
            return 1
        other = not_its_test(project, piece, shown) if shown else ""
        if other:
            print(other)
            return 1
        if shown and untouched(project, piece, shown):
            print("Nothing changed since the issue came, in what it is about and also not in the test. So what was repaired?\nWas the repair somewhere else? Then add that location to the issue, behind About.\nWas it right already? Then say that, like: stopped: ...")
            return 1
        if shown and not passed(project):
            print("The tests didn't all pass yet for the code as it is now. First: test")
            return 1
    same = solved and untouched(project, piece, [])
    if re.fullmatch(r"\w+:?\W*(?:<.*)?", why):      # the words of a message, copied and not filled in
        print("Say why, in your own words.")
        return 1
    home = os.path.join(root, "Archive", piece.path)
    os.makedirs(os.path.dirname(home), exist_ok=True)
    text = project._text(piece.path).rstrip("\n") + f"\n\nEnded: {datetime.date.today().isoformat()}. {why}\n"
    with open(os.path.join(root, piece.path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(os.path.join(root, piece.path), home)
    print(f"{piece.id}  {piece.title} has ended. It is kept in Archive." + (f"\nIt said that it is right again when: {goal}" if goal else "") + ("\nNothing changed in what it is about since it came. That is right if you only had to try or find out something. But a mistake in the code is still there." if same else "") + (f"\nDidn't you see that? Then move it back to Project/{os.path.dirname(piece.path)}, and take out its line \"Ended:\"." if goal or same else ""))
    made = [f"  step {n}: {what}" for n, what, state, _ in steps(piece) if state != "open"] if piece.kind == "Plan" and not built else []
    if made:
        print("These steps were made already, or begun. Should that stay? If not, take it away, also where a doc tells it:\n" + "\n".join(made))
    left = names_in(Project(root), {piece.id, piece.title})
    if left:
        print("These still name it. Is what they say still true?\n" + "\n".join("  Project/" + l for l in left[:20]) + (f"\n  and {len(left) - 20} more: follow" if len(left) > 20 else ""))
    if built:
        print("Read the doc once more: does it tell what was really made, also where that is different from the plan? And does the vision still fit?")
    return 0
