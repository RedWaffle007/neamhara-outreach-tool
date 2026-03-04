# api.py — all LLM logic here. No UI code in this file.
import anthropic
from context import build_system_prompt, build_reply_system_prompt

MODEL = 'claude-sonnet-4-6'


def generate_messages(profile: str, msg_type: str, api_key: str) -> list[str]:
    """Generate 2 outreach message variations from a LinkedIn profile."""
    client = anthropic.Anthropic(api_key=api_key)
    user_message = (
        f'Generate outreach messages for this LinkedIn profile:\n\n'
        f'{profile}\n\n'
        f'Message type: {msg_type.replace("_", " ")}'
    )
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=build_system_prompt(msg_type),
        messages=[{'role': 'user', 'content': user_message}]
    )
    return _parse_variations(response.content[0].text, count=2)


def generate_reply(
    thread_history: list[dict],
    target_response: str,
    extra_instructions: str,
    api_key: str,
) -> list[str]:
    """
    Generate 2 reply variations for an ongoing conversation thread.

    thread_history: list of {'role': 'user'|'assistant', 'content': str}
                    representing the conversation so far (excluding the new target msg).
    target_response: the latest message from the target that we need to reply to.
    extra_instructions: free-text guidance from the team member for this reply.
    """
    client = anthropic.Anthropic(api_key=api_key)

    # Build conversation history + new target message
    messages = list(thread_history)
    messages.append({
        'role': 'user',
        'content': (
            f'The target just replied with the following message. '
            f'Generate reply variations:\n\n"{target_response}"'
        )
    })

    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=build_reply_system_prompt(extra_instructions),
        messages=messages,
    )
    return _parse_variations(response.content[0].text, count=2)


def _parse_variations(raw: str, count: int = 2) -> list[str]:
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