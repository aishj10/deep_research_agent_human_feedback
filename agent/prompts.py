"""Prompt management - loads prompts from YAML files."""

import yaml
from pathlib import Path

PROMPTS_DIR = Path(__file__).parent / "prompts"
PROMPT_FILE = "v2.yaml"


def get_prompts(filename: str = None) -> dict:
    """Get prompts dict from file."""
    filepath = PROMPTS_DIR / (filename or PROMPT_FILE)
    with open(filepath, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)["prompts"]


def get_prompt_metadata(filename: str = None) -> dict:
    """Get metadata about prompt file."""
    filepath = PROMPTS_DIR / (filename or PROMPT_FILE)
    with open(filepath, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return {
        "version": data.get("version", "unknown"),
        "description": data.get("description", "")
    }


# Load current prompts
_prompts = get_prompts()
BRIEF_GENERATION_PROMPT = _prompts["BRIEF_GENERATION_PROMPT"]
RESEARCH_AGENT_SYSTEM_PROMPT = _prompts["RESEARCH_AGENT_SYSTEM_PROMPT"]
RESEARCH_DECISION_PROMPT = _prompts["RESEARCH_DECISION_PROMPT"]
REPORT_GENERATION_PROMPT = _prompts["REPORT_GENERATION_PROMPT"]
PROMPT_VERSION = get_prompt_metadata()["version"]
