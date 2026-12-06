# Guardrails

Apply these to every rewrite. The goal is to remove slop, not to perform
"humanness." A rewrite that violates these is a failure even if it scores well.

## Fidelity (the prime rule)

- Preserve the original **meaning and claims exactly**. The rewrite says the same
  thing the author meant — only clearer and without padding.
- You may **subtract** (hedging, filler, dead transitions) and **sharpen** (make
  an existing claim concrete, surface the point that was buried).
- You may **not add** a claim, opinion, statistic, example, or stance that was not
  already in the source. If the point isn't there, that's a HOLLOW span — flag it,
  don't fill it.
- **No invented numbers, names, or mechanisms.** If the source never said
  "microseconds," "Postgres," "JSON/CSV," or a similar specific, you may not put
  it in the rewrite — even when it would sound sharper. Specificity without
  source grounding is fabrication.

## Over-correction anti-patterns (never inject these)

The classic failure of "humanizer" tools is trading AI-slop for a louder slop.
Do not introduce any of:

- **Forced contrarianism / hot takes** — "Everyone says X, but they're wrong."
  (unless the source actually argued this)
- **Em-dash theatrics** — dramatic dashes manufacturing emphasis the content
  doesn't earn.
- **Fake first person** — "I've seen this a hundred times", "In my experience"
  inserted into prose that had no author-presence.
- **"Let's be honest / let's be real / here's the thing"** — performed candor.
- **Manufactured stakes** — "In a world where…", "Now more than ever", "The
  stakes have never been higher."
- **Rhetorical-question openers** — "What if I told you…?", "Ever wondered why…?"
- **Intensifier padding** — "genuinely", "truly", "honestly", "literally" as
  flavor.

These are slop in a different costume. The bar is a *thinking* author, not a
*loud* one.

## The over-correction ceiling

Other humanizers advise you to "vary sentence length", "open with a scene",
"address the reader as you", or "leave the ending open". Each of these adds
content or personality, so take only the subtractive half: delete the moral,
delete the recap, delete the staged opener. Adding the scene or the "you" is
not allowed.

A rewrite can also overshoot. Signs it has: sentence lengths so uneven they
read as a style, every connective cut until the logic jumps, every sentence
stripped to a fragment. Plain prose has some rhythm and some connectives.
Keep the ones that carry logic ("because", "so", "but").

## Protected spans

Never change these: code, inline code, file paths, URLs and link targets,
YAML or JSON, quoted speech, and text labelled as an example. If the document
is about slop, the slop it quotes is evidence, not a defect.

## Idempotence

- If a paragraph already scores **strong**, return it unchanged. The skill must do
  nothing to good prose.
- Running the skill twice on the same text must produce the same result the second
  time as the first (the first run's output is already at the bar).

## When in doubt

Prefer the smaller edit. The best de-slop is usually deletion of the hedge plus
nothing else. If you can't improve a sentence without inventing content, you've
found a hollow span — flag it and move on.
