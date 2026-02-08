#!/usr/bin/env python3
"""
Deep Research Agent - Main entry point.

Usage:
    python -m agent.main "Your research question here"
"""

import sys
import argparse
import time
from datetime import datetime

from .brief_generator import generate_brief
from .research_agent import research
from .report_generator import generate_report, format_report_markdown
from .output import save_pipeline_output


def run_research(query: str) -> str:
    """Run the complete research pipeline."""
    pipeline_start = time.time()

    print("═" * 65)
    print("DEEP RESEARCH AGENT")
    print("═" * 65)
    print(f"\nQuery: {query}")
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    phase_times = {}

    # Step 1: Generate brief
    print("\n" + "═" * 65)
    print("STEP 1: GENERATING RESEARCH BRIEF")
    print("═" * 65)

    step1_start = time.time()
    brief = generate_brief(query)
    phase_times["brief"] = time.time() - step1_start
    print(f"\nCompleted in {phase_times['brief']:.2f}s")

    # Step 2: Conduct research
    print("\n" + "═" * 65)
    print("STEP 2: CONDUCTING RESEARCH")
    print("═" * 65)

    step2_start = time.time()
    findings = research(brief)
    phase_times["research"] = time.time() - step2_start
    print(f"\nCompleted in {phase_times['research']:.2f}s")

    # Step 3: Generate report
    print("\n" + "═" * 65)
    print("STEP 3: GENERATING REPORT")
    print("═" * 65)

    step3_start = time.time()
    report = generate_report(brief, findings)
    phase_times["report"] = time.time() - step3_start
    print(f"\nCompleted in {phase_times['report']:.2f}s")

    # Format and save
    markdown_report = format_report_markdown(report)
    save_pipeline_output(query, brief, findings, report, markdown_report)

    # Summary
    total_time = time.time() - pipeline_start
    print("\n" + "═" * 65)
    print("COMPLETE")
    print("═" * 65)
    print(f"Title: {report.title}")
    print(f"Time: {total_time:.2f}s (brief: {phase_times['brief']:.1f}s, research: {phase_times['research']:.1f}s, report: {phase_times['report']:.1f}s)")
    print(f"Stats: {len(findings.searches_performed)} searches, {len(findings.sources)} sources, {len(report.sections)} sections")
    print("═" * 65)

    return markdown_report


def main():
    parser = argparse.ArgumentParser(description="Deep Research Agent")
    parser.add_argument("query", help="Research question or topic")
    args = parser.parse_args()

    try:
        report = run_research(args.query)
        print("\n" + report)
    except KeyboardInterrupt:
        print("\n\nInterrupted")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        raise


if __name__ == "__main__":
    main()
