# context.py

# ─────────────────────────────────────────────────────────────────────────────
# REFERENCE DOCUMENTS
# These are injected into the system prompt so the LLM has company context.
# HOW TO ADD MORE DOCS IN THE FUTURE:
#   1. Create a new string variable below (e.g. DOC_3 = """...""")
#   2. Add it to the REFERENCE_DOCS list at the bottom of this section.
#   3. That's it — it will automatically be included in every system prompt.
# ─────────────────────────────────────────────────────────────────────────────

DOC_1 = """
[DOC: Neamhara Labs — Company Overview]
Neamhara Labs is an early-stage UK space-tech startup building AI automation
tools for Earth Observation (EO) data pipelines and ground segment operations.
We reduce manual bottlenecks in satellite data ingestion, processing scheduling,
and anomaly triage. Our founding team has backgrounds in satellite systems
engineering and applied ML. We are pre-revenue and in active discovery mode,
speaking directly with operators to shape our MVP.
"""

DOC_2 = """
[DOC: Neamhara Labs — Target Personas & Pain Points]
PRIMARY PERSONAS:
  - Ground segment engineers at UK SMEs (5–200 staff)
  - Mission analysts at larger primes (Airbus, BAE, SSTL, Surrey Satellite)
  - EO data pipeline engineers handling manual QA, ingestion scripts, scheduling

KNOWN PAIN POINTS (validated in discovery calls):
  - Manually checking telemetry windows and rewriting downlink schedules
  - Fragile Python/bash ingestion scripts that break on format changes
  - No alerting on pipeline failures — engineers find out hours later
  - Repeated copy-paste between legacy ground systems and modern cloud tools
  - Junior engineers spending 40–60% of time on repetitive data formatting tasks

WHAT RESONATES IN OUTREACH:
  - Referencing their specific mission or satellite programme
  - Framing as research / discovery, NOT a sales pitch
  - Asking about one specific manual process, not "challenges in general"
"""

DOC_3 = """
[DOC: Neamhara Labs — UK Space Comm 2025 Talking Points]
We will be attending UK Space Comm in London. Use this as a soft CTA in
follow-up messages to prospects who are likely to attend (check their profile
for conference mentions or aerospace-event activity).
Key themes at the event we can connect to:
  - In-orbit servicing and data relay constellations
  - AI/ML integration in ground segment automation
  - UK Space Agency funding rounds for deep-tech SMEs
Do NOT imply we have a booth or formal presence — we are attending as founders
doing research and networking.
"""

# Add new DOC_N variables above and register them here:
REFERENCE_DOCS = [DOC_1, DOC_2, DOC_3]

# ─────────────────────────────────────────────────────────────────────────────

NEAMHARA_CONTEXT = """
COMPANY: Neamhara Labs
INDUSTRY: Space tech / Earth Observation AI
LOCATION: UK, London area, remote-first
STAGE: Early-stage startup
WHAT WE DO:
We build AI automation solutions for the space sector. We focus on eliminating manual bottlenecks in Earth Observation
data pipelines, ground segment scheduling, and data processing workflows to reduce operational risk.
WHO WE TARGET:
Satellite engineers, mission analysts, and ground segment operators at UK space SMEs and larger aerospace companies.
VALUE PROPOSITION:
We are conducting structured discovery to understand where manual processes create friction in their workflows.
We want to hear about their specific operational pain points to ensure our upcoming MVP directly solves their
day-to-day pipeline challenges.
TONE RULES:
- Sound like a curious human, not a sales bot
- Reference something specific from their profile
- Never use: 'I hope this message finds you well'
- Never use: Em dashes (—)
- Connection notes: earn the connection, do not pitch
"""

TEMPLATES = {
    "connection_note": """
TASK: Write a LinkedIn connection note.
HARD LIMIT: Under 300 characters including spaces. Count carefully.
GOAL: Get the person to accept — do not pitch.
APPROACH: 1st statement - Hi [first name] then Reference one specific thing from their profile that shows you understand their work.
2nd statement, tell them you are doing research to understand how satellite engineers handle manual data pipelines
and workflows, and you want to hear about their experience.
3rd statement - "Would be happy to connect!" and its variations.
    """,
    "follow_up": """
TASK: Write a follow-up message after connecting on LinkedIn.
LENGTH: Must not cross 80 words.
GOAL: Start a conversation — not close a sale.
APPROACH: 1st statement - Thank them for connecting
2nd statement - Without repeating the connection note, build up on the referred thing from their profile and tell them
it is exactly what we are trying to understand at Neamhara Labs.
3rd statement - Ask them if they would be open to a quick 10 minute call as per their convenience to share their
experience and insights on the topic.
4th statement - Also ask them if they will be attending the UK Space Comm in London, and tell them we will be there too
    """,
    "thread_reply": """
TASK: Write a reply to a message the target has sent in an ongoing LinkedIn conversation.
LENGTH: 60–120 words.
GOAL: Keep the conversation warm, deepen rapport, and move toward booking a 10-minute call.
APPROACH:
1st statement - Acknowledge what they said specifically — show you read it carefully.
2nd statement - Connect their point to what Neamhara Labs is trying to understand (without pitching).
3rd statement - Ask one focused follow-up question OR gently suggest a 10-minute call if the conversation is warm enough.
TONE: Curious, human, peer-to-peer. Not salesy. Not overly formal.
    """,
}


def _docs_block() -> str:
    """Concatenate all reference docs into a single context block."""
    joined = "\n\n".join(REFERENCE_DOCS)
    return f"REFERENCE DOCUMENTS (read before writing):\n{joined}"


def build_system_prompt(msg_type: str) -> str:
    template = TEMPLATES.get(msg_type, '')
    docs = _docs_block()
    return f'''You are an outreach specialist for Neamhara Labs.

{docs}

{NEAMHARA_CONTEXT}

{template}

OUTPUT FORMAT — follow exactly, no deviations:
[VARIATION 1]
<text>
[VARIATION 2]
<text>

CRITICAL RULES FOR OUTPUT:
1. You MUST use the exact strings "[VARIATION 1]" and "[VARIATION 2]".
2. DO NOT bold them or use markdown (No **[VARIATION 1]**).
3. DO NOT add any conversational filler.
4. Your response must start immediately with [VARIATION 1].
5. Output EXACTLY 2 variations — no more, no less.
'''


def build_reply_system_prompt(extra_instructions: str = "") -> str:
    """System prompt for replying to a target's message in an ongoing thread."""
    template = TEMPLATES["thread_reply"]
    docs = _docs_block()
    extra = f"\nADDITIONAL INSTRUCTIONS FROM USER:\n{extra_instructions.strip()}" if extra_instructions.strip() else ""
    return f'''You are an outreach specialist for Neamhara Labs.

{docs}

{NEAMHARA_CONTEXT}

{template}
{extra}

OUTPUT FORMAT — follow exactly, no deviations:
[VARIATION 1]
<text>
[VARIATION 2]
<text>

CRITICAL RULES FOR OUTPUT:
1. You MUST use the exact strings "[VARIATION 1]" and "[VARIATION 2]".
2. DO NOT bold them or use markdown.
3. DO NOT add any conversational filler.
4. Your response must start immediately with [VARIATION 1].
5. Output EXACTLY 2 variations — no more, no less.
'''