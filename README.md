# Workflow Framework

This is a folder that your project lives in. It teaches an AI how to plan, build, improve and maintain that project with you, and how to remember what it learns. You just talk.

**The AI loads only what counts.** A new chat doesn't know what the last one did, and an AI can only hold so much at once: its context. Here it loads how to work, the part it works on, and what is linked to that part. The rest stays closed. So most of its context is free for the work itself, also when your project grows.

**Memory is kept apart, so code and docs stay clean.** Rules, lessons, and why something was decided have a folder of their own, each in its own small file. Code and docs only point to them.

**The AI organizes and maintains that memory as you go.** It records what you decide and what it learns, links it to where it counts, corrects it when something changes, and makes it simpler over time.

**What you say becomes a plan.** When you say "do it", the AI builds it step by step. After every step the project is stable. You can stop, change your mind, or go on tomorrow in a new chat.

**You can make it yours.** Say how you like to work, and it becomes a preference. Your project can also have its own skills, each for one job, and its own flows, which put several jobs in an order, like a release.

**You can see all of it in the map.** Open `Map.html` in your browser and click on anything. You can read it, and you see what an AI loads before it works there, about how many tokens that is, and what a change would touch. This is the map of an invented tea shop:

![The map of an invented tea shop: one file is open, with the lesson that counts there and the tokens that an AI needs to work on it](Map-example.png)

## What this folder is

The framework is a folder, and your project lives inside it. Open it with an AI, and it starts itself from `AGENTS.md`: the AI learns the core, then the template, then your project. The files are written in the order that an AI needs them. So an AI that has never seen your project knows how to work in it, just by reading them first.

Each layer is there because of the one under it. Read it from the bottom:

```
PROJECT     what you make, in a shape that the workflows can maintain
               ^  is maintained by
TEMPLATE    workflows:   from your first words to finished work
               ^  are chained from
            procedures:  explain, plan, build, maintain, optimize
               ^  are made from
CORE        primitives:  locations, IDs, pointers, memory, maintenance
```

### Core: the primitives and the structure

Primitives are the few basic things that all the rest is made of. It's like the file system of a computer, but everything also knows what it's connected to.

- **Locations:** every folder, file or block inside a file. Each has an ID that stays the same when it moves.
- **Pointers:** they link a location to others, and to the memory that counts there.
- **Memory:** what you can't see in the work itself. Rules, lessons, and what happened and why.
- **Maintenance:** when one thing changes, everything linked to it is checked. Do the pointers still lead to the right thing? And is what they lead to still true?

The core does no work by itself. It says what the layers above can do with it: make all the basic procedures from these primitives, and polish them into real workflows. Then a whole project can be maintained.

### Template: that made real

- **The procedures** are explain, plan, build, maintain and optimize. In the files they're called skills. Each one works by itself, and ends where another can begin.
- **The workflows** chain them from beginning to end. In the files they're called flows. One goes from anything you say to finished work. The other looks after the whole project when nothing new is wanted.
- **The manners** say how the AI behaves with you: how it leads the talk, gives advice, and waits for your yes. Because a human just talks and changes their mind, while the AI has to keep all of this working.

### Project: shaped so that all of this can work

The procedures have to know where everything is, and what belongs together. That's why a project is organized like this, and why all of it is maintained:

- **Docs** have a fixed structure. What you want, how it works now, what is planned, what is only an idea and what is wrong are kept apart. So nobody takes a plan for something that exists, and the AI knows which doc to correct.
- **Code** is what you make. It says what others count on, and points to what you have to know there. So the AI knows what to read before a change, and what to check after it.
- **Tools** run and test the project. They're linked and maintained in the same way as the code.
- **Memory** has its own folder, and each memory is its own file. The code points to it instead of holding it. So it's loaded where it counts, and nowhere else.
- **Skills and flows** are here if your project ever needs its own, apart from those of the framework.
- **Archive** is for docs, plans and memory that did their job or were replaced. The AI moves them here on purpose, so they stop taking context. They aren't deleted, but you can do that.

### Why it can grow, and stay that way

The framework encourages code and docs in modules, side by side: something new comes beside the rest. That fits it by nature, because a module is a location, and its pointers say what it's linked to. So an AI can load one module with what is linked to it, and leave the rest closed.

Memory is optimized over time too. A long history becomes a short lesson, and a lesson that a test can catch becomes a test. So what an AI has to read for one change is meant to stay small.

You can see it in `Map.html`: click on something, and it shows what an AI reads from the core down to there, and about how many tokens that is.

## Begin

*This is my own project, made for my own work, and I build a real app with it. You're welcome to look around or to try it: `LICENSE` says what you may do. I give no support, and it can change at any time.*

1. Download the framework, and open the folder with your AI.
2. Say what you want to make. Do you already have a project? Give it to your AI, and it brings it into the folder.
3. Open `Map.html` whenever you want to look around. You can follow everything there, and see what a change would touch.

An AI agent can find its way by itself. It begins in `AGENTS.md`. So far it was made and tried with Claude.

## Make it yours

It works without any setting. If you want something different, say so, and it's kept as a preference of your project. A project can also have its own skills and flows, like releasing.

The framework has its own version, and your project has its own version. For a newer framework, first save. Then replace `Core`, `Template`, `AGENTS.md` and `.gitignore`, and save again. Did you add lines to `.gitignore`? Then keep those. If it says that the version isn't stable, run the tests once more.

You can use git for your project as you're used to. Keep that repository private, because the framework is in it.

Passwords and keys go in a file called `.env`, or with a name before it, like `prod.env`. Those files and all logs stay out of git, out of the saved versions and out of the zip. Did a key get in somewhere else by mistake? Then make a new one.

Only open a project from somebody you trust, because `test` runs commands that are written in it.

## Read more

| | |
|---|---|
| The idea | `Core/README.md` |
| The way of working | `Template/README.md` |
| Preferences | `Template/Default-preferences.md` |
| Your project | `Project/README.md` |
| All of it, to click through | `Map.html` |

## License

All rights reserved. See `LICENSE`.
