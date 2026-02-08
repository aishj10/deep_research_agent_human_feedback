"""Save pipeline outputs to JSON files."""

import json
from pathlib import Path
from datetime import datetime
from .models import ResearchBrief, ResearchFindings, FinalReport
from .prompts import PROMPT_FILE, get_prompt_metadata


def save_pipeline_output(
    query: str,
    brief: ResearchBrief,
    findings: ResearchFindings,
    report: FinalReport,
    markdown_report: str = None
) -> Path:
    """Save all pipeline outputs to a timestamped directory."""
    prompt_meta = get_prompt_metadata()

    # Create output directory
    base_dir = Path("outputs")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = base_dir / f"{timestamp}_{prompt_meta['version']}"
    run_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n Saving outputs to: {run_dir}")

    # Save JSON files
    _save_json(run_dir / "brief.json", brief.model_dump())
    _save_json(run_dir / "research.json", findings.model_dump())
    _save_json(run_dir / "report.json", report.model_dump())

    # Save markdown report
    if markdown_report:
        (run_dir / "report.md").write_text(markdown_report, encoding="utf-8")
        print(f"   Saved: report.md")

    # Save metadata
    _save_json(run_dir / "metadata.json", {
        "query": query,
        "timestamp": datetime.now().isoformat(),
        "prompt": {
            "file": PROMPT_FILE,
            "version": prompt_meta["version"],
            "description": prompt_meta["description"]
        }
    })

    return run_dir


def _save_json(path: Path, data: dict):
    """Save data to JSON file."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"   Saved: {path.name}")
