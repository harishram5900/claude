"""Exercise 1: write the loop inside every AI agent.

ask(messages)         sends the conversation to the model and returns a reply
reply.stop_reason     "tool_use" if it wants tools, "end_turn" if it is finished
reply.content         a list of blocks. Tool blocks have .type == "tool_use", .id, .name, .input
                      Text blocks have .type == "text" and .text
call(name, args)      runs a tool and returns its result as text

Steps:
  1. Start messages with the user's prompt:  {"role": "user", "content": prompt}
  2. Ask the model.
  3. If it is finished, return the text.
  4. Otherwise add its reply:  {"role": "assistant", "content": reply.content}
  5. Run EVERY tool it asked for. Put all results in ONE user message. Each result is
       {"type": "tool_result", "tool_use_id": block.id, "content": result}
  6. Go back to step 2, at most max_turns times. Then return any text you like.
"""


def agent_loop(ask, call, prompt, max_turns=10):
    raise NotImplementedError
