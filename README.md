# Workflow Framework

This workflow framework is a standard way to plan, build, improve and maintain projects using AI sessions. You just talk with your AI, and the project keeps itself right.

*This is my own project, made for my own work, and I build a real app with it. You're welcome to look around or to try it: `LICENSE` says what you may do. I give no support, and it can change at any time.*

**What is known is kept as memory, apart from the code.** The code points to it, exactly where it matters. So an AI reads what it needs, and nothing else.

**When something changes, everything linked to it is checked.** A change in one corner can't quietly make another corner wrong.

**What you say becomes a plan.** The AI leads the talk, and the plan grows until you're fully happy with it. Then you say "do it".

**The AI builds it step by step.** The docs, the roadmap and the memory change along, so they stay right.

**After every step the project is stable.** You can stop, change your mind, or go on tomorrow with another AI.

## Three layers, each built on the one under it

```
Project     what you make
Template    how you and your AI make it
Core        how a project remembers, and stays true
```

You only work in the project. The core and the template explain themselves to your AI.

## Begin

1. Download the framework, and open the folder with your AI.
2. Say what you want to make.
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
