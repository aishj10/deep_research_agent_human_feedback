"""Research agent - performs iterative web research using Tavily."""

import json
from .config import openai_client, tavily_client, MODEL_NAME, MAX_RESEARCH_ITERATIONS
from .models import ResearchBrief, ResearchFindings, SearchResult
from .prompts import RESEARCH_AGENT_SYSTEM_PROMPT, RESEARCH_DECISION_PROMPT

TAVILY_SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "tavily_search",
        "description": "Search the web for current information on a topic.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"}
            },
            "required": ["query"]
        }
    }
}


def execute_tavily_search(query: str) -> list[SearchResult]:
    """Execute a Tavily search and return results."""
    print(f"    Searching: {query}")

    response = tavily_client.search(query=query, search_depth="advanced", max_results=5)

    results = []
    for r in response.get("results", []):
        results.append(SearchResult(
            title=r.get("title", ""),
            url=r.get("url", ""),
            content=r.get("content", ""),
            score=r.get("score", 0.0)
        ))

    print(f"    Found {len(results)} results")
    return results


def research(brief: ResearchBrief) -> ResearchFindings:
    """Conduct iterative research based on the research brief."""
    print(f"\nResearching: {brief.topic}")

    findings = ResearchFindings()

    system_prompt = RESEARCH_AGENT_SYSTEM_PROMPT.format(
        topic=brief.topic,
        scope=brief.scope,
        questions="\n".join(f"- {q}" for q in brief.key_questions),
        strategy=brief.search_strategy
    )

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": f"Begin researching: {brief.topic}"}
    ]

    for iteration in range(1, MAX_RESEARCH_ITERATIONS + 1):
        print(f"\n  Iteration {iteration}/{MAX_RESEARCH_ITERATIONS}")

        response = openai_client.chat.completions.create(
            model=MODEL_NAME,
            messages=messages,
            tools=[TAVILY_SEARCH_TOOL],
            tool_choice="auto"
        )

        assistant_message = response.choices[0].message

        if not assistant_message.tool_calls:
            # Agent decided to stop
            if assistant_message.content:
                findings.key_insights = _extract_insights(assistant_message.content)
            break

        # Process tool calls
        for tool_call in assistant_message.tool_calls:
            if tool_call.function.name == "tavily_search":
                args = json.loads(tool_call.function.arguments)
                query = args.get("query", "")

                findings.searches_performed.append(query)
                results = execute_tavily_search(query)
                findings.results.extend(results)

                for r in results:
                    if r.url not in findings.sources:
                        findings.sources.append(r.url)

                # Add to conversation
                results_text = "\n\n".join([
                    f"**{r.title}**\nURL: {r.url}\n{r.content}" for r in results
                ])

                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [{
                        "id": tool_call.id,
                        "type": "function",
                        "function": {"name": tool_call.function.name, "arguments": tool_call.function.arguments}
                    }]
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": f"Search results for '{query}':\n\n{results_text}"
                })

        # Add decision prompt
        messages.append({
            "role": "user",
            "content": RESEARCH_DECISION_PROMPT.format(
                topic=brief.topic,
                questions="\n".join(f"- {q}" for q in brief.key_questions),
                searches="\n".join(f"- {s}" for s in findings.searches_performed),
                insights="\n".join(f"- {i}" for i in findings.key_insights) if findings.key_insights else "None yet"
            )
        })

    # Extract insights if we hit max iterations
    if iteration >= MAX_RESEARCH_ITERATIONS and not findings.key_insights:
        all_content = "\n\n".join([r.content for r in findings.results])
        findings.key_insights = _extract_insights(all_content[:8000])

    print(f"\n  Searches: {len(findings.searches_performed)}, Sources: {len(findings.sources)}")
    return findings


def _extract_insights(content: str) -> list[str]:
    """Extract key insights from content."""
    response = openai_client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": "Extract 5-10 key insights as a JSON object with 'insights' array."},
            {"role": "user", "content": f"Extract key insights from:\n\n{content}"}
        ],
        response_format={"type": "json_object"}
    )

    try:
        data = json.loads(response.choices[0].message.content)
        if isinstance(data, dict) and "insights" in data:
            return data["insights"]
        elif isinstance(data, list):
            return data
    except (json.JSONDecodeError, KeyError):
        pass

    return []
