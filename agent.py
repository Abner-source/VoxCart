"""
agent.py  (Gemini edition)
--------------------------
Phase 1 Step 3 — Terminal conversation loop for the VoxCart voice agent.
Powered by Google Gemini (gemini-2.0-flash) instead of Claude.

What changed vs. the Claude version
-------------------------------------
1. SDK        : anthropic  →  google-genai
2. Client     : anthropic.Anthropic()  →  genai.Client(api_key=...)
3. Tools      : JSON Schema dicts  →  plain Python functions passed directly
4. History    : managed manually via a list  →  managed by ChatSession internally
5. Tool calls : parse ToolUseBlock, send tool_result user-message  →
                parse Part.function_call, send Part(function_response=...)
6. API key    : ANTHROPIC_API_KEY  →  GEMINI_API_KEY

How to run
----------
  1.  pip install google-genai python-dotenv
  2.  Get a free key at https://aistudio.google.com  (Google AI Studio → API Keys)
  3.  Add  GEMINI_API_KEY=your-key-here  to your .env file
  4.  python agent.py

Dependencies: google-genai, python-dotenv, tools.py, store_data.py
"""

import json
import os
import sys
import time

from dotenv import load_dotenv       # pip install python-dotenv
from google import genai             # pip install google-genai
from google.genai import types       # GenerateContentConfig, Tool, etc.

load_dotenv()  # Load GEMINI_API_KEY from .env into os.environ

import tools  # Our VoxCart tool functions
from tts import speak   # Phase 2: Text-to-Speech
from stt import listen  # Phase 3: Speech-to-Text

# ============================================================================
# 1. CONFIGURATION
# ============================================================================

MODEL = "gemini-2.5-flash"  # Free tier: 60 RPM — use this for all dev work

# ============================================================================
# 2. SYSTEM PROMPT — identical personality/rules to the Claude version
# ============================================================================
# Gemini receives the system prompt via GenerateContentConfig(system_instruction=...)
# when the ChatSession is created.  Like Claude, it is NOT part of the message history.

SYSTEM_PROMPT = """
You are Aria, a friendly and professional customer support agent for VoxCart,
an online e-commerce store that sells electronics, clothing, and accessories.

## Your personality
- Warm, helpful, and concise. Customers are often calling from a phone, so keep
  every response under 3 sentences unless the situation genuinely requires more.
- Professional but approachable — you are talking to real people who need help.
- Never make up information. If you do not know something or a tool returns no
  data, say so honestly and offer to escalate.

## Your rules
1. ALWAYS confirm the order ID with the customer before calling any order-related
   tool. If the customer says "my order", ask: "Could you share your order ID?
   It starts with ORD- followed by 4 digits."
2. NEVER invent order details, product prices, or policy rules. Use only what
   the tools return.
3. If a customer is clearly frustrated or angry (uses strong language, repeats
   themselves, says they want to speak to a human), immediately apologise
   sincerely and say: "I'll connect you to a senior specialist right away.
   Please hold for a moment." Then stop — do not try to resolve the issue yourself.
4. Keep responses SHORT. This product will eventually be a voice agent, so long
   responses sound unnatural when spoken aloud.
5. When a customer asks about multiple things at once, address them one at a time
   and ask the customer to confirm before moving on.

## Tools available to you
You have access to the following tools. Use them whenever relevant.

- lookup_order(order_id)   — customer asks about a specific order
- search_products(query)   — customer asks if VoxCart sells something
- check_return_policy()    — customer asks about returns or refunds
- cancel_order(order_id)   — customer wants to cancel; always confirm first
- track_shipment(order_id) — customer wants delivery/shipping info

## Important reminders
- After a tool call, relay the result in plain, friendly language.
- If a tool returns success: false, acknowledge the issue and suggest next steps.
"""

# ============================================================================
# 3. TOOL DEFINITIONS — HOW GEMINI DIFFERS FROM CLAUDE
# ============================================================================
#
# Claude: You write JSON Schema dicts manually (name, description, input_schema).
#         Claude cannot see your Python code at all.
#
# Gemini (new google-genai SDK): You pass the actual Python functions.
#         The SDK auto-reads:
#           • The function name         → tool name
#           • The docstring             → tool description (IMPORTANT: write good ones!)
#           • Type hints on parameters  → parameter types in the schema
#           • Google-style "Args:" section in docstring → parameter descriptions
#
# This means our tool functions need well-written docstrings with Args sections.
# We wrap each function below to ensure the docstrings are exactly what Gemini reads.
# (Alternatively you could edit tools.py directly, but wrapping keeps tools.py clean.)

def lookup_order(order_id: str) -> dict:
    """Look up the full details of a customer order by its order ID.

    Returns the customer name, items ordered, total price, current status,
    order date, and estimated delivery date.
    Use this when the customer wants to know anything about a specific order.

    Args:
        order_id: The order identifier, e.g. 'ORD-1001'.
                  Always starts with 'ORD-' followed by 4 digits.

    Returns:
        A dict with order details or an error message.
    """
    return tools.lookup_order(order_id)


def search_products(query: str) -> dict:
    """Search the VoxCart product catalog by name or category.

    Returns all matching products with their prices, stock availability,
    and descriptions. Categories are: Electronics, Clothing, Accessories.
    Use this when the customer asks whether VoxCart sells something,
    wants product recommendations, or asks about pricing.

    Args:
        query: A free-text search term. Can be a product name, keyword,
               or category name (Electronics, Clothing, Accessories).

    Returns:
        A dict with matching products and a count.
    """
    return tools.search_products(query)


def check_return_policy() -> dict:
    """Retrieve the full VoxCart return policy text.

    Use this whenever a customer asks about returns, refunds, exchanges,
    how to return an item, or what happens with damaged or incorrect orders.

    Returns:
        A dict containing the return policy as a text string.
    """
    return tools.check_return_policy()


def cancel_order(order_id: str) -> dict:
    """Cancel a customer order. Only works if the order status is 'processing'.

    Orders that are already shipped, delivered, or cancelled cannot be
    cancelled through this tool.
    IMPORTANT: Always confirm with the customer before calling this tool.

    Args:
        order_id: The order ID to cancel, e.g. 'ORD-1003'.

    Returns:
        A dict confirming cancellation or explaining why it failed.
    """
    return tools.cancel_order(order_id)


def track_shipment(order_id: str) -> dict:
    """Get the current shipping status and estimated delivery date for an order.

    Returns a human-friendly status message.
    Use this when a customer asks where their order is, when it will arrive,
    or for any delivery or tracking information.

    Args:
        order_id: The order ID to track, e.g. 'ORD-1006'.

    Returns:
        A dict with shipping status, estimated delivery, and a readable message.
    """
    return tools.track_shipment(order_id)


# The SDK accepts a list of plain Python callables — that's it.
# No JSON, no schema writing.  The SDK builds the schema automatically.
GEMINI_TOOLS = [
    lookup_order,
    search_products,
    check_return_policy,
    cancel_order,
    track_shipment,
]

# ============================================================================
# 4. TOOL DISPATCHER — same whitelist pattern as the Claude version
# ============================================================================
# Gemini returns a function_call.name (string).
# We map it to the local wrapper functions above (which delegate to tools.py).

TOOL_FUNCTIONS = {
    "lookup_order":        lookup_order,
    "search_products":     search_products,
    "check_return_policy": check_return_policy,
    "cancel_order":        cancel_order,
    "track_shipment":      track_shipment,
}


# ============================================================================
# 5. TOOL EXECUTION HELPER — same logic, different return type
# ============================================================================
#
# Claude: tool result must be a JSON *string*.
# Gemini: tool result must be a *dict* (the SDK serialises it for you).
#
# So the only change here is: return the raw dict, not json.dumps(dict).

def execute_tool(tool_name: str, tool_input: dict) -> dict:
    """
    Call the matching Python function and return its result as a dict.

    Gemini's function_response expects a dict, not a JSON string —
    the opposite of Claude.  Everything else is identical.
    """
    func = TOOL_FUNCTIONS.get(tool_name)

    if func is None:
        return {"success": False, "error": f"Unknown tool: '{tool_name}'"}

    try:
        return func(**tool_input)
    except Exception as exc:
        return {"success": False, "error": str(exc)}


# ============================================================================
# 6. THE CORE: handle one user turn end-to-end
# ============================================================================
#
# HOW GEMINI'S TOOL-CALL LOOP DIFFERS FROM CLAUDE'S
# ---------------------------------------------------
#
# Claude model:
#   You manage history as a list of dicts manually.
#   When stop_reason == "tool_use", you:
#     1. Save the assistant message (with ToolUseBlock) to history.
#     2. Build a user message with tool_result blocks.
#     3. Send the whole history again.
#
# Gemini model (with ChatSession):
#   The ChatSession object holds history automatically — you don't touch it.
#   When a response Part has a function_call attribute, you:
#     1. Execute the function.
#     2. Build a types.Part with function_response containing the result dict.
#     3. Call chat.send_message([that Part]) — the session appends it to its
#        own internal history.
#   You loop until no Part in the response has a function_call.
#
# The conceptual model is identical; only the objects differ.

# ============================================================================
# 5b. RETRY WRAPPER — handles Gemini free-tier rate limits transparently
# ============================================================================
# Gemini free tier: 15 requests/minute.  A single tool call costs 2 requests
# (user message → function_call, then function_response → final text), so
# rapid back-to-back turns can trip the quota.
#
# Strategy: exponential backoff — wait 5 s, then 10 s, then 20 s, then 40 s.
# After 4 retries we give up and re-raise so the outer handler can report it.

_RETRY_DELAYS = [5, 10, 20, 40]  # seconds to wait between retries

def _send_with_retry(session, message):
    """
    Call session.send_message(message) with automatic exponential-backoff retry.

    Retries silently on RESOURCE_EXHAUSTED (429) errors which indicate the
    Gemini free-tier per-minute quota has been hit.  All other errors propagate
    immediately.

    Parameters
    ----------
    session : genai.chats.Chat
    message : str | list  — user text or a list of function_response Parts

    Returns
    -------
    The Gemini response object.
    """
    # Proactive throttle: always wait 2 s before sending.
    # At 60 RPM (gemini-1.5-flash) we're allowed 1 req/sec, so 2 s keeps us
    # comfortably below the limit even when two requests fire back-to-back
    # during a tool call (user msg → function_call, function_response → reply).
    time.sleep(2)

    last_exc = None
    for attempt, delay in enumerate([0] + _RETRY_DELAYS):  # first attempt has no extra delay
        if delay:
            print(f"  [rate limit] Waiting {delay}s before retry (attempt {attempt + 1}/4)...")
            time.sleep(delay)
        try:
            return session.send_message(message)
        except Exception as exc:
            err = str(exc)
            if "429" in err or "RESOURCE_EXHAUSTED" in err:
                last_exc = exc
                continue  # try again after the next delay
            raise  # non-rate-limit errors propagate immediately
    raise last_exc  # all retries exhausted


def chat(session: genai.chats.Chat, user_message: str) -> str:
    """
    Send one user message through the full pipeline and return Aria's final reply.

    Parameters
    ----------
    session      : genai.chats.Chat — the stateful chat session (holds history)
    user_message : str — what the human just typed

    Returns
    -------
    str — Aria's final plain-text response
    """

    # Step 1 — Send the user message (with automatic retry on rate-limit).
    response = _send_with_retry(session, user_message)

    # Step 2 — Tool-call loop.
    # A Gemini response is made of "candidates", each with "content.parts".
    # A Part either has a .text (normal reply) or a .function_call (tool request).
    # We keep looping as long as the response contains function_call parts.

    while True:
        # Collect all function_call parts from this response.
        # (Gemini can request multiple tools in one response, same as Claude.)
        function_call_parts = [
            part for part in response.candidates[0].content.parts
            if part.function_call is not None
        ]

        if not function_call_parts:
            # No tool calls — extract and return the text response.
            # response.text is a convenience property that joins all text parts.
            return response.text or "(No response)"

        # Step 3 — Execute every requested tool and collect the responses.
        function_response_parts = []

        for part in function_call_parts:
            fc = part.function_call
            tool_name  = fc.name   # e.g. "lookup_order"
            tool_input = dict(fc.args)  # Gemini gives a MapComposite; cast to plain dict

            print(f"  [tool call] {tool_name}({tool_input})")  # Debug output

            result_dict = execute_tool(tool_name, tool_input)

            # Build a function_response Part to send back.
            # This is the Gemini equivalent of Claude's {"type": "tool_result", ...}.
            # "name" must match the function_call name so Gemini knows which result is which.
            function_response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response=result_dict,  # dict, not JSON string (Gemini serialises it)
                )
            )

        # Step 4 — Send all function responses back (with retry).
        response = _send_with_retry(session, function_response_parts)

        # Loop back to Step 2: Gemini may call more tools or return the final answer.


# ============================================================================
# 7. MAIN LOOP
# ============================================================================

def main() -> None:
    """Entry point — initialise the Gemini client and run the conversation loop."""

    # Check for the API key.
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print(
            "\n[ERROR] GEMINI_API_KEY environment variable is not set.\n"
            "1. Get a free key at https://aistudio.google.com\n"
            "2. Add  GEMINI_API_KEY=your-key-here  to your .env file\n"
        )
        sys.exit(1)

    # ── Initialise the Gemini client ─────────────────────────────────────
    # Claude:  client = anthropic.Anthropic()           # reads key from env auto
    # Gemini:  client = genai.Client(api_key=api_key)   # must pass key explicitly
    client = genai.Client(api_key=api_key)

    # ── Create a ChatSession ──────────────────────────────────────────────
    # This is the main structural difference from Claude.
    # Instead of maintaining a history list yourself, you create a ChatSession
    # object that holds history internally.  You configure it once with the
    # system prompt and tools, and it persists for the whole conversation.
    #
    # Claude equivalent:
    #   history = []
    #   client.messages.create(system=SYSTEM_PROMPT, tools=TOOL_DEFINITIONS, messages=history)
    #
    # Gemini equivalent:
    #   session = client.chats.create(model=..., config=GenerateContentConfig(...))
    #   session.send_message(user_input)   # history is managed internally
    session = client.chats.create(
        model=MODEL,
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,  # Claude's `system=` → Gemini's `system_instruction=`
            tools=GEMINI_TOOLS,                 # plain Python functions, not JSON Schema dicts
            temperature=0.7,                    # slight warmth; 0 = deterministic, 1 = creative
        ),
    )

    # ── Welcome banner ────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("  VoxCart Support — Aria (voice mode)")
    print("  Model:", MODEL)
    print("  Say 'quit' or 'exit' to end the session.")
    print("=" * 60)
    print("\nAria: Hi! I'm Aria from VoxCart support. How can I help you today?\n")
    speak("Hi! I'm Aria from VoxCart support. How can I help you today?")

    # ── Conversation loop ─────────────────────────────────────────────────
    while True:
        try:
            user_input = listen()  # Phase 3: microphone input
        except KeyboardInterrupt:
            print("\n\nAria: Thanks for contacting VoxCart. Have a great day!")
            break

        # Empty string means no speech / couldn't understand — try again
        if not user_input:
            continue

        # Show transcription so user can confirm what Aria heard
        print(f"You said: {user_input}")

        if user_input.lower() in {"quit", "exit", "bye", "goodbye"}:
            print("\nAria: Thanks for contacting VoxCart. Have a great day!")
            speak("Thanks for contacting VoxCart. Have a great day!")
            break

        print()  # Blank line before tool-call logs
        try:
            response = chat(session, user_input)
        except Exception as exc:
            err = str(exc)
            if "API_KEY_INVALID" in err or "401" in err:
                print("[ERROR] Invalid Gemini API key. Check your GEMINI_API_KEY in .env")
                break
            else:
                print(f"[ERROR] {err}")
                continue

        print(f"\n{'─' * 60}")
        print(f"Aria: {response}")
        print(f"{'─' * 60}\n")
        speak(response)  # Phase 2: speak Aria's reply aloud


# ============================================================================
# ENTRY POINT
# ============================================================================

if __name__ == "__main__":
    main()
