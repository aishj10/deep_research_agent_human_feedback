"""Report generator - synthesizes research findings into a structured report."""

import json
from .config import openai_client, MODEL_NAME
from .models import ResearchBrief, ResearchFindings, FinalReport
from .prompts import REPORT_GENERATION_PROMPT


def generate_report(brief: ResearchBrief, findings: ResearchFindings) -> FinalReport:
    """Generate a comprehensive research report from brief and findings."""
    print(f"\nGenerating report...")

    # Format findings
    findings_text = []

    if findings.key_insights:
        findings_text.append("**Key Insights:**")
        for insight in findings.key_insights:
            findings_text.append(f"- {insight}")

    findings_text.append("\n**Research Results:**")
    for result in findings.results:
        findings_text.append(f"\n**{result.title}**")
        findings_text.append(f"Source: {result.url}")
        findings_text.append(result.content)

    prompt = REPORT_GENERATION_PROMPT.format(
        topic=brief.topic,
        scope=brief.scope,
        questions="\n".join(f"- {q}" for q in brief.key_questions),
        findings="\n".join(findings_text),
        sources="\n".join(f"- {s}" for s in findings.sources)
    )

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "You are a professional research report writer. Always respond with valid JSON."},
            {"role": "user", "content": prompt}
        ],
        response_format={"type": "json_object"},
        max_tokens=4000
    )

    result = json.loads(response.choices[0].message.content)
    report = FinalReport(**result)

    print(f"  Title: {report.title}")
    print(f"  Sections: {len(report.sections)}")

    return report


def format_report_markdown(report: FinalReport) -> str:
    """Format the report as markdown."""
    lines = [
        f"# {report.title}",
        "",
        "## Executive Summary",
        "",
        report.executive_summary,
        ""
    ]

    for section in report.sections:
        lines.extend([f"## {section.title}", "", section.content, ""])

    lines.extend(["## Conclusion", "", report.conclusion, "", "## Sources", ""])

    for i, source in enumerate(report.sources, 1):
        lines.append(f"{i}. {source}")

    return "\n".join(lines)
