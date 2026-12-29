# What goes where: what you record, and in which form

What is wanted, what there is and what is known are kept apart, so nobody takes a plan for something that exists.

*Used by every skill, because each one ends with recording.*

| In the project | It tells |
|---|---|
| `Docs/Vision` | what it should always be |
| `Docs/How-it-works` | all parts in one list, and for each part a doc: how it works now, and the thinking behind it |
| `Docs/Roadmap` | which plan comes now, next and later |
| `Docs/Plans` | what was agreed, and how far each step is |
| `Docs/Ideas` | what might be good, in the owner's own words |
| `Docs/Issues` | what is wrong, or what nobody knows yet |
| `Memory` | rules, lessons and history |
| `Preferences` | how the owner likes to work, in every job |
| `Skills` | how one job is done here, like making the folder for uploading |
| `Flows` | several skills in an order, with the owner in between, like a whole release. How far one is, stands in an issue |
| `Code` | the work itself |
| `Tools` | what you need to run it and test it |
| `Archive` | what is built, solved or over. Nobody has to read it |

**Rules, lessons and history always have their own lines where the work is made:** in `Project/README.md` for what counts everywhere, in `Docs`, and in `Code` and `Tools` with everything in them. Then you see at once if there is nothing, or if nobody looked. Other folders only get them when there is something to say.

When a plan is built, a doc explains it, and the plan ends.

**Record what the next session would get wrong without it,** or would have to find out again. Nothing else. Do it at once, because saving can wait. Write with it when it can go, like "when a test catches this".

**What people or programs fill in themselves isn't part of the project,** like the orders of a shop. Keep it in a folder of its own, and write in the `_ABOUT.md` around it: `Made by a program: orders`. A single file can be named there too, and more names have commas between them. Then `save` leaves it out, and going back never touches it.

A doc says all of it in its first sentences, and never repeats the code. If only a few lines need to know it, a comment there is enough.

**For something that counts from now on, ask what it is about, and not how strong it sounds.** Take the first that fits:

- what you make has to work differently, like "a skipped song goes to the end": plan or build it. Its doc tells it, and a test watches it. Does it also count for what is made later, like "every page works on a phone"? Then it's a rule too
- only for a while: in the plan of that work, or else what fits below, with the day that it ends. Only for this moment: do it, and keep nothing
- "we don't need that": a decision. Keep it with its reason, where it was proposed
- how one job of this project is done, like uploading: a skill. "Never upload without a test" is a step of it, so it isn't a rule. Several jobs in an order: a flow
- what has to be right at every change, in the whole project or in one part: a rule. "Never change the design without asking me" is one too
- how the owner likes to work, in every job: a preference

**Point to it from the smallest location where it counts:** a file, a folder, `Code`, `Docs`, or the front of the project when it counts everywhere. Does it count in only a few? Then each of them points to it.

**Name a skill or a flow where its job begins.** Uploading begins with what the owner wants, so it is named at the front. Adding a new kind of message begins in the code, so it is named at that folder. Put the moment behind it: `(if you upload)`.

Is there something about this already? Then change that, and tell the owner what it replaces. Everything is written in one location, and the rest points to it.

Every plan says itself when it comes, and how far it is. An issue that can't wait, like when somebody can lose data or their account, says it too: `When: now`. Does the order matter? Put a number behind it, like `When: later 2`. The lowest comes first, and several can have the same. `save` makes the roadmap and the lists from that, so nobody has to keep them right by hand.
