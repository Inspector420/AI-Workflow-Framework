# Test: starts the tests of the project, and remembers the result. So "passed" means that they really ran, for
# the code as it is now. The project says how to start them, in Tools/_ABOUT.md behind "All tests:".
import datetime, hashlib, os, re, signal, subprocess, sys, threading
from read_project import RESULTS, Project, who_is_here
from tool_save import app_code
from tool_follow import tests_of

HOME, ALL, SOME, WHERE = "Tools/_ABOUT.md", "All tests", "Some tests", "AI side"
MINUTES = 30      # after that, a test hangs
NOTHING = "\nNOTHING WAS TESTED, so nothing is saved. That says nothing about the work. Do first what stands above."
READY, LOG, OWNER = "First time", "What the owner ran", "owner's computer"


def results(project):
    """Every result: [time, pass or fail, where, what, code of the app]."""
    return [r for r in (line.split("\t") for line in (project._text(RESULTS) or "").split("\n")) if len(r) == 5]


def last_results(project):
    """The last result of each place."""
    return {r[2]: r for r in results(project)}


def passed(project):
    """Did a tool see all tests pass, for the code as it is now? What a person typed does not count here."""
    return any(r[1] == "pass" for r in here_results(project)) and not wrong_at(project)


def here_results(project):
    """The last result of each place, only for the code as it is now."""
    return [r for r in last_results(project).values() if r[3] == "all tests" and r[4] == app_code(project) + ("" if r[2] == OWNER else ":" + by(project))]


def wrong_at(project):
    """Where they went wrong, for the code as it is now. Good in one place doesn't take that away."""
    return [r[2] for r in here_results(project) if r[1] == "fail"]


def by(project):
    """A short code for the command that runs all tests. With another command, an old "good" says nothing."""
    return hashlib.sha256(command(project).encode()).hexdigest()[:8]


def save(project, good, where, what):
    """Writes one result, with the code of the app as it is now. Gives back the time."""
    time = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    os.makedirs(os.path.dirname(os.path.join(project.root, *RESULTS.split("/"))), exist_ok=True)      # in a new project the folder is not there yet
    with open(os.path.join(project.root, *RESULTS.split("/")), "a", encoding="utf-8", newline="\n") as f:
        f.write("\t".join((time, good, where, what, app_code(project) + ("" if where == OWNER else ":" + by(project)))) + "\n")
    return time


def command(project, name=ALL):
    """What stands behind "All tests:", up to two spaces. Empty when nobody made it yet, or it says "nothing"."""
    line = re.search(rf"(?m)^{name}:[ ]*(\S.*?)(?=  |[ ]*$)", project._text(HOME) or "")
    return line.group(1) if line and not re.match(r"not made yet|one command that|nothing\b", line.group(1)) else ""


def missing(project):
    """Is there an app, and no way to test it?"""
    return not command(project) and any(p.kind == "File" and p.path.startswith("Code/") and p.text for p in project.pieces.values())


def any_test(project, line):
    """Is there a test? A file that only starts them, like run-tests or test_all, is not one, unless it says itself what it tests."""
    files = [f for f in project.files if f.startswith(("Code/", "Tools/")) and re.search(r"test|spec", f.split("/", 1)[-1].replace("Tests/", ""), re.I) and not f.endswith((".md", ".txt", ".json"))]
    files = [f for f in files if (project._text(f) or "").strip()]
    return any(f not in line or not re.search(r"(?i)^(run|start|all)[-_. ]?(all[-_. ]?)?(tests?|specs?)\b|[-_. ](run|all)([-_. ]|$)", os.path.basename(f)) or re.search(r"(?m)^\W*Tests:", project._text(f) or "") for f in files)


def by_owner(project):
    """Saves the run that the owner started. The test command of the project wrote it down, with the code of what it tested."""
    path = command(project, LOG)
    text = (project._text(path) or "") if path else ""
    seal, went = re.search(r"(?m)^Seal: (\w+)", text), re.search(r"(?m)^Result: (pass|fail)", text)
    if not seal or not went:
        print("There is no run of the owner that a tool can read." + (f" It should be in {path}, with a line Seal: and a line Result:" if path else f' Say where it is in Project/{HOME}, behind "{LOG}:"'))
        return 1
    if seal.group(1) != project.seal():
        print("The owner ran the tests, but for other code than what is here now. So this is not saved. The owner has to run them again.")
        return 1
    save(project, went.group(1), OWNER, "all tests")
    print(f"The owner's run {'passed' if went.group(1) == 'pass' else 'WENT WRONG'}, for exactly this code. Saved.")
    return 0 if went.group(1) == "pass" else 1


def start(root, line, files=(), minutes=MINUTES):
    """Runs it, shows what it says, and gives back if it went well, or None when it says itself that nothing was tested. It gets no keyboard, so it cannot wait for somebody to type."""
    line = re.sub(r"^python3?(?= )", lambda m: f'"{sys.executable}"', line)      # on Windows, Python has another name
    line += "".join(f' "{f}"' for f in files)
    print(line + "\n", flush=True)
    run = subprocess.Popen(line, shell=True, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **({} if os.name == "nt" else {"start_new_session": True}))
    late, told = [], []

    def stop():      # a test that hangs would keep everybody waiting forever
        late.append(1)
        if os.name == "nt":
            subprocess.run(f"taskkill /F /T /PID {run.pid}", shell=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(run.pid, signal.SIGKILL)

    clock = threading.Timer(minutes * 60, stop)
    clock.daemon = True
    clock.start()
    try:
        for part in run.stdout:
            print(part.decode("utf-8", errors="replace"), end="", flush=True)
            told.append(part) if re.match(rb"(?i)\W*(?:wrong\W+)?(?:nothing (?:is|was) tested|not tested)\b", part) else None
        good = run.wait() == 0
    finally:
        clock.cancel()
    if late:
        print(f"\nStopped after {minutes} minutes. Does a test hang? Do they really need longer? Then say it in Project/Preferences.md, like: How long tests may take: 60 minutes")
    return None if told and not good and not late else good and not late


def run(root, words):
    project = Project(root)
    line, ready, limit = command(project), command(project, READY), min(max(project.prefer("how long tests may take|minutes for the tests", MINUTES), 1), 120)
    help = f"\nIs this the first time in this copy? Then first, in the folder Project: {ready}" if ready else ""
    if words == ["seal"]:
        print(project.seal())
        return 0
    if words == ["owner"]:
        return by_owner(project)
    if not line:
        print(f'Nobody made a command yet that runs all tests. Make it, and write it in Project/{HOME}, behind "{ALL}:".')
        return 1
    ids = [p.id for p in [project.find(w) for w in words] if p]
    if len(ids) != len(words):
        print("Use: test, for all tests. Or give the IDs of what you changed, like: test Block-012")
        return 1
    if ids:
        who_is_here(project, ids)
        ids = [project.page(project.pieces[i]).id if project.pieces[i].path.startswith("Code/") else i for i in ids]      # a block can break the rest of its file
        paths = dict.fromkeys(project.pieces[t].path for t in tests_of(project, ids))
        files = [p for p in paths if re.search(r"test|spec", os.path.basename(p), re.I) and p not in line]
        some = command(project, SOME)
        if not files and paths:      # the command for all tests already names them
            some = ""
        elif not files:
            print("No test points to that, or loads it. So write one, or run all tests with: test")
            return 1
        if some:
            good = start(root, some, files, limit)
            if good is None:
                print(NOTHING + help)
                return 1
            print(f"\n{'Good' if good else 'WRONG'}: {len(files)} file{'' if len(files) == 1 else 's'} with tests. This is not saved, because only a run of all tests says that everything works." + ("" if good else help))
            return 0 if good else 1
        print("These tests are part of the command for all tests, so here are all of them." if not files else "This project cannot run only some tests, so here are all of them.")
    if not any_test(project, line):
        save(project, "fail", WHERE, "all tests")
        print(f"WRONG. There is no test at all, so nothing can be good. A test is a file in Project/Tools or Project/Code with test or spec in its name. Is it the file that you start? Then write in it what it tests, like: Tests: Block-001  Pay with a bank")
        return 1
    before, went = app_code(project), max((r[0] for r in results(project) if r[1] == "pass" and r[3] == "all tests" and r[4].split(":")[0] == app_code(project)), default="")
    good = start(root, line, minutes=limit)
    if good is None:
        print(NOTHING + help)
        return 1
    if app_code(Project(root)) != before:
        print("\nThe code or its tools changed while the tests ran, so this result is not saved. Run them again.")
        return 1
    save(project, "pass" if good else "fail", WHERE, "all tests")
    if went and not good:
        print(f"\nWRONG, and saved. But the same code passed all tests on {went}. So look first at this computer, at what else changed, like the command for the tests, or at a test that only goes wrong sometimes. That is a mistake too." + help)
        return 1
    print("\n" + ("Good: all tests. " if good else "WRONG. Is the work wrong, or did the owner want something else than the test says? Correct that one, and run them again. Not now? Then record it as an issue. ") + "The result is saved." + ("" if good else help))
    return 0 if good else 1
