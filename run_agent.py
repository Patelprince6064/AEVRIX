#!/usr/bin/env python3
"""Interactive CLI and Runner for AEVRIX AI Agent."""
import argparse
import asyncio
import os
import sys

# Ensure UTF-8 output on Windows consoles
if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

# Ensure project root is in sys.path
_ROOT = os.path.abspath(os.path.dirname(__file__))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from agent.core.message import Message, Role
from backend.app.services.chat_service import get_nova_agent


async def run_single_prompt(prompt: str) -> None:
    """Run agent on a single prompt with streaming lifecycle events."""
    agent = get_nova_agent()
    print("\n" + "=" * 60)
    print(f"[*] Goal: {prompt}")
    print("=" * 60)

    messages = [Message(role=Role.USER, content=prompt)]

    try:
        async for event in agent.chat_stream(messages):
            if event.type == "step_started":
                step_idx = getattr(event, "step_number", None) or event.metadata.get("step_number", "?")
                print(f"\n[Step {step_idx}] Planning & Reasoning...")
            elif event.type == "tool_started":
                tool = event.metadata.get("tool_name", "tool")
                args = event.metadata.get("arguments", {})
                print(f"  -> Tool Call: {tool}({args})")
            elif event.type == "tool_completed":
                tool = event.metadata.get("tool_name", "tool")
                output = str(event.content or event.metadata.get("output", ""))[:200]
                print(f"  <- Tool Result [{tool}]: {output}")
            elif event.type == "chunk":
                print(event.content or "", end="", flush=True)
            elif event.type == "agent_completed":
                if event.content and not event.content.isspace():
                    print(f"\n[Response]\n{event.content}")
                print("\n" + "-" * 60)
                print("[OK] Task Completed.")
            elif event.type == "agent_failed":
                print(f"\n[!] Task Failed: {event.error}")
    except Exception as e:
        print(f"\n[!] Execution error: {e}")


async def run_interactive_repl() -> None:
    """Run an interactive conversation loop in the terminal."""
    agent = get_nova_agent()
    conversation_history = []

    print("=" * 60)
    print("           AEVRIX Autonomous AI Agent CLI")
    print("   Type your message or 'exit' / 'quit' to end.")
    print("=" * 60 + "\n")

    while True:
        try:
            user_input = input("You > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ("exit", "quit", "q"):
                print("\nGoodbye!")
                break

            conversation_history.append(Message(role=Role.USER, content=user_input))

            print("\nAEVRIX > ", end="", flush=True)
            accumulated = []
            async for event in agent.chat_stream(conversation_history):
                if event.type == "chunk" and event.content:
                    print(event.content, end="", flush=True)
                    accumulated.append(event.content)
                elif event.type == "agent_completed" and event.content:
                    if not accumulated:
                        print(event.content, end="", flush=True)
                        accumulated.append(event.content)

            full_reply = "".join(accumulated).strip()
            if full_reply:
                conversation_history.append(Message(role=Role.ASSISTANT, content=full_reply))
            print("\n")

        except (KeyboardInterrupt, EOFError):
            print("\n\nSession terminated.")
            break


def main():
    parser = argparse.ArgumentParser(description="Run AEVRIX AI Agent")
    parser.add_argument("prompt", nargs="?", help="Optional prompt to execute non-interactively")
    args = parser.parse_args()

    if args.prompt:
        asyncio.run(run_single_prompt(args.prompt))
    else:
        asyncio.run(run_interactive_repl())


if __name__ == "__main__":
    main()
