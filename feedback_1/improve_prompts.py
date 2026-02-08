"""Generate improved prompts based on synthesized requirements."""

import json
import yaml
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.config import openai_client, MODEL_NAME
from agent.prompts import get_prompts, get_prompt_metadata, PROMPTS_DIR

FEEDBACK_DIR = Path(__file__).parent

COMPONENT_TO_PROMPT = {
    "Brief Generator": "BRIEF_GENERATION_PROMPT",
    "Research Agent": "RESEARCH_AGENT_SYSTEM_PROMPT",
    "Report Generator": "REPORT_GENERATION_PROMPT"
}

SYSTEM_PROMPT = """You are a Prompt Engineer. Improve the reference prompt based on the requirements.

REQUIREMENTS:
```
{requirements}
```

REFERENCE PROMPT:
```
{prompt}
```

RULES:
1. Return a complete prompt string (not a dict)
2. ONLY use these variable placeholders: {expected_vars}
   - Do NOT add any other {{variable}} placeholders
3. For JSON output schemas, use {{{{ }}}} braces with literal example values

Respond with JSON:
{{
    "analyse": "Brief analysis",
    "modification": "One sentence summary",
    "prompt": "Complete improved prompt string"
}}"""


def load_improvements() -> dict:
    """Load component requirements from analysis."""
    with open(FEEDBACK_DIR / "improvements.json") as f:
        return json.load(f)


def format_requirements(requirements: dict) -> str:
    """Format requirements for the prompt."""
    lines = []

    if "objective" in requirements:
        lines.append(f"OBJECTIVE:\n{requirements['objective']}")

    if "scope" in requirements:
        scope = requirements["scope"]
        lines.append("\nSCOPE:")
        if "must_include" in scope:
            lines.append("  Must include:")
            for item in scope["must_include"]:
                lines.append(f"    - {item}")
        if "must_exclude" in scope:
            lines.append("  Must exclude:")
            for item in scope["must_exclude"]:
                lines.append(f"    - {item}")

    if "quality_bar" in requirements:
        lines.append("\nQUALITY BAR:")
        for item in requirements["quality_bar"]:
            lines.append(f"  - {item}")

    if "reasoning_process" in requirements:
        lines.append("\nREASONING PROCESS:")
        for item in requirements["reasoning_process"]:
            lines.append(f"  - {item}")

    if "output_format" in requirements:
        lines.append("\nOUTPUT FORMAT:")
        for item in requirements["output_format"]:
            lines.append(f"  - {item}")

    if "constraints" in requirements:
        lines.append("\nCONSTRAINTS:")
        for item in requirements["constraints"]:
            lines.append(f"  - {item}")

    return "\n".join(lines)


def generate_improved_prompt(component: str, current_prompt: str, improvements_data: dict) -> dict:
    """Generate an improved prompt using requirements."""
    requirements = improvements_data.get("requirements", {})
    requirements_text = format_requirements(requirements)

    # Get expected variables for this component
    prompt_key = COMPONENT_TO_PROMPT.get(component, "")
    expected = EXPECTED_VARIABLES.get(prompt_key, [])
    expected_vars_str = ", ".join(f"{{{v}}}" for v in expected) if expected else "none"

    # Format the prompt with placeholders
    formatted_prompt = SYSTEM_PROMPT.format(
        requirements=requirements_text,
        prompt=current_prompt,
        expected_vars=expected_vars_str
    )

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "user", "content": formatted_prompt}
        ],
        response_format={"type": "json_object"}
    )

    result = json.loads(response.choices[0].message.content)

    # Normalize field name from 'prompt' to 'improved_prompt'
    if 'prompt' in result and 'improved_prompt' not in result:
        result['improved_prompt'] = result.pop('prompt')

    # Validate that improved_prompt is a string, not a dict
    if 'improved_prompt' in result and not isinstance(result['improved_prompt'], str):
        raise ValueError(
            f"LLM returned prompt as {type(result['improved_prompt']).__name__} instead of string. "
            "The prompt must be a string containing the full prompt text."
        )

    # Validate that all variables from original prompt are preserved
    if 'improved_prompt' in result:
        import re
        # Find all {variable} patterns in original (excluding {{ escaped ones)
        original_vars = set(re.findall(r'(?<!\{)\{(\w+)\}(?!\})', current_prompt))
        improved_vars = set(re.findall(r'(?<!\{)\{(\w+)\}(?!\})', result['improved_prompt']))

        missing_vars = original_vars - improved_vars
        if missing_vars:
            print(f"    WARNING: Missing variables: {missing_vars}")
            print(f"    Adding missing variables back...")
            # This is a critical error - the prompt won't work without these variables
            raise ValueError(
                f"Improved prompt is missing required variables: {missing_vars}. "
                f"Original had: {original_vars}, Improved has: {improved_vars}"
            )

    return result


def generate_all_improved_prompts() -> dict:
    """Generate improved prompts for all components with requirements."""
    improvements_data = load_improvements()
    current_prompts = get_prompts()

    improved_prompts = {}

    for component, prompt_key in COMPONENT_TO_PROMPT.items():
        if component not in improvements_data:
            print(f"  {component}: No requirements found")
            continue

        component_data = improvements_data[component]
        if not component_data.get("requirements"):
            print(f"  {component}: No requirements to apply")
            continue

        print(f"  Optimizing {component}...")
        result = generate_improved_prompt(
            component,
            current_prompts[prompt_key],
            component_data
        )

        improved_prompts[prompt_key] = {
            "component": component,
            "original_length": len(current_prompts[prompt_key]),
            "improved_length": len(result.get("improved_prompt", "")),
            "analyse": result.get("analyse", ""),
            "modification": result.get("modification", ""),
            "improved_prompt": result.get("improved_prompt", "")
        }

        modification = result.get('modification', 'N/A')
        print(f"    Modification: {modification[:80]}{'...' if len(modification) > 80 else ''}")

    return improved_prompts


class LiteralStr(str):
    """String that will be dumped as YAML literal block scalar."""
    pass


def literal_str_representer(dumper, data):
    """Custom representer for literal block scalar style."""
    return dumper.represent_scalar('tag:yaml.org,2002:str', data, style='|')


yaml.add_representer(LiteralStr, literal_str_representer)


# Expected variables for each prompt - any others will be removed
EXPECTED_VARIABLES = {
    "BRIEF_GENERATION_PROMPT": ["query"],
    "RESEARCH_AGENT_SYSTEM_PROMPT": ["topic", "scope", "questions", "strategy"],
    "RESEARCH_DECISION_PROMPT": ["topic", "questions", "searches", "insights"],
    "REPORT_GENERATION_PROMPT": ["topic", "scope", "questions", "findings", "sources"],
}

# Mapping of variable placeholders to literal example values for JSON schemas
VARIABLE_TO_LITERAL = {
    "{topic}": '"main research topic"',
    "{scope}": '"scope and boundaries"',
    "{questions}": '"question 1", "question 2", "question 3"',
    "{strategy}": '"suggested search approach"',
    "{searches}": '"search query 1", "search query 2"',
    "{insights}": '"insight 1", "insight 2"',
    "{findings}": '"finding 1", "finding 2"',
    "{sources}": '"https://source1.com", "https://source2.com"',
    "{query}": '"user research query"',
    '"{topic}"': '"main research topic"',
    '"{scope}"': '"scope and boundaries"',
    '"{strategy}"': '"suggested search approach"',
    '"{query}"': '"user research query"',
    "[{questions}]": '["question 1", "question 2", "question 3"]',
    "[{searches}]": '["search 1", "search 2"]',
    "[{insights}]": '["insight 1", "insight 2"]',
    "[{findings}]": '["finding 1", "finding 2"]',
    "[{sources}]": '["https://source1.com", "https://source2.com"]',
}


def remove_unexpected_variables(prompt_text: str, prompt_key: str) -> str:
    """Remove variable placeholders that shouldn't be in this prompt.

    Each prompt only expects certain variables. Any others are removed
    (replaced with descriptive text).
    """
    import re

    expected = EXPECTED_VARIABLES.get(prompt_key, [])
    all_vars = ["topic", "scope", "questions", "strategy", "searches", "insights", "findings", "sources", "query"]

    for var in all_vars:
        if var not in expected:
            # Remove this variable - replace with descriptive text or empty
            # Pattern matches {var} but not {{var}} (which is escaped)
            pattern = r'(?<!\{)\{' + var + r'\}(?!\})'
            # Replace with empty or remove the surrounding context
            prompt_text = re.sub(pattern, '', prompt_text)

    # Clean up any double spaces or awkward formatting from removals
    prompt_text = re.sub(r'  +', ' ', prompt_text)
    prompt_text = re.sub(r' +\n', '\n', prompt_text)
    prompt_text = re.sub(r'\n +', '\n', prompt_text)

    return prompt_text


def fix_json_schema_in_prompt(prompt_text: str) -> str:
    """Fix JSON schema examples by replacing variables with literal values.

    Finds all {{ }} blocks (JSON schemas) and replaces variable placeholders
    inside them with literal example values.
    """
    import re

    def fix_json_block(match):
        """Replace variables inside a {{...}} JSON block."""
        content = match.group(1)
        for var, literal in VARIABLE_TO_LITERAL.items():
            content = content.replace(var, literal)
        return "{{" + content + "}}"

    # Pattern to match outermost {{ }} blocks
    pattern = r'\{\{((?:[^{}]|\{\{[^{}]*\}\})*)\}\}'

    result = re.sub(pattern, fix_json_block, prompt_text, flags=re.DOTALL)

    return result


def save_improved_prompts(prompts: dict) -> Path:
    """Save improved prompts to agent/prompts/ directory."""
    base_version = get_prompt_metadata()["version"]
    new_version = f"v{int(base_version[1:]) + 1}" if base_version[0] == "v" and base_version[1:].isdigit() else f"{base_version}_improved"

    # Merge improved prompts with existing, using LiteralStr for multiline
    merged = {}
    current = get_prompts()
    for key in current:
        prompt_text = current[key]
        # Use improved version if available
        if key in prompts and prompts[key].get("improved_prompt"):
            prompt_text = prompts[key]["improved_prompt"]

        # Remove unexpected variables (e.g., {topic} in BRIEF_GENERATION_PROMPT)
        prompt_text = remove_unexpected_variables(prompt_text, key)

        # Fix JSON schema examples - replace variables with literals
        prompt_text = fix_json_schema_in_prompt(prompt_text)

        # Ensure prompt ends with newline for clean YAML literal blocks
        if not prompt_text.endswith('\n'):
            prompt_text += '\n'
        merged[key] = LiteralStr(prompt_text)

    # Save YAML with literal block scalars
    yaml_path = PROMPTS_DIR / f"{new_version}.yaml"
    with open(yaml_path, "w", encoding="utf-8") as f:
        yaml.dump({
            "version": new_version,
            "description": f"Improved from {base_version}",
            "prompts": merged
        }, f, default_flow_style=False, allow_unicode=True, sort_keys=False)

    print(f"  Saved: {yaml_path}")
    return yaml_path


if __name__ == "__main__":
    improved = generate_all_improved_prompts()
    save_improved_prompts(improved)
