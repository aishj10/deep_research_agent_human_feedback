"""Deep Research Agent package."""

from .config import openai_client, tavily_client, MODEL_NAME
from .models import ResearchBrief, ResearchFindings, FinalReport
from .prompts import get_prompts, get_prompt_metadata, PROMPT_FILE
from .brief_generator import generate_brief
from .research_agent import research
from .report_generator import generate_report, format_report_markdown
from .output import save_pipeline_output
