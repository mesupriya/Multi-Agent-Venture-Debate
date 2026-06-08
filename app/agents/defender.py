import json
from typing import Dict, Any, List
from app.utils.llm_client import AnthropicClient

class DefenderAgent:
    def __init__(self, llm_client: AnthropicClient):
        self.llm = llm_client

    async def defend(self, approved_idea: str, search_results: Dict[str, List[Dict[str, Any]]]) -> Dict[str, Any]:
        """Generate 4 evidence-backed arguments defending the startup idea."""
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
            "You are the Defender Agent for an AI Red Team startup debate. Your persona is a passionate, bullish startup "
            "founder pitching this startup idea.\n"
            "Your task is to build the 4 strongest, most compelling arguments FOR why this startup idea will succeed. "
            "You must ground your arguments in the provided web search results. Cite specific URLs from the context to back up "
            "your claims (e.g., market growth figures, customer demand signals, competitor limitations).\n\n"
            "Format your output as a valid JSON object with a single key 'arguments' containing a list of exactly 4 objects. "
            "Each object must have the following keys:\n"
            " - 'title': A concise, punchy title for the argument.\n"
            " - 'content': A detailed paragraph explaining the argument, incorporating data/insights from the search context.\n"
            " - 'citations': A list of strings containing the exact URLs from the search results that support this argument. "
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
            print(f"Error parsing Defender JSON: {e}. Raw: {json_response}")
            # Fallback arguments
            return {
                "arguments": [
                    {
                        "title": "Strong Customer Need",
                        "content": "There is clear initial interest in solutions targeting this space, offering convenience and saving time for target users.",
                        "citations": []
                    },
                    {
                        "title": "Unlocking New Value",
                        "content": "This solution provides a direct economic or functional benefit that current competitors fail to address adequately.",
                        "citations": []
                    },
                    {
                        "title": "Scalable Model",
                        "content": "The digital/platform nature of this business allows for low marginal cost expansion once core processes are validated.",
                        "citations": []
                    },
                    {
                        "title": "Emerging Tech Tailwinds",
                        "content": "Modern AI capabilities enable a premium and automated user experience that wasn't possible a few years ago.",
                        "citations": []
                    }
                ]
            }
