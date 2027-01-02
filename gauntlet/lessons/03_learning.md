# Lesson 3: how a network learns, and how ours cheated

A neural network is a big formula full of adjustable numbers called weights. Ours has 147,073. Training is:

1. Make a guess.
2. Measure how wrong it was. That number is the **loss**.
3. For every weight, work out: if I nudge this up, does the loss go up or down? That slope is the **gradient**.
4. Nudge every weight the helpful way. Repeat a few hundred times.

Step 3 is **backpropagation**. It is the chain rule, applied from the end of the formula back to the start. It is all
in `gauntlet/nano/engine.py`. Watch Andrej Karpathy's video "The spelled-out intro to neural networks and
backpropagation: building micrograd" alongside it.

## How ours cheated

Our first version got 100% on messages built from sentence patterns it had trained on. Then we tried new patterns. It
flagged **every** normal message as an attack. The numbers are in `data/first_attempt_metrics.json`.

It had seen only 26 normal sentences, so it learned "unfamiliar means attack". This is **overfitting**: memorising the
practice questions and failing the exam. Changing settings barely helped. What helped was better data: 12,617 real
messages from real people.

Honest numbers now: it catches 43% of attacks that real people wrote. A weak true number beats a perfect false one.

(One more piece of honesty. We saw the "new patterns" score once before we fixed the data, so that exam is slightly
spoiled. The real-people exam was opened once, at the end.)

**Exercise:** add a new operation in `exercises/ex3_backprop.py`, then run `python -m gauntlet check 3`.

**Then try:** run `python -m gauntlet train` and watch the loss fall. It replaces the saved model, and
`git checkout gauntlet/nano` brings the old one back.
