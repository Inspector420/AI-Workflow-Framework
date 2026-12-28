# End: something is built, solved or over. It says why, leaves the lists, and is kept in Archive. It stops when
# something still points to it, because that would lead to nothing.
import datetime, os, re
from read_project import FINE_TO_NAME, Project, approval, is_idea, steps
from tool_new import HOMES
from tool_save import names_in
from tool_test import command, passed


def run(root, words):
    project = Project(root)
    piece, why = project.pieces.get(words[0] if words else ""), " ".join(" ".join(words[1:]).split())
    if not piece or piece.kind not in tuple(HOMES) + ("Idea", "Role") or not why:
        print('Say what, and why it ends, like: end Issue-004 "solved: voted twice on two phones, and it counted once"')
        return 1
    if piece.archived:
        print(f"{piece.id} was ended before.")
        return 1
    if piece.id == "Doc-001":
        print("The vision never ends. Change it instead.")
        return 1
    users = [p for p in (project.pieces[i] for i in project.used_by.get(piece.id, [])) if not p.archived] if piece.kind not in FINE_TO_NAME else []      # a doc may still say which plan it came from
    if users:
        print(f"These still point to {piece.id}. First change them:\n" + "\n".join(f"  {p.id}  {p.title}   in Project/{p.path}" for p in users))
        return 1
    if piece.kind == "Plan" and not re.match(r"(?i)(built|stopped)\b", why):
        print(f'Begin with built or stopped, like: end {piece.id} "built, Doc-012 tells it"   or: end {piece.id} "stopped: it isn\'t needed anymore"')
        return 1
    built = piece.kind == "Plan" and re.match(r"(?i)built\b", why)
    if built and (approval(piece) or is_idea(piece)):
        print(f"{piece.id}  {piece.title}: {approval(piece) or 'still an idea'}.\nDid the owner say yes? Then write, for example:  Approved: yes, 27 December: \"good, do it\". If not, ask them first.")
        return 1
    if built and not steps(piece):
        print(f"{piece.id} has no steps that can be read, so nobody can see if it was built. Write them in the plan, like:\n\nSteps:\n  1. A button to pay.  Seen: clicked it, and the order was there\n\nIs it over without being built? Then say that, like: end {piece.id} \"stopped: it isn't needed anymore\"")
        return 1
    if built and command(project) and not passed(project):
        print("The tests didn't all pass yet for the code as it is now. First: test")
        return 1
    told = [project.pieces[w] for w in re.findall(r"Doc-\d+", why) if w in project.pieces and not project.pieces[w].archived]
    if built and told and not any(re.search(r"\w", d.text.partition("\n")[2]) for d in told):
        print(f"{told[0].id}  {told[0].title} is still empty. First write how it works now.")
        return 1
    if built and not told:
        print(f'Which doc tells how it works now? Name it, like: end {piece.id} "built, Doc-012 tells it"')
        return 1
    solved = piece.kind == "Issue" and not re.match(r"(?i)stopped\b", why)
    left = [f"  step {n}: {what} ({'not seen yet: ' + words if state == 'not seen yet' else 'somebody has it' if state == 'busy' else 'nobody wrote what they saw'})" for n, what, state, words in steps(piece) if state != "seen" and what] if built or solved else []
    if left:
        print(f"Not every step was seen, so it isn't {'built' if built else 'solved'} yet:\n" + "\n".join(left) + "\nDid you or the owner see it? Then write behind the step: Seen: and what. Doesn't it have to come anymore? Take the step out." + ("" if built else f'\nIs it over without being solved? Then say: end {piece.id} "stopped: ..."'))
        return 1
    if solved and re.match(r"(?i)(?:it(?:'s| is) )?(solved|repaired|fixed|done|resolved)\b", why):
        shown = [w for w in re.findall(r"(?:File|Block)-\d+", why) if w in project.pieces and project.is_test(project.pieces[w])]
        if not shown and len(why.split()) < 4:
            print(f'How do you know? Say what you saw, or name the test that catches it, like: end {piece.id} "solved: File-120 catches it"')
            return 1
        if shown and not passed(project):
            print("The tests didn't all pass yet for the code as it is now. First: test")
            return 1
    home = os.path.join(root, "Archive", piece.path)
    os.makedirs(os.path.dirname(home), exist_ok=True)
    text = project._text(piece.path).rstrip("\n") + f"\n\nEnded: {datetime.date.today().isoformat()}. {why}\n"
    with open(os.path.join(root, piece.path), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(os.path.join(root, piece.path), home)
    print(f"{piece.id}  {piece.title} has ended. It is kept in Archive.")
    left = names_in(Project(root), {piece.id, piece.title})
    if left:
        print("These still name it. Is what they say still true?\n" + "\n".join("  Project/" + l for l in left[:20]) + (f"\n  and {len(left) - 20} more: follow" if len(left) > 20 else ""))
    if built:
        print("Read the doc once more: does it tell what was really made, also where that is different from the plan? And does the vision still fit?")
    return 0
