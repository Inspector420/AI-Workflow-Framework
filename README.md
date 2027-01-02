# Workflow Framework: a project that remembers when working with AI

This framework tries to solve one problem: a new AI chat doesn't know what was done before, or why.

The solution is a folder that your project lives in. It keeps this knowledge separate from the work, but linked to it, so code, docs and tools stay clean and only show what is useful about them now. The AI gets clear steps to plan, build and maintain all of it, and every chat reads it and adds to it. You just talk, and you don't need to program.

The folder has three layers, Core, Template and Project. Each one uses the one before it, and the AI reads them in that order. This is the whole folder:

```
Your-project
├── AGENTS.md                 every new chat starts here
├── Map.html                  shows all of this in your browser
│
├── Core                      how a project remembers
│   ├── Structure             IDs, links and memory
│   └── Maintenance           checking what is linked after a change
│
├── Template                  the base procedures, the same for every project
│   ├── Skills                Explain, Plan, Build, Maintain, Optimize
│   ├── Flows                 Work with the owner, Look after the project
│   ├── Default-preferences   how you and the AI work together
│   ├── Good-work             how you know that something is well made
│   ├── What-goes-where       what gets written down, and where
│   ├── Work-together         for several people or chats on one project
│   └── Tools                 scripts that give IDs, check links and save
│
└── Project                   what you make
    ├── Docs                  Vision, Roadmap, Ideas, Plans, How-it-works, Issues
    ├── Code                  the app itself
    ├── Tools                 setup, scripts and tests
    ├── Memory                Rules, Lessons, History
    ├── Preferences           what you want different from the defaults
    ├── Skills, Flows         what only this project has
    └── Archive               what is done or over
```

## 1. Core: how a project remembers

The core tries to keep what is known easy to find, and true.

**Everything gets an ID.** Every folder and file that you work on gets one, and a block can too, which is one piece inside a file. The ID stays the same, so a thing can move or get a better name, and the links to it still work.

**Memory is knowledge about the content, kept separate from it.** The content is the code, docs and tools. Memory is stored as small files in the folder `Memory`, each with its own ID. There are three types:

- **A rule** is what should always be followed.
- **A lesson** is what a long search taught, made short.
- **History** is what happened, and why.

**Links connect the work to its memory.** Every folder, file or block can begin with a header that lists the IDs that count for it:

```
File-012          what this file is
Others count on:  what they need from it
Rules:            Rule-003    and its title
Lessons:          Lesson-008  and its title
History:          none
```

Each memory exists once, and any number of files can link to it. Every link can be followed in both directions: from a file to its memory, and from a memory to every file that uses it.

**There are two kinds of right, and the framework tries to keep both:**

- **Structure:** every ID exists, and every link leads to what it names. A tool checks this.
- **Meaning:** docs, plans and rules match the real code and what you want. The AI checks this, and asks you when it can't tell.

## 2. Template: the base procedures

The template is the same for every project. It has skills, and flows that use them. Your project can add its own of both.

### Skills: how to do one kind of work

| Skill | What it changes |
|---|---|
| **Explain** | nothing. It finds what is known, and tells you |
| **Plan** | what you want, until nobody has to guess |
| **Build** | what exists, one working step at a time |
| **Maintain** | what isn't right anymore, after something else changed |
| **Optimize** | how much there is to read. The memory and the work get simpler together, and everything still does the same |

### Flows: skills in a fixed order

| Flow | What it runs |
|---|---|
| **Work with the owner** | Plan, your yes, Build and Maintain for each step, then Optimize |
| **Look after the project** | Maintain, then Optimize, for the whole project |

You don't have to name a skill or a flow. You say what you want, and the AI should pick the right one.

### What else the template does

**It encourages planning before building.** A plan is a document in `Project/Docs` that says what gets built and in which steps, so you can correct it in words before there is any code. It is in `Ideas` until you say yes, and then in `Plans`. The instructions are in `Template/Skills/Plan.md`.

**It encourages modular code that grows horizontally.** Each module has one responsibility, and a new feature is a new module beside the others, so you and the AI can both picture the project and work on one part at a time. The instructions are in `Template/Good-work.md`.

**It sets default preferences.** `Template/Default-preferences.md` configures how you and the AI work together: how it answers, how much it asks, when it needs your yes. `Project/Preferences.md` overrides these defaults, and holds any other preference you have.

**It keeps every saved version.** Each save stores the project in `Project/.saves`, so the AI can bring back a file or folder as it was.

## 3. Project: what you make

**Project structure.** Every project has the same four main folders:

- **Docs** hold the plans, ideas and issues, and describe how the project works.
- **Code** is the app itself, or whatever the project makes.
- **Tools** are the technical setup: tests, build scripts, a local server, or a script that packs the app for uploading.
- **Memory** stores the core-level memories of this project: the rules, lessons and history about its docs, code and tools.

The docs are split once more, by what they tell:

```
Docs
├── Vision         what it should always be
├── Roadmap        what comes now, next and later
├── Ideas          what might be good
├── Plans          what you said yes to
├── How-it-works   how each part works now, and why
└── Issues         what is wrong, or not known yet
```

**The folders show the state by themselves.** What is in `Ideas` isn't agreed yet, what is in `Plans` is agreed, what is in `How-it-works` is built, and what is in `Archive` is over.

**What is special about your project stays in the Project folder.** So Core and Template can be replaced with a newer version.

## See it all in the map

`Map.html` shows your project the way the AI reads it. Open it from your project folder in your browser and leave it open: it updates itself after every save. In an AI chat it's a copy, so the AI sends a new one after each step.

**File tree.** The left side lists all folders and files in three colored layers, Project, Template and Core, so you see what belongs where. Small numbers mark the rules, lessons and history that are attached. The tree can be searched, show titles, and keep one folder open at a time.

**Content view.** The right side shows the file you open. Above it is everything the AI should read before it works on that file, in order, so you can scroll up and see what it knows.

**Context window.** The bar at the top shows how many tokens all of that takes, split by where it comes from, so you see when the AI has to read too much.

**Dependencies.** "What if this changes?" lists everything that links to the file, so you know what to check after a change.

![The map of a project: on the left the project, the template and the core, in the middle one open file with its rules and lessons, on the right how much an AI reads for it](Map-example.png)

## What it can't do

- **It doesn't work without you.** The framework is semi-automatic: it gives the AI a structure and steps to follow, but it won't organize your docs or keep the code growing in one direction by magic. You don't have to read code, but you do have to watch how things get planned and built, and say when it goes the wrong way.
- **It can be wrong.** The AI decides what to keep and what is true. It can choose badly, skip a step or forget a link. The tools find a broken link, but not a false sentence. So read what it tells you, and say when something isn't right.
- **It isn't for something small.** What you finish in one evening goes faster without it, because every new chat reads the framework first. It's meant for what grows over many chats.
- **It needs a good AI.** I made and tried it only with Claude.

## Begin

You need an AI that can change files on your computer, like Claude Code, which needs a paid plan. You also need Python 3, which is free.

1. Click **Code**, then **Download ZIP**, and unpack it.
2. Open the folder with your AI.
3. Say what you want to make. If you already have a project, say where it is, and the AI copies it in.

## Before you use it

- **It's my own project.** I give no support.
- **It's free for your own projects, but not for anything commercial.** All rights reserved, see `LICENSE`.
- **On GitHub, keep your project private,** because the framework is in it.
- **Passwords and keys go only into a file called `.env`.**
- **Only open projects from people you trust.** They can run programs on your computer.
- **Keep versions as you work.** Every save keeps the older one, but only inside the project folder, so it's lost if the folder is lost. Copy the whole folder at each step that matters, and put its version in the name.
- **For a newer framework,** download it and tell your AI to bring it in. It replaces `Core`, `Template`, `AGENTS.md`, `.gitignore` and `.gitattributes`, and keeps your own lines in `.gitignore`.

## Have fun building

The framework helps most when you stay curious about your own project. Take your time with the plans, ask the AI about everything you don't understand, and open the map now and then to see how it grows. I hope it helps you make something you're proud of.
