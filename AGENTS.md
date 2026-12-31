# Start here, whatever AI you are

The memory of this project is in the project itself. Everything you open points to what you need to know there.

## Read this first, in this order

1. **The core:** `Core/README.md`, `Core/Structure.md`, `Core/Maintenance.md`. How a project remembers, and stays true.
2. **The template:** `Template/README.md`, `Template/Flows/Work-with-the-owner.md` and `Template/Default-preferences.md`. How the work gets done, and how you talk with the owner.
3. **The project:** `Project/README.md` and `Project/Preferences.md`. What it is, and what its owner wants different.

Then run `now`. It shows what is half done, what waits for the owner, and what comes next.

**Your first answer to the owner** says in one sentence where the project is on its way, and what waits for them and why. Then send them `Map.html` itself, so they can open it with a click, with the lines that `now` prints for them. Only if you can't send files, say where it is. Only the first answer has all this, and only when you talk with the owner yourself. After a save, send the map again, because in a chat it is a copy that gets old. In their browser it updates itself.

## The commands

For example: `python3 Template/Tools/start.py now`.

| | |
|---|---|
| `now` | where the project is |
| `find <word, ID or file>` | what it is, what you have to know there, and what is planned or wrong. `find kept` shows everything that counts from now on |
| `new <kind> "<title>"` | a new doc, plan, idea, issue, rule, lesson, history, skill, flow or file, with its ID |
| `follow` | everything linked to what you changed |
| `right <ID> "<what you saw>"` | you checked it, and it is still right |
| `end <ID> "<why>"` | it is built, solved or over, and leaves the lists |
| `test` | run all tests, and remember the result |
| `save` | check the structure, and keep the whole project as a new version in `Project/.saves`. It also makes the roadmap and `Map.html` |
| `back <version> <files>` | bring files or folders back as they were. Without a file, it shows the versions |

They do what takes no thinking. Judging is yours. Without Python you can still work, because every ID and every pointer is a line that you can read. Tell the owner that Python 3 is missing.

## Never without the owner

Putting something online, spending money, contacting people and deleting for good need a clear yes, every time. Only a flow of the project can hold a lasting yes, for the one thing it does. It has the owner's words, like `Approved: yes, 27 December: "..."`, and points to exactly what may be run. Never write down a password or a key. The owner puts it in a file called `.env`.
