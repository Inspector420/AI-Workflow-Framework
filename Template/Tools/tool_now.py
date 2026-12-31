# Now: where the project is. What is half done, what waits for the owner, what comes next, and what is wrong.
import os, re
from read_project import Project, approval, busy_with, is_empty, is_idea, steps
from tool_save import differences, doubts, far, last, should_know, versions
from tool_stamp import stamp
from tool_weight import heavy

WIDE = 22


def waiting(project):
    """What only the owner can do: say yes, look at it, or answer a question."""
    plans = [p for p in project.pieces.values() if p.kind == "Plan" and not p.archived]
    soon = project.roadmap()["Now"] + project.roadmap()["Next"]      # what comes later can wait
    order = {i: n for n, i in enumerate(soon)}      # what comes first stands first
    out = [f"{p.id}  {p.title}, step {n}: {words or what}" for p in sorted(project.pieces.values(), key=lambda p: order.get(p.id, len(order))) if p.kind in ("Plan", "Issue") and not p.archived for n, what, state, words in steps(p) if state == "not seen yet"]
    ready = [p for p in plans if is_idea(p) and any(what for _, what, _, _ in steps(p))]
    return out + [f"{p.id}  {p.title}: is this plan right, and may it be built?" for p in ready] + [f"{p.id}  {p.title}: may the rest be built? {approval(p).split(': ', 1)[-1]}" for p in plans if not is_idea(p) and approval(p) and p.id in soon]


def parts(project):
    """All parts of now: [(title, [rows])]. The map shows the same."""
    number = last(project)[0]
    plans = [p for p in project.pieces.values() if p.kind == "Plan" and not p.archived]
    issues = [p for p in project.pieces.values() if p.kind == "Issue" and not p.archived]      # a big issue can have steps too, just like a plan
    busy = [(p, n, what, words) for p in plans + issues for n, what, words in busy_with(p)]
    changed = [f"{i}  {title}: {what}" for i, what, _, title, _ in differences(project)] if number else []
    silent = [i for i, what, *_ in differences(project) if not (re.match("Plan-|Issue-|Idea-", i) and what != "gone")] if number else []      # a plan, issue or idea says itself what it is, also when somebody wrote in it
    unknown = ["not known. Something changed and isn't saved, and nobody wrote why. Wasn't it you? See what it does first, and put nothing back"] if silent else ["nothing, except what isn't saved yet"] if changed else ["nothing"]
    out = [("Half done", [f"{p.id}  {p.title}{f', step {n}: {what}' if n else ''}. Busy since {w}" for p, n, what, w in busy] + (unknown if silent and not busy else []) + [f"{i}  {project.pieces[i].title}: {far(project.pieces[i])}, and it says that it comes later" for i in project.roadmap()["Later"] if i not in [b[0].id for b in busy] and any(s[2] in ("seen", "not seen yet") for s in steps(project.pieces[i]))] or unknown)]
    out += [("Changed, not saved", changed)] if changed else []
    out.append(("Waits for the owner", waiting(project) or ["nothing"]))
    know = should_know(project)
    out += [("Owner should know", know)] if know else []
    road, rows = project.roadmap(), []
    for i in [i for i in road["Now"] + road["Next"] if i not in [p.id for p, n, *_ in busy if not n]]:
        p, todo = project.pieces[i], next(((n, what) for n, what, state, _ in steps(project.pieces[i]) if state == "open" and what), None)
        if todo:
            rows.append(f"{i}  {p.title}, step {todo[0]}: {todo[1]}")
        elif not [s for s in steps(p) if s[2] in ("busy", "not seen yet")]:
            rows.append(f"{i}  {p.title}" + (". Every step was seen working, so look once more and end it" if steps(p) else ""))
    ideas = [p for p in plans if is_idea(p)]
    later = [f"{i}  {project.pieces[i].title}" for i in road["Later"] if project.pieces[i].kind == "Plan"]      # an issue with a number is only in order, nobody agreed to it
    none = ["nothing, until the owner answers"] if waiting(project) else ["nothing now"] if later else ["nothing is agreed" + (f". There {'are' if len(ideas) > 1 else 'is'} {len(ideas)} idea{'s' * (len(ideas) > 1)}: find ideas" if ideas else "")]
    out.append(("Comes next", rows or none + (["Agreed for later: " + ", ".join(later[:3]) + (f", and {len(later) - 3} more" if len(later) > 3 else "")] if later else [])))
    turn = {i: n for n, i in enumerate(road["Later"])}      # who says when it comes, stands above the others
    wrong = sorted((p for p in issues if p.id not in road["Now"] + road["Next"] + [b[0].id for b in busy]), key=lambda p: turn.get(p.id, len(turn)))
    out += [("Wrong, or not known", [f"{p.id}  {p.title}" for p in wrong])] if wrong else []
    old = doubts(project) if number else {}
    out += [("Not checked yet", [f"{i}  {project.pieces[i].title}" for i in old])] if old else []
    big = heavy(project)
    return out + ([("Heavy to read", [f"{p.id}  {p.title}: about {n:,} tokens before you can change it" for n, p in big])] if big else [])


def saved(project):
    """Which version this is."""
    number, time = last(project)[:2]
    state = versions(project)[-1][2] if versions(project) else ""
    state += " (save says why)" if state == "not stable" else ""
    return (f"Version {number} of this project, {state}, saved {time}" if number else "Nothing was saved yet") + f". Framework {stamp(project)[0]}."


def started(project):
    """Is there anything yet?"""
    return not is_empty(project) or any(p.kind == "Plan" for p in project.pieces.values()) or any(f.startswith("Code/") and not f.endswith("_ABOUT.md") for f in project.files)


SAY = """
  Here is the map. In this chat it is a copy, so I send a new one after each step that I save.
  Or open Map.html from your project folder in your browser, and leave it open: there it updates itself.
  - "I use the browser": I stop sending the map here, also in new chats
  - "Send the map here again": I start again
  You can just talk, and I say what I did with it:
  - Ask anything: I answer, and change nothing
  - "Help me think about...": we look at it together, and nothing gets built
  - "I have an idea": I note it. "Let's plan it": we work it out. "Do it": I build it
  - "This is wrong": I note it, or repair it
  - "From now on": I remember it, and say for what it counts. "Forget that": I take it away
  - "Where are we?", "What did we agree?" or "Is everything still right?": I look, and tell you"""


def map_for_owner(root, project):
    """The map belongs in the first answer to the owner. It is made again when it is missing or older than the project."""
    from tool_map import make
    path, note = os.path.realpath(os.path.join(root, "..", "Map.html")), ""
    if not os.path.exists(path) or last(project)[0] and differences(project):
        try:
            make(root)
        except OSError:
            note = " (It could not be made again, so it can be older than the project.)"
    print(f"\nThe map: {path}{note}\nSend the file itself to the owner in your first answer, with these lines. After a save, send only the file again. You can't send files? Then say where it is, and leave out what is about sending. Do they say that they use the browser? Then it is a preference of the project: `| The map | only in the browser |`. From then on send no map, not even in the first answer. Do they want it in the chat again? Then take that line away, and send it. Do the preferences of the project say that they want the map only when they ask? Then leave both out, and give them once to somebody new.\n{SAY}")


def run(root, words):
    project = Project(root)
    if not started(project):
        print(f"This project is still empty. Ask the owner what they want to make. Project/README.md says how it begins.\n\n{saved(project)}")
        map_for_owner(root, project)
        return 0
    print("The front of this project isn't written yet. Project/README.md says what belongs there.\n" if is_empty(project) else project.readme.split("\n")[0].lstrip("# ").strip() + "\n")
    for title, rows in parts(project):
        for n, row in enumerate(rows[:5] + ([f"and {len(rows) - 5} more"] if len(rows) > 5 else [])):
            print((title if n == 0 else "").ljust(WIDE) + row)
    if should_know(project):
        print("\nThe owner should know what changed there in the last week. Can't you see that they do? Tell them in a sentence, also the yes that stands beside it.")
    print("\n" + saved(project) + (" What to check: follow" if last(project)[0] and doubts(project) else ""))
    map_for_owner(root, project)
    return 0
