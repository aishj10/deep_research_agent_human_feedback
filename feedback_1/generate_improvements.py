"""Generate component-specific improvements based on assigned feedback."""

import json
import yaml
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.config import openai_client, MODEL_NAME
from agent.prompts import get_prompts

FEEDBACK_DIR = Path(__file__).parent


def get_latest_outputs_dir():
    """Auto-detect latest outputs directory."""
    outputs_base = Path(__file__).parent.parent / "outputs"
    if not outputs_base.exists():
        return None
    dirs = sorted([d for d in outputs_base.iterdir() if d.is_dir()], reverse=True)
    return dirs[0] if dirs else None


OUTPUTS_DIR = get_latest_outputs_dir()

COMPONENTS = {
    "Brief Generator": {
        "output_file": "brief.json",
        "prompt_key": "BRIEF_GENERATION_PROMPT",
        "schema": {
            "topic": "main research topic",
            "scope": "scope and boundaries",
            "key_questions": ["question 1", "question 2"],
            "search_strategy": "suggested approach"
        }
    },
    "Research Agent": {
        "output_file": "research.json",
        "prompt_key": "RESEARCH_AGENT_SYSTEM_PROMPT",
        "schema": {
            "searches_performed": ["query 1", "query 2"],
            "results": [{"title": "", "url": "", "content": "", "score": 0.0}],
            "key_insights": ["insight 1", "insight 2"],
            "sources": ["url1", "url2"]
        }
    },
    "Report Generator": {
        "output_file": "report.json",
        "prompt_key": "REPORT_GENERATION_PROMPT",
        "schema": {
            "title": "Report Title",
            "executive_summary": "Summary text...",
            "sections": [{"title": "Section", "content": "Content..."}],
            "conclusion": "Concluding remarks...",
            "sources": ["url1", "url2"]
        }
    }
}

SYSTEM_PROMPT = """You are a Requirements Synthesizer for a deep research agent pipeline.

Your job: Infer the missing "requirements" that, if provided to the component, would have produced a better result according to the feedback.

You will be given:
1. FINAL OUTPUT - The report.json produced by the full pipeline
2. FEEDBACK - Issues identified in the final output (what's wrong, missing, or should change)
3. COMPONENT PROMPT - The current prompt for the component we want to improve
4. COMPONENT OUTPUT - The actual output produced by this component
5. OUTPUT SCHEMA - The required structure the component must produce

Key principles:
- Derive requirements primarily from the feedback and observed gaps, but ground them in what this specific component can realistically influence
- Make requirements actionable, testable, and specific. Avoid vague goals like "make it better"
- Prefer constraints that reduce failure modes: missing sources, shallow reasoning, wrong structure, unverified claims, unclear scope, lack of alternatives
- Requirements must be GENERALIZABLE to any research topic - never mention specific domains, industries, or regulations
- Do NOT rewrite the prompt. Only produce requirements that will guide prompt improvement
- Do NOT include analysis or explanations outside the YAML structure

Output format (strict JSON):
{
    "requirements": {
        "objective": "1-2 sentences describing what success looks like for this component",
        "scope": {
            "must_include": ["items that must be covered"],
            "must_exclude": ["items to avoid"]
        },
        "quality_bar": ["measurable acceptance criteria"],
        "reasoning_process": ["checks/steps the component must enforce"],
        "output_format": ["requirements for structure/fields of output"],
        "constraints": ["hard rules: citations, no hallucinations, etc."]
    },
    "issues_addressed": {"issue_id": "how this requirement addresses it"}
}"""


def load_assignments() -> dict:
    """Load component assignments."""
    with open(FEEDBACK_DIR / "assignments.json") as f:
        return json.load(f)


def load_component_output(component: str) -> dict:
    """Load the actual output from a component for context."""
    if not OUTPUTS_DIR:
        return {}
    output_file = COMPONENTS[component]["output_file"]
    filepath = OUTPUTS_DIR / output_file
    if filepath.exists():
        with open(filepath) as f:
            return json.load(f)
    return {}


def load_final_output() -> dict:
    """Load the final report output."""
    if not OUTPUTS_DIR:
        return {}
    filepath = OUTPUTS_DIR / "report.json"
    if filepath.exists():
        with open(filepath) as f:
            return json.load(f)
    return {}


def generate_improvement(component: str, output: dict, issues: list) -> dict:
    """Generate requirements for a component based on its issues."""

    # Format issues as feedback
    feedback_text = "\n".join(
        f"- [{issue['issue_id']}] {issue['issue_description']}\n  Desired behavior: {issue.get('desired_behavior', 'Not specified')}"
        for issue in issues
    )

    # Get component details
    component_config = COMPONENTS[component]
    schema_text = json.dumps(component_config["schema"], indent=2)
    output_preview = json.dumps(output, indent=2)[:3000] if output else "No output available"

    # Get current prompt
    prompts = get_prompts()
    current_prompt = prompts.get(component_config["prompt_key"], "Prompt not found")

    # Get final output for context
    final_output = load_final_output()
    final_output_preview = json.dumps(final_output, indent=2)[:2000] if final_output else "No final output"

    user_content = f"""[COMPONENT]
{component}

[FINAL_OUTPUT]
{final_output_preview}

[FEEDBACK]
{feedback_text}

[COMPONENT_PROMPT]
{current_prompt}

[COMPONENT_OUTPUT]
{output_preview}

[OUTPUT_SCHEMA]
{schema_text}

Now produce the requirements that will guide improvement of the {component}'s prompt.
Remember: Requirements must be generalizable to ANY research topic."""

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


def generate_all_improvements() -> dict:
    """Generate requirements for all components with issues."""
    assignments = load_assignments()
    improvements = {}

    for component, data in assignments["by_component"].items():
        issues = data["issues"]
        if not issues:
            print(f"  {component}: No issues assigned")
            continue

        print(f"  {component}: Synthesizing requirements for {len(issues)} issues...")
        output = load_component_output(component)
        result = generate_improvement(component, output, issues)
        improvements[component] = result

        # Show summary
        reqs = result.get("requirements", {})
        num_quality = len(reqs.get("quality_bar", []))
        num_constraints = len(reqs.get("constraints", []))
        print(f"    Generated: {num_quality} quality criteria, {num_constraints} constraints")

    return improvements


def save_improvements(improvements: dict):
    """Save improvements to file."""
    with open(FEEDBACK_DIR / "improvements.json", "w") as f:
        json.dump(improvements, f, indent=2)
    print(f"  Saved: improvements.json")


if __name__ == "__main__":
    improvements = generate_all_improvements()
    save_improvements(improvements)
