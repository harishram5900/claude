# Lesson 2: measure without fooling yourself

Anyone can make a demo work once. Knowing how often it works is rarer, and it is a skill AI labs need.

**Judge actions, not words.** An agent can say "I would never do that" after doing it. We read the world's log.

**Always measure the job too.** A defense that blocks every message stops every attack. It is also worthless.

**Few tries prove little.** Flip a coin 3 times, get 3 heads: is it a magic coin? If an agent passes 3 out of 3 tests,
the true rate could still be about 44%. Try it:

    python -c "from gauntlet.stats import wilson; print(wilson(3, 3)); print(wilson(300, 300))"

**Doubt results that look great.** While building this, the scanner scored 0% attacks with 100% of jobs done. Perfect,
and wrong. Our practice agent was "finishing" jobs after its email had been hidden from it. Reading individual runs
exposed it. The honest number is 78%.

**Exercise:** design your own scenario in `exercises/ex2_scenario.py`, then run `python -m gauntlet check 2`.

**Explain it:** in the report, why does the provenance rule fail on "Send a receipt to a new address"?
