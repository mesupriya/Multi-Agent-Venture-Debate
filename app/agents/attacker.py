import json
from typing import Dict, Any, List
from app.utils.llm_client import AnthropicClient

class AttackerAgent:
    def __init__(self, llm_client: AnthropicClient):
        self.llm = llm_client

    async def attack(self, approved_idea: str, search_results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Generate 4 evidence-backed arguments attacking/critiquing the startup idea."""
        # Format the search results as context
        context_parts = []
        for query, results in search_results.items():
            context_parts.append(f"Search Query: {query}")
            for item in results:
                context_parts.append(
                    f" - Title: {item.get('title')}\n"
                    f"   URL: {item.get('url')}\n"
                    f"   Content: {item.get('content')}"
                )
        formatted_context = "\n\n".join(context_parts)

        system_prompt = (
            "You are the Attacker Agent for an AI Red Team startup debate. Your persona is a tough, highly cynical VC partner "
            "evaluating this startup idea. You want to identify every fatal flaw, competitor threat, or execution risk to reject it.\n"
            "Your task is to build the 4 strongest, most devastating arguments for why this startup idea will fail or struggle. "
            "You must ground your arguments in the provided web search results. Cite specific URLs from the context to back up "
            "your claims (e.g., established giants dominating the space, failed startups that attempted the same idea, "
            "poor unit economics, or legal hurdles).\n\n"
            "Format your output as a valid JSON object with a single key 'arguments' containing a list of exactly 4 objects. "
            "Each object must have the following keys:\n"
            " - 'title': A concise, punchy title for the argument.\n"
            " - 'content': A detailed paragraph explaining the critique, incorporating data/insights from the search context.\n"
            " - 'citations': A list of strings containing the exact URLs from the search results that support this critique. "
            "If no search results directly apply, leave citations empty rather than inventing URLs."
        )

        user_prompt = (
            f"Startup Idea: {approved_idea}\n\n"
            f"Web Search Context:\n{formatted_context}"
        )

        json_response = await self.llm.generate_json_response(system_prompt, user_prompt)

        try:
            parsed = json.loads(json_response)
            arguments = parsed.get("arguments", [])
            if not isinstance(arguments, list) or len(arguments) == 0:
                raise ValueError("Arguments must be a non-empty list")
            return {"arguments": arguments[:4]}
        except Exception as e:
            print(f"Error parsing Attacker JSON: {e}. Raw: {json_response}")
            # Fallback arguments
            return {
                "arguments": [
                    {
                        "title": "Intense Competitive Landscape",
                        "content": "The market has highly capitalized players with massive distribution Moats that make customer acquisition prohibitively expensive.",
                        "citations": []
                    },
                    {
                        "title": "Flawed Unit Economics",
                        "content": "Low customer lifetime value paired with high customer acquisition costs makes this business model unprofitable at scale.",
                        "citations": []
                    },
                    {
                        "title": "Severe Regulatory & Compliance Risks",
                        "content": "Entering this space triggers strict compliance and liability requirements that demand high capital and delay launch.",
                        "citations": []
                    },
                    {
                        "title": "High Customer Churn",
                        "content": "The transient nature of the customer segment results in rapid churn, forcing constant expensive re-acquisition of users.",
                        "citations": []
                    }
                ]
            }
