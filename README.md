# Deep Research Agent

An AI-powered research agent that conducts comprehensive web research and generates detailed reports. Includes a human feedback pipeline for continuous prompt improvement.

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Installation](#installation)
- [Usage](#usage)
  - [Running the Research Agent](#running-the-research-agent)
  - [Running the Feedback Pipeline](#running-the-feedback-pipeline)
  - [Running the Evaluator](#running-the-evaluator)
- [Project Structure](#project-structure)
- [Component Details](#component-details)
- [Limitations](#limitations)
- [Future Improvements](#future-improvements)

---

## Overview

This project implements a deep research agent with three main systems:

1. **Research Agent** (`agent/`) - Conducts web research and generates reports
2. **Feedback Pipeline** (`feedback_1/`) - Processes human feedback to improve prompts
3. **Evaluator** (`evaluator/`) - LLM-as-judge to compare report quality

---

## Architecture

### High-Level System Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DEEP RESEARCH SYSTEM                               │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐                   │
│  │    User      │───▶│   Research   │───▶│   Output     │                   │
│  │    Query     │    │    Agent     │    │   Report     │                   │
│  └──────────────┘    └──────────────┘    └──────────────┘                   │
│                             │                    │                           │
│                             ▼                    ▼                           │
│                      ┌──────────────┐    ┌──────────────┐                   │
│                      │   Prompts    │    │   Human      │                   │
│                      │  (v1, v2..)  │◀───│   Feedback   │                   │
│                      └──────────────┘    └──────────────┘                   │
│                             ▲                    │                           │
│                             │                    ▼                           │
│                      ┌──────────────────────────────────┐                   │
│                      │      Feedback Pipeline           │                   │
│                      │  (Assign → Improve → Generate)   │                   │
│                      └──────────────────────────────────┘                   │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Research Agent Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         RESEARCH AGENT PIPELINE                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────┐      ┌─────────────┐      ┌─────────────┐                 │
│   │   Query     │      │   Brief     │      │  Research   │                 │
│   │             │─────▶│  Generator  │─────▶│   Agent     │                 │
│   │             │      │             │      │             │                 │
│   └─────────────┘      └─────────────┘      └─────────────┘                 │
│                              │                    │                          │
│                              ▼                    ▼                          │
│                        ┌───────────┐       ┌───────────┐                    │
│                        │  Brief:   │       │  Tavily   │                    │
│                        │  - Topic  │       │  Search   │◀──┐                │
│                        │  - Scope  │       │   API     │   │                │
│                        │  - Q's    │       └───────────┘   │                │
│                        └───────────┘             │         │                │
│                                                  ▼         │                │
│                                           ┌───────────┐    │                │
│   ┌─────────────┐      ┌─────────────┐   │ Findings: │    │                │
│   │   Output    │      │   Report    │   │ - Results │────┘                │
│   │   Files     │◀─────│  Generator  │◀──│ - Sources │  (iterate)          │
│   │             │      │             │   │ - Insights│                      │
│   └─────────────┘      └─────────────┘   └───────────┘                      │
│        │                                                                     │
│        ▼                                                                     │
│   outputs/{timestamp}_{version}/                                            │
│   ├── brief.json                                                            │
│   ├── research.json                                                         │
│   ├── report.json                                                           │
│   ├── report.md                                                             │
│   └── metadata.json                                                         │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Feedback Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                          FEEDBACK PIPELINE                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   INPUTS                                                                     │
│   ┌──────────────────┐    ┌──────────────────┐                              │
│   │ report_issues.json│    │ outputs/         │                              │
│   │ (human feedback) │    │ (agent outputs)  │                              │
│   └────────┬─────────┘    └────────┬─────────┘                              │
│            │                       │                                         │
│            ▼                       ▼                                         │
│   ┌─────────────────────────────────────────┐                               │
│   │         STEP 1: Assign Feedback          │                               │
│   │         (assign_feedback.py)             │                               │
│   │                                          │                               │
│   │  - Load high severity issues             │                               │
│   │  - Use LLM to assign to components       │                               │
│   │  - Output: assignments.json              │                               │
│   └────────────────────┬────────────────────┘                               │
│                        │                                                     │
│                        ▼                                                     │
│   ┌─────────────────────────────────────────┐                               │
│   │       STEP 2: Generate Improvements      │                               │
│   │       (generate_improvements.py)         │                               │
│   │                                          │                               │
│   │  - Analyze root causes                   │                               │
│   │  - Suggest generalizable fixes           │                               │
│   │  - Output: improvements.json             │                               │
│   └────────────────────┬────────────────────┘                               │
│                        │                                                     │
│                        ▼                                                     │
│   ┌─────────────────────────────────────────┐                               │
│   │        STEP 3: Improve Prompts           │                               │
│   │        (improve_prompts.py)              │                               │
│   │                                          │                               │
│   │  - Apply prompt engineering techniques   │                               │
│   │  - Generate improved prompt text         │                               │
│   │  - Output: agent/prompts/v{N}.yaml       │                               │
│   └────────────────────┬────────────────────┘                               │
│                        │                                                     │
│                        ▼                                                     │
│   ┌──────────────────────────────────────────┐                              │
│   │  agent/prompts/v{N+1}.yaml (new version) │                              │
│   └──────────────────────────────────────────┘                              │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Evaluator

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                             EVALUATOR                                        │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│   ┌─────────────┐         ┌─────────────┐                                   │
│   │  Report A   │         │  Report B   │                                   │
│   │  (v1)       │         │  (v2)       │                                   │
│   └──────┬──────┘         └──────┬──────┘                                   │
│          │                       │                                           │
│          └───────────┬───────────┘                                          │
│                      │                                                       │
│                      ▼                                                       │
│            ┌─────────────────┐                                              │
│            │   LLM Judge     │                                              │
│            │                 │                                              │
│            │  Criteria:      │                                              │
│            │  - Comprehensive│                                              │
│            │  - Accuracy     │                                              │
│            │  - Clarity      │                                              │
│            │  - Depth        │                                              │
│            │  - Actionable   │                                              │
│            └────────┬────────┘                                              │
│                     │                                                        │
│                     ▼                                                        │
│            ┌─────────────────┐                                              │
│            │  Winner + Scores│                                              │
│            │  + Reasoning    │                                              │
│            └─────────────────┘                                              │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## Installation

```bash
# Clone the repository
cd /path/to/deep_research_agent

# Install dependencies
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your API keys:
# OPENAI_API_KEY=your_openai_key
# TAVILY_API_KEY=your_tavily_key
```

### Requirements

- Python 3.10+
- OpenAI API key
- Tavily API key

---

## Usage

### Running the Research Agent

The research agent takes a query and generates a comprehensive research report.

```bash
# Basic usage
python -m agent.main "Your research question here"

# Example
python -m agent.main "What are the benefits and risks of remote work?"
```

**Output:** Creates a timestamped folder in `outputs/` containing:
- `brief.json` - Research brief with topic, scope, questions
- `research.json` - Search results and findings
- `report.json` - Structured report
- `report.md` - Markdown formatted report
- `metadata.json` - Query and prompt version info

**To use a different prompt version**, edit `agent/prompts.py`:
```python
PROMPT_FILE = "v2.yaml"  # Change from v1.yaml to v2.yaml
```

---

### Running the Feedback Pipeline

The feedback pipeline processes human feedback to generate improved prompts.

#### Step 0: Prepare Human Feedback

Edit `feedback_1/report_issues.json` with identified issues:

```json
{
  "issues": [
    {
      "issue_id": "ISSUE-001",
      "issue_description": "Report lacks cost analysis",
      "desired_behavior": "Include economic implications",
      "severity": "high",
      "char_span": [117, 1152],
      "problematic_text": null,

    }
  ]
}
```

#### Step 1: Run the Full Pipeline

```bash
# Run all steps at once
python -m feedback_1.main
```

#### Or Run Individual Steps

```bash
# Step 1: Assign issues to components
python -m feedback_1.assign_feedback

# Step 2: Generate improvements
python -m feedback_1.generate_improvements

# Step 3: Generate improved prompts
python -m feedback_1.improve_prompts
```

**Output:**
- `feedback_1/assignments.json` - Issues assigned to components
- `feedback_1/improvements.json` - Suggested improvements
- `feedback_1/improved_prompts_v{N}.json` - Detailed improvement metadata
- `agent/prompts/v{N}.yaml` - New prompt file ready for use

---

### Running the Evaluator

Compare two reports to determine which is better.

```bash
# Using output directories
python -m evaluator.main outputs/20260205_204135_v1 outputs/20260205_204346_v2

# Using report files directly
python -m evaluator.main path/to/report_a.json path/to/report_b.json

# With custom query
python -m evaluator.main outputs/v1_run outputs/v2_run --query "Your query"

# Save results to file
python -m evaluator.main outputs/v1_run outputs/v2_run --output results.json
```

**Evaluation Criteria (0-10 each):**
1. Comprehensiveness - Full coverage of query
2. Accuracy & Citations - Claims supported by sources
3. Structure & Clarity - Organization and readability
4. Depth of Analysis - Beyond surface-level
5. Actionability - Practical insights

---

## Project Structure

```
deep_research_agent/
├── agent/                      # Research Agent
│   ├── __init__.py
│   ├── main.py                 # Entry point
│   ├── config.py               # API clients and settings
│   ├── models.py               # Pydantic data models
│   ├── prompts.py              # Prompt loading utilities
│   ├── brief_generator.py      # Generates research brief
│   ├── research_agent.py       # Conducts web research
│   ├── report_generator.py     # Generates final report
│   ├── output.py               # Saves outputs to files
│   └── prompts/                # Prompt versions (YAML)
│       ├── v1.yaml             # Baseline prompts
│       └── v2.yaml             # Improved prompts
│
├── feedback_1/                 # Feedback Pipeline
│   ├── __init__.py
│   ├── main.py                 # Run full pipeline
│   ├── assign_feedback.py      # Assign issues to components
│   ├── generate_improvements.py # Generate improvement suggestions
│   ├── improve_prompts.py      # Apply improvements to prompts
│   ├── report_issues.json      # Human feedback input
│   ├── assignments.json        # Component assignments
│   └── improvements.json       # Generated improvements
│
├── evaluator/                  # LLM-as-Judge Evaluator
│   ├── __init__.py
│   └── main.py                 # Compare two reports
│
├── outputs/                    # Generated outputs
│   └── {timestamp}_{version}/  # Per-run output folders
│
├── requirements.txt
├── .env                        # API keys (not committed)
└── README.md
```

---

## Component Details

### Agent Components

| Component | File | Purpose |
|-----------|------|---------|
| **Brief Generator** | `brief_generator.py` | Converts user query into structured research brief with topic, scope, key questions, and search strategy |
| **Research Agent** | `research_agent.py` | Iteratively searches web using Tavily, analyzes results, extracts insights. Uses ReAct-style loop |
| **Report Generator** | `report_generator.py` | Synthesizes findings into structured report with executive summary, sections, conclusion, and sources |

### Feedback Components

| Component | File | Purpose |
|-----------|------|---------|
| **Assign Feedback** | `assign_feedback.py` | Uses LLM to assign reported issues to responsible components (Brief/Research/Report) |
| **Generate Improvements** | `generate_improvements.py` | Analyzes root causes and suggests generalizable prompt improvements |
| **Improve Prompts** | `improve_prompts.py` | Applies prompt engineering techniques to generate improved prompt text |

### Prompt Engineering Techniques Used

- **Chain of Thought** - Step-by-step reasoning instructions
- **Self-Verification** - Validation checks before output
- **Few-Shot Examples** - Good/bad output examples
- **Schema Enforcement** - Required output fields
- **Guardrails** - Explicit constraints

---

## Limitations and Future Work

### 1. Advanced deep research agent : multi-agent, advanced tool use, user intent, memory,  multi-step reasoning

### 2. All queries are treated equally. There can improvements based on query type or domain 

### 3. Human Feedback Quality Dependency

### 4. LLM-as-Judge Limitations

### 5. Batch processing for handling large number of human feedbacks

### 6. Better prompt improvement steps such as prompt compression as opposed to linear improvments.

### 7. Reinforcement Learning from Feedback

### 8. Component-Specific Evaluation

### 9. Evaluate on large dataset

### 10. No way to add extra tools such as thinking, summarization or seperate component such as planner and seperate verifier

---


## Quick Reference

### 1. Run Research Agent

```bash
cd /Users/aishwarya/Documents/deep_research/deep_research_agent

# Generate report for human feedback PROMPT_FILE = "v1.yaml" 

python -m agent.main "What are the latest developments in AI agents?"

# Run with a research query using 
python -m agent.main "What are the benefits and risks of remote work?"
```

**Output:** `outputs/{timestamp}_{version}/` containing `brief.json`, `research.json`, `report.json`, `report.md`, `metadata.json`

### 2. Run Feedback Pipeline

```bash
# Run full pipeline (all 3 steps)
python -m feedback_1.main

# Or run individual steps
python -m feedback_1.assign_feedback      # Step 1: Assign issues to components
python -m feedback_1.generate_improvements # Step 2: Generate improvements
python -m feedback_1.improve_prompts       # Step 3: Generate improved prompts
```

**Input:** `feedback_1/report_issues.json` (human feedback)
**Output:** `agent/prompts/v{N}.yaml` (new prompt version)

### 3. Run Evaluator (LLM-as-Judge)

```bash
# Compare two report outputs
python -m evaluator.main outputs/20260205_204135_v1 outputs/20260205_204346_v2

# With custom query
python -m evaluator.main outputs/20260205_204135_v1 outputs/20260205_204346_v2 --query "What are the benefits and risks of remote work?"

# Save results to file
python -m evaluator.main outputs/20260205_204135_v1 outputs/20260205_204346_v2 --output evaluation_results.json
```

### 4. Change Prompt Version

Edit `agent/prompts.py` line 7:
```python
PROMPT_FILE = "v2.yaml"  # Change from v1.yaml to use improved prompts
```

---

## License

MIT License
