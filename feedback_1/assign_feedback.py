"""Assign high severity issues to agent components using LLM."""

import json
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.config import openai_client, MODEL_NAME

FEEDBACK_DIR = Path(__file__).parent

SYSTEM_PROMPT = """You are an expert at analyzing AI agent systems and performing root cause analysis on their outputs.

The research agent pipeline has 3 main components:
1. **Brief Generator** - Takes user query and generates a structured research brief including:
   - Topic definition and scope
   - Key questions to answer
   - Search strategy recommendations

2. **Research Agent** - Conducts iterative web research:
   - Formulates search queries
   - Gathers and analyzes search results
   - Extracts key insights and validates sources

3. **Report Generator** - Synthesizes findings into a final report:
   - Organizes content into sections
   - Formats citations and references
   - Generates executive summary and conclusions

Your task is to analyze a reported issue and determine which component(s) are most likely responsible.

Consider:
- Where in the pipeline would this issue originate?
- Is it a problem with planning (Brief), research (Research Agent), or synthesis (Report)?
- Could multiple components share responsibility?

Respond with a JSON object:
{
    "analysis": "Your analysis of the issue and its likely causes",
    "assignments": [
        {
            "component": "Brief Generator | Research Agent | Report Generator",
            "reasoning": "Specific explanation of why this component is responsible",
            "confidence": "high | medium | low"
        }
    ]
}"""


def load_high_severity_issues() -> list:
    """Load high severity issues from report."""
    with open(FEEDBACK_DIR / "report_issues.json") as f:
        data = json.load(f)
    return [i for i in data.get("issues", []) if i.get("severity") == "high"]


def assign_issue(issue: dict) -> dict:
    """Assign an issue to components using LLM analysis."""
    user_content = f"""Analyze this issue from the research agent output:

Issue ID: {issue['issue_id']}
Description: {issue['issue_description']}
Desired Behavior: {issue['desired_behavior']}

Determine which component(s) should be improved to fix this issue."""

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ],
        response_format={"type": "json_object"}
    )

    return json.loads(response.choices[0].message.content)


def assign_all_high_severity() -> list:
    """Assign all high severity issues to components."""
    issues = load_high_severity_issues()
    print(f"  Found {len(issues)} high severity issues")

    assignments = []
    for issue in issues:
        result = assign_issue(issue)
        components = [a["component"] for a in result.get("assignments", [])]
        print(f"  {issue['issue_id']}: {', '.join(components)}")

        assignments.append({
            "issue_id": issue["issue_id"],
            "issue_description": issue["issue_description"],
            "desired_behavior": issue["desired_behavior"],
            "analysis": result.get("analysis", ""),
            "assigned_to": components,
            "assignments": result.get("assignments", [])
        })

    return assignments


def save_assignments(assignments: list):
    """Save assignments organized by component."""
    by_component = {
        "Brief Generator": [],
        "Research Agent": [],
        "Report Generator": []
    }

    for a in assignments:
        for comp in a["assigned_to"]:
            if comp in by_component:
                assignment_detail = next(
                    (x for x in a["assignments"] if x["component"] == comp),
                    {"reasoning": "", "confidence": "medium"}
                )
                by_component[comp].append({
                    "issue_id": a["issue_id"],
                    "issue_description": a["issue_description"],
                    "desired_behavior": a["desired_behavior"],
                    "reasoning": assignment_detail.get("reasoning", ""),
                    "confidence": assignment_detail.get("confidence", "medium")
                })

    output = {
        "total_high_severity": len(assignments),
        "by_component": {
            name: {
                "count": len(items),
                "issues": items
            }
            for name, items in by_component.items()
        },
        "assignments": assignments
    }

    with open(FEEDBACK_DIR / "assignments.json", "w") as f:
        json.dump(output, f, indent=2)
    print(f"  Saved: assignments.json")


if __name__ == "__main__":
    assignments = assign_all_high_severity()
    save_assignments(assignments)
