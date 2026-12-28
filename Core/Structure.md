# Structure: locations, IDs, pointers and memory

Every location has an ID, and its pointers lead to the memory that counts there.

## Location: where something is

A location is a folder, a file, or a block inside a file, in every layer. Locations are inside each other. What counts for a folder counts for everything in it, so it is said once, at the folder.

Every location begins by telling about itself:

```
File-012  Pay with a bank
Others count on:  an answer: paid, not paid, or not known yet
Rules:            none
Lessons:          Lesson-004  The bank can answer late
History:          none
```

"None" means that somebody looked, and found nothing. As long as nobody did, it says "nobody looked yet". A folder can also say `How`, and that leads to the skill for the work in it.

## ID: a name that never changes

A file can move or get a better title, and everything still finds it. In a project it is a number with a title, like `File-012  Pay with a bank`. In the core and the template, the name of the file is the ID.

## Pointer: from one ID to another

A pointer leads to memory, or to another location. Follow it forward, and you know what counts here. Follow it backward, and you know who depends on this.

## Memory: what you can't see in the work itself

You work with AI, and no session remembers the one before it. Memory does. Then nothing has to be explained or found out twice.

- **A rule** is critical, and has to be followed at its location.
- **A lesson** is what a long search taught, made short.
- **History** is what happened and why. You open it when the lesson isn't enough.

For example: a bank answered late, and a customer paid twice. That became the lesson "The bank can answer late", and the file that asks the bank for money points to it. Half a year later a new session opens that file, and doesn't make the same mistake.

## Memory stands where it is needed

Point to it from the smallest location where it counts, so nobody reads it for nothing. If the whole folder needs it, move the pointer up to the folder. If only one block needs it, move it down to the block. Do that whenever you notice it. If it only counts sometimes, say when, behind the pointer: `(if you ask the bank)`.

Go on with `Maintenance.md`.
