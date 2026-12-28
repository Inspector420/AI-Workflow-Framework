# Start: runs one of the commands on the project, like: python3 Template/Tools/start.py now
import importlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = {"now": "now", "find": "find", "new": "new", "follow": "save", "right": "save", "end": "end", "save": "save", "back": "save",
         "test": "test", "check": "check", "map": "map", "weight": "weight", "zip": "zip", "stamp": "stamp"}
HELP = """now                            where the project is
find <word, ID or file>        what it is, what you have to know there, and what is planned or wrong
new <kind> "<title>"           a new doc, plan, idea, issue, rule, lesson, history, skill or flow, with its ID
follow                         everything linked to what you changed. With an ID: what would be linked to it
right <ID> "<what you saw>"    you checked it, and it is still right
end <ID> "<why>"               it is built, solved or over, and leaves the lists
test                           run all tests, and remember the result
save                           check the machinery, and keep the whole project as a new version
back <version> <file>          bring a file back as it was. Without a file, it shows the versions

Also: check (what save checks, without saving), weight (where you have to read the most), map (makes Map.html again),
zip (everything in one file, to give away), follow all (what nobody looked at for the longest time)"""

if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, HERE)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    words = [w for w in sys.argv[1:] if w]
    if not words or words[0] not in TOOLS:
        print(HELP)
        sys.exit(1)
    root = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Project")
    if not os.path.isdir(root):
        print("There is no folder Project beside Core and Template.")
        sys.exit(1)
    try:
        code = importlib.import_module("tool_" + TOOLS[words[0]]).run(root, words if TOOLS[words[0]] == "save" else words[1:]) or 0
        sys.stdout.flush()
    except BrokenPipeError:      # someone only wanted the first lines
        os.dup2(os.open(os.devnull, os.O_WRONLY), 1)
        code = 0
    sys.exit(code)
