# api.py — all LLM logic here. No UI code in this file.

import anthropic
from context import build_system_prompt

MODEL = 'claude-sonnet-4-6'
# Change back to 'claude-haiku-4-5-20251001' in one line if previous quality was fine

def generate_messages(profile: str, msg_type: str, api_key: str) -> list[str]:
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
    return _parse_variations(response.content[0].text)


def _parse_variations(raw: str) -> list[str]:
    parts = []
    for i in range(1, 4):
        marker = f'[VARIATION {i}]'
        next_marker = f'[VARIATION {i+1}]' if i < 3 else None
        start = raw.find(marker)
        if start == -1:
            # Update this line to show the raw output:
            raise ValueError(f'Missing {marker}. The model actually output:\n{raw}')
        start += len(marker)
        end = raw.find(next_marker) if next_marker else len(raw)
        parts.append(raw[start:end].strip())
    return parts
