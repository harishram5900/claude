# Lesson 4: attention

"The lamp fell on the glass and **it** broke." What broke? To understand "it", you look back at other words. Attention
lets a network do that. Each word makes three lists of numbers:

- **Query:** what am I looking for?
- **Key:** what do I have to offer?
- **Value:** what do I pass on if you pick me?

Compare one word's query with every key. A good match gets a high weight. Mix the values using those weights.

Our scanner reads a whole message, so each word may look both ways. Models that *write*, like GPT and Claude, predict
the next word, so a word must not see the future. That one change is called a causal mask, and you will write it.

Read `attention` in `gauntlet/nano/model.py`. Then watch Karpathy's "Let's build GPT: from scratch, in code, spelled out".

**Exercise:** write it in `exercises/ex4_attention.py`, then run `python -m gauntlet check 4`.

**Explain it:** what would go wrong in training if a text-writing model could see the next word?
