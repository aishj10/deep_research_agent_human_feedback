"""LLM as Judge - Compare two research reports and determine the better answer."""

import json
import argparse
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.config import openai_client, MODEL_NAME

SYSTEM_PROMPT = """You are an expert evaluator assessing the quality of research reports.

Given a research query and two reports (A and B), evaluate which report better answers the query.

EVALUATION CRITERIA:

1. **Comprehensiveness** (0-10)
   - Does it fully address all aspects of the query?
   - Are there gaps in coverage?

2. **Accuracy & Citations** (0-10)
   - Are claims supported by citations?
   - Are sources credible and relevant?
   - Are statistics properly attributed?

3. **Structure & Clarity** (0-10)
   - Is the report well-organized?
   - Is it easy to read and understand?
   - Does it have clear sections and logical flow?

4. **Depth of Analysis** (0-10)
   - Does it go beyond surface-level information?
   - Are multiple perspectives considered?
   - Is there critical analysis, not just summary?

5. **Actionability** (0-10)
   - Does it provide practical insights?
   - Can readers use this information effectively?

Respond with JSON:
{
    "report_a_scores": {
        "comprehensiveness": <0-10>,
        "accuracy_citations": <0-10>,
        "structure_clarity": <0-10>,
        "depth_analysis": <0-10>,
        "actionability": <0-10>,
        "total": <sum>
    },
    "report_b_scores": {
        "comprehensiveness": <0-10>,
        "accuracy_citations": <0-10>,
        "structure_clarity": <0-10>,
        "depth_analysis": <0-10>,
        "actionability": <0-10>,
        "total": <sum>
    },
    "winner": "A" | "B" | "TIE",
    "reasoning": "Detailed explanation of why one report is better",
    "report_a_strengths": ["strength 1", "strength 2"],
    "report_a_weaknesses": ["weakness 1", "weakness 2"],
    "report_b_strengths": ["strength 1", "strength 2"],
    "report_b_weaknesses": ["weakness 1", "weakness 2"]
}"""


def load_report(path: str) -> dict:
    """Load a report from JSON file."""
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_metadata(output_dir: str) -> dict:
    """Load metadata from output directory."""
    metadata_path = Path(output_dir) / "metadata.json"
    if metadata_path.exists():
        with open(metadata_path, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def format_report_for_eval(report: dict) -> str:
    """Format a report for evaluation."""
    lines = [
        f"Title: {report.get('title', 'N/A')}",
        "",
        "Executive Summary:",
        report.get('executive_summary', 'N/A'),
        ""
    ]

    for section in report.get('sections', []):
        lines.append(f"## {section.get('title', 'Section')}")
        lines.append(section.get('content', ''))
        lines.append("")

    if report.get('limitations'):
        lines.append("## Limitations")
        lines.append(report.get('limitations', ''))
        lines.append("")

    lines.append("Conclusion:")
    lines.append(report.get('conclusion', 'N/A'))
    lines.append("")

    lines.append(f"Sources ({len(report.get('sources', []))}):")
    for source in report.get('sources', []):
        lines.append(f"- {source}")

    return "\n".join(lines)


def evaluate(query: str, report_a: dict, report_b: dict, metadata_a: dict = None, metadata_b: dict = None) -> dict:
    """Evaluate two reports and determine the better one."""

    report_a_text = format_report_for_eval(report_a)
    report_b_text = format_report_for_eval(report_b)

    # Add version info if available
    version_a = metadata_a.get('prompt', {}).get('version', 'unknown') if metadata_a else 'unknown'
    version_b = metadata_b.get('prompt', {}).get('version', 'unknown') if metadata_b else 'unknown'

    user_content = f"""Research Query: {query}

=== REPORT A (version: {version_a}) ===
{report_a_text}

=== REPORT B (version: {version_b}) ===
{report_b_text}

Evaluate both reports against the query and determine which is better."""

    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_content}
        ],
        response_format={"type": "json_object"}
    )

    result = json.loads(response.choices[0].message.content)

    # Add metadata
    result["query"] = query
    result["report_a_version"] = version_a
    result["report_b_version"] = version_b

    return result


def run_evaluation(report_a_path: str, report_b_path: str, query: str = None) -> dict:
    """Run evaluation on two report files or output directories."""

    path_a = Path(report_a_path)
    path_b = Path(report_b_path)

    # Handle both file paths and directory paths
    if path_a.is_dir():
        report_a = load_report(path_a / "report.json")
        metadata_a = load_metadata(path_a)
    else:
        report_a = load_report(path_a)
        metadata_a = load_metadata(path_a.parent)

    if path_b.is_dir():
        report_b = load_report(path_b / "report.json")
        metadata_b = load_metadata(path_b)
    else:
        report_b = load_report(path_b)
        metadata_b = load_metadata(path_b.parent)

    # Get query from metadata if not provided
    if not query:
        query = metadata_a.get('query') or metadata_b.get('query') or "Research query not specified"

    print(f"\nEvaluating reports...")
    print(f"  Query: {query}")
    print(f"  Report A: {path_a} (version: {metadata_a.get('prompt', {}).get('version', 'unknown')})")
    print(f"  Report B: {path_b} (version: {metadata_b.get('prompt', {}).get('version', 'unknown')})")

    result = evaluate(query, report_a, report_b, metadata_a, metadata_b)

    # Print summary
    print(f"\n{'=' * 60}")
    print("EVALUATION RESULTS")
    print(f"{'=' * 60}")

    print(f"\nReport A (v{result['report_a_version']}) Scores:")
    for key, value in result['report_a_scores'].items():
        print(f"  {key}: {value}")

    print(f"\nReport B (v{result['report_b_version']}) Scores:")
    for key, value in result['report_b_scores'].items():
        print(f"  {key}: {value}")

    print(f"\n{'=' * 60}")
    print(f"WINNER: Report {result['winner']} (v{result[f'report_{result['winner'].lower()}_version'] if result['winner'] != 'TIE' else 'TIE'})")
    print(f"{'=' * 60}")

    print(f"\nReasoning: {result['reasoning']}")

    print(f"\nReport A Strengths: {', '.join(result.get('report_a_strengths', []))}")
    print(f"Report A Weaknesses: {', '.join(result.get('report_a_weaknesses', []))}")
    print(f"\nReport B Strengths: {', '.join(result.get('report_b_strengths', []))}")
    print(f"Report B Weaknesses: {', '.join(result.get('report_b_weaknesses', []))}")

    return result


def main():
    parser = argparse.ArgumentParser(description="LLM as Judge - Compare two research reports")
    parser.add_argument("report_a", help="Path to first report (JSON file or output directory)")
    parser.add_argument("report_b", help="Path to second report (JSON file or output directory)")
    parser.add_argument("--query", "-q", help="Research query (auto-detected from metadata if not provided)")
    parser.add_argument("--output", "-o", help="Save evaluation results to JSON file")

    args = parser.parse_args()

    result = run_evaluation(args.report_a, args.report_b, args.query)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2)
        print(f"\nResults saved to: {args.output}")


if __name__ == "__main__":
    main()
