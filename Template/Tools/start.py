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
save                           check the structure, and keep the whole project as a new version
back <version> <file>          bring a file back as it was. Without a file, it shows the versions

Also: check (what save checks, without saving), weight (where you have to read the most), map (makes Map.html again),
zip (everything in one file, to keep or to move), follow all (what nobody looked at for the longest time)"""


class Out:
    """Prints. When somebody only wanted the first lines, like with head, the rest of the words are dropped and the work goes on. Else a save could stop halfway."""
    def __init__(self, real):
        self.real = real

    def go_on(self, do, *words):
        try:
            return do(*words)
        except OSError:      # Windows gives it another name
            os.dup2(os.open(os.devnull, os.O_WRONLY), 1)

    def write(self, text):
        self.go_on(self.real.write, text)
        return len(text)

    def flush(self):
        self.go_on(self.real.flush)

    def __getattr__(self, name):
        return getattr(self.real, name)


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.path.insert(0, HERE)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.stdout = Out(sys.stdout or open(os.devnull, "w"))
    words = [w for w in sys.argv[1:] if w]
    if not words or words[0] not in TOOLS:
        print(HELP)
        sys.exit(1)
    root = os.path.join(os.path.dirname(os.path.dirname(HERE)), "Project")
    if not os.path.isdir(root):
        print("There is no folder Project beside Core and Template.")
        sys.exit(1)
    code = importlib.import_module("tool_" + TOOLS[words[0]]).run(root, words if TOOLS[words[0]] == "save" else words[1:]) or 0
    sys.stdout.flush()
    sys.exit(code)
