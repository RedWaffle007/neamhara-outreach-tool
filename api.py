# api.py — all LLM logic here. No UI code in this file.
import anthropic
from context import build_system_prompt, build_reply_system_prompt

MODEL = 'claude-sonnet-4-6'


def generate_messages(profile: str, msg_type: str, api_key: str) -> list[str]:
    """Generate 2 outreach message variations from a LinkedIn profile."""
    client = anthropic.Anthropic(api_key=api_key)
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=build_system_prompt(msg_type),
        messages=[{
            'role': 'user',
            'content': (
                f'Generate outreach messages for this LinkedIn profile:\n\n'
                f'{profile}\n\n'
                f'Message type: {msg_type.replace("_", " ")}'
            )
        }]
    )
    return _parse_variations(response.content[0].text, count=2)


def generate_reply(
    thread_history: list[dict],
    target_response: str,
    extra_instructions: str,
    api_key: str,
) -> list[str]:
    """
    Generate 2 reply variations by making two separate API calls.

    Why two calls instead of one with [VARIATION 1] / [VARIATION 2] format:
    When the model is in a genuine conversational flow — reading real back-and-forth
    and responding naturally — forcing it to also output a rigid format marker causes
    it to drop the format and just reply naturally (which is actually the right instinct).
    Two separate calls lets each reply be fully natural with no format overhead,
    and we get genuinely different variations because each call is independent.
    """
    client = anthropic.Anthropic(api_key=api_key)
    system = build_reply_system_prompt(extra_instructions)

    # Build the message list — clean dialogue, no meta-wrapping
    if not thread_history:
        # First ever reply in this thread
        messages = [{
            'role': 'user',
            'content': target_response
        }]
    else:
        # Continuing conversation — append new message to history
        messages = list(thread_history) + [{
            'role': 'user',
            'content': target_response
        }]

    variations = []
    for _ in range(2):
        response = client.messages.create(
            model=MODEL,
            max_tokens=512,
            system=system,
            messages=messages,
        )
        variations.append(response.content[0].text.strip())

    return variations


def _parse_variations(raw: str, count: int = 2) -> list[str]:
    """Parse [VARIATION N] markers — used only for outreach generation."""
    parts = []
    for i in range(1, count + 1):
        marker = f'[VARIATION {i}]'
        next_marker = f'[VARIATION {i + 1}]' if i < count else None
        start = raw.find(marker)
        if start == -1:
            raise ValueError(f'Missing {marker}. Model output:\n{raw}')
        start += len(marker)
        end = raw.find(next_marker) if next_marker else len(raw)
        parts.append(raw[start:end].strip())
    return parts