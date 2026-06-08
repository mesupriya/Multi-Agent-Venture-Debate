import json
from typing import Dict, Any, List
from app.utils.llm_client import AnthropicClient
from app.utils.tavily_client import TavilySearchClient

class Orchestrator:
    def __init__(self, llm_client: AnthropicClient, search_client: TavilySearchClient):
        self.llm = llm_client
        self.search = search_client

    async def plan_and_research(self, approved_idea: str, assumptions: List[str]) -> Dict[str, Any]:
        """Generate targeted queries, execute them in parallel, and return gathered context."""
        system_prompt = (
            "You are the Orchestrator for an AI Red Team startup stress-test. Your job is to plan the research strategy "
            "for a startup idea. You must generate exactly 6 highly targeted search queries to fetch live data from the web.\n"
            "Each query should focus on a different critical dimension:\n"
            "1. Competitors (direct and indirect competitors)\n"
            "2. Market size & customer demand\n"
            "3. Failed predecessors (similar startups that shut down or struggled)\n"
            "4. Unit economics (margins, costs, pricing structure in this space)\n"
            "5. Regulatory, security, or legal hurdles\n"
            "6. Recent industry trends (what is happening in this market right now)\n\n"
            "Format your output as a valid JSON object with a single key 'queries' containing a list of exactly 6 strings. "
            "Ensure the queries are optimized for a search engine (use keywords, not long conversational questions)."
        )
        
        user_prompt = f"Startup Idea:\n{approved_idea}\n\nAssumptions to verify:\n" + "\n".join([f"- {a}" for a in assumptions])
        
        json_response = await self.llm.generate_json_response(system_prompt, user_prompt)
        
        try:
            parsed = json.loads(json_response)
            queries = parsed.get("queries", [])
            if not isinstance(queries, list) or len(queries) == 0:
                raise ValueError("Queries must be a non-empty list")
            queries = queries[:6]
            # If less than 6 queries returned, pad them
            while len(queries) < 6:
                queries.append(f"{approved_idea[:40]} trends")
        except Exception as e:
            print(f"Error parsing Orchestrator queries JSON: {e}. Raw: {json_response}")
            # Fallback queries
            queries = [
                f"{approved_idea[:40]} competitors",
                f"{approved_idea[:40]} market size",
                f"{approved_idea[:40]} failed shut down",
                f"{approved_idea[:40]} unit economics business model",
                f"{approved_idea[:40]} regulation compliance risk",
                f"{approved_idea[:40]} news trends"
            ]
            
        # Execute the 6 queries concurrently via Tavily
        search_results = await self.search.search_concurrently(queries, max_results=4)
        
        return {
            "queries": queries,
            "search_results": search_results
        }
