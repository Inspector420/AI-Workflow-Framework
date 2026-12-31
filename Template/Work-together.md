# Work together: everybody has a copy, and one session takes the changes in

Read this when helpers or other people change something in the project too. It is the same way for agents and for people. Where a skill says that you record or save, here only the session that takes in does that.

| The session that takes in | Everybody else |
|---|---|
| gives out the steps, tells each one to read this, and is the only one that writes in the plan or issue: who has which one, since when, and where their copy is | takes one step, in a copy of the newest version, and keeps each piece that works there (with git: a commit) |
| talks with the owner, and is the only one that asks for a yes | stops and says so when something needs a yes |
| gives new IDs, records and saves, and changes what there is only one of, like the version of an app | says where a new ID is needed, runs `test`, but never `new`, `right`, `end`, `save` or `back` |
| checks each change itself, before it takes it in, and says why if it doesn't | hands in only what they made, never `Map.html` or `Project/.saves`, and says what they did, what they saw, and what to remember |

**One change at a time.** Take it in, look at what `follow` shows, test, record what they said, and save. Write in the plan who made it. Then the next one, so every change is a version of its own. Did somebody save in their copy? Take only what they made. Do two changes want opposite things? No tool sees that, so look yourself, and let the owner decide.

**How a change travels.** With git, everybody works in a branch of their own, and git joins them, also when two changed the same file in different spots. The join is one commit, with the new IDs already in it. What you record and save is the next, so that the join can be taken back alone. Without git, they hand in the changed files, and say from which version they started. Did the same file change since then? Then put in only their change, and never copy the file over. Nobody works directly in a folder that a cloud shares, because two that save at the same moment break it.

**Taking one change back.** With git, take back only that join. Without git, `back` brings back whole files, so look first who changed them later. Take out what was recorded with it too. Then `follow`, test and save.

**When other people join,** one person decides, and the preferences say who, and who takes in. Can't you tell who you are talking with? Ask, before you say what waits for the owner. A yes gets a name behind it. What somebody else wants from now on is a wish, until the one who decides says yes. Tell a new person in a few sentences what they can do: "You work in your own copy, so you can't break anything. You hand in what you made, in small pieces. (Name) decides what comes in, and you hear why if it doesn't. You can also just say what you wish, or what is wrong."
