# Build: make what was planned, one working step at a time

**Begins with** a plan that the owner said yes to, even if that is one clear sentence, or with an issue that they want repaired.

Take one step. Write in the plan, or in the issue that you repair, that you have it, and since when. For example:

```
Steps:
  1. The button is in the shop.  Seen: clicked it on a phone, and the order was there
  2. Pay with a card.  Not seen yet: the owner has to pay once with a real card
  3. Send a receipt.  Busy since 27 December, 14:10 UTC
  4. Give money back.
```

A small issue needs no steps. There, one line is enough: `Busy since 27 December, 14:10 UTC`.

If you disappear, the next session sees where you were. If you find half a step of somebody who is gone, see first what of it works, and finish it.

Make it, as `../Good-work.md` describes. Use it, and see that it does what the plan says. Run `check` before `test`, because it is quick. Look at what it touches, record, and save. Then take the next step.

Before something goes online, a session that didn't build it tries it too. If nobody did, tell the owner. As long as people still use the old version, an issue says what is ready and waits to go online.

**Write what you saw, and not "done".** What only the owner can see or hear is "not seen yet", until they did.

If the plan turns out to be wrong, stop, and tell the owner what you would do instead.

**When something is broken,** make it happen again first. Find where it begins, and write a test that catches it. Then repair it there.

**Going back is a change too.** `back` shows the versions. Bring back only what was meant, and check what is linked. Why it went away becomes history, and the doc points to it, so nobody proposes the same thing again.

**Leaves behind** a step that works, with its docs and memory, and a plan that says how far it is.
