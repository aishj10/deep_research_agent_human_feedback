"""Brief generator - converts user query to structured research brief."""

import json
from .config import openai_client, MODEL_NAME
from .models import ResearchBrief
from .prompts import BRIEF_GENERATION_PROMPT


def generate_brief(query: str) -> ResearchBrief:
    """Generate a structured research brief from a user query."""
    print(f"\nGenerating research brief for: {query}")

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a research planning assistant. Always respond with valid JSON."},
            {"role": "user", "content": BRIEF_GENERATION_PROMPT.format(query=query)}
        ],
        response_format={"type": "json_object"}
    )

    result = json.loads(response.choices[0].message.content)
    brief = ResearchBrief(**result)

    print(f"  Topic: {brief.topic}")
    print(f"  Questions: {len(brief.key_questions)}")

    return brief
