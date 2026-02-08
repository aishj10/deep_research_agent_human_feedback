#!/usr/bin/env python3
"""
Feedback Pipeline - Generate improved prompts from issue feedback.

Usage:
    python -m feedback_1.main                              # Run full pipeline
    python -m feedback_1.main --outputs-dir outputs/xxx    # Specify outputs to analyze
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from feedback_1.assign_feedback import assign_all_high_severity, save_assignments
from feedback_1.generate_improvements import generate_all_improvements, save_improvements
from feedback_1.improve_prompts import generate_all_improved_prompts, save_improved_prompts


def run_pipeline(outputs_dir: str = None):
    """
    Run the feedback pipeline end-to-end.

    Steps:
    1. Assign issues to components
    2. Generate improvements for each component
    3. Generate improved prompts and save to agent/prompts/
    """
    if outputs_dir:
        import feedback_1.generate_improvements as gen_imp
        gen_imp.OUTPUTS_DIR = Path(outputs_dir)

    print("=" * 60)
    print("FEEDBACK PIPELINE")
    print("=" * 60)

    # Step 1: Assign issues to components
    print("\n[Step 1] Assigning issues to components...")
    assignments = assign_all_high_severity()
    save_assignments(assignments)

    # Step 2: Generate improvements
    print("\n[Step 2] Generating improvements...")
    improvements = generate_all_improvements()
    save_improvements(improvements)

    # Step 3: Generate and save improved prompts
    print("\n[Step 3] Generating improved prompts...")
    improved_prompts = generate_all_improved_prompts()
    output_path = save_improved_prompts(improved_prompts)

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"\nNew prompt file: {output_path}")
    print("To use: edit PROMPT_FILE in agent/prompts.py")

    return output_path


def main():
    parser = argparse.ArgumentParser(description="Generate improved prompts from feedback")
    parser.add_argument("--outputs-dir", help="Agent outputs directory to analyze")
    args = parser.parse_args()

    try:
        run_pipeline(args.outputs_dir)
    except Exception as e:
        print(f"\nError: {e}")
        raise


if __name__ == "__main__":
    main()
