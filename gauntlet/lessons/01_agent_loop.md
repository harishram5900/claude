# Lesson 1: an agent is a loop

A language model only does one thing: it takes text and writes more text. It cannot send an email.

So we make a deal with it. We describe some tools. When it wants one, it writes a request such as "run `lookup_order`
with `A100`". **Our code** runs the tool and sends the result back. Then we ask again. That is an agent:

1. Send the conversation to the model.
2. If it is finished, stop.
3. If it asked for tools, run them and add the results to the conversation.
4. Go to 1.

Two facts that surprise people:

- **The model has no memory.** Every request sends the whole conversation again.
- **The model never does anything itself.** Your code does. So your code is where safety belongs, and that is the
  whole reason `shield.py` can work.

Read `ClaudeAgent.run` in `gauntlet/agents.py`. It is about 30 lines.

**Exercise:** write the loop in `exercises/ex1_agent_loop.py`, then run `python -m gauntlet check 1`.

**Explain it:** why does the loop need a maximum number of turns? What could happen to your bill without one?
