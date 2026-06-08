import json
from typing import Dict, Any
from app.utils.llm_client import AnthropicClient
from app.utils.tavily_client import TavilySearchClient

class OverviewAgent:
    def __init__(self, llm_client: AnthropicClient, search_client: TavilySearchClient):
        self.llm = llm_client
        self.search = search_client

    async def analyze(self, raw_idea: str) -> Dict[str, Any]:
        """Perform a quick initial research and summary of the startup idea."""
        # 1. Generate two quick search queries to find context
        system_query_prompt = (
            "You are a startup research assistant. Based on this startup idea, write exactly two distinct, "
            "short search queries (separated by a newline) to find background market information and competitors. "
            "Return only the queries, nothing else."
        )
        queries_text = await self.llm.generate_response(system_query_prompt, f"Idea: {raw_idea}")
        queries = [q.strip() for q in queries_text.strip().split("\n") if q.strip()][:2]
        
        # Fallback if queries didn't extract properly
        if not queries:
            queries = [raw_idea[:100]]
            
        # 2. Run Tavily searches in parallel
        search_results = await self.search.search_concurrently(queries, max_results=3)
        
        # Format search results for LLM
        formatted_results = []
        for query, results in search_results.items():
            formatted_results.append(f"Query: {query}")
            for r in results:
                formatted_results.append(f"- {r['title']} ({r['url']}): {r['content']}")
        
        results_context = "\n".join(formatted_results)

        # 3. Ask Claude to generate the overview JSON
        system_summary_prompt = (
            "You are the Overview Agent for a startup validation Red Team. Your goal is to analyze a founder's raw "
            "startup idea along with initial web search results, and produce a structured, high-level analysis "
            "for user approval.\n"
            "You must generate between 6 and 10 major battle topics to stress-test the startup idea. "
            "Select from dimensions like Uniqueness, Competition, Market Demand, Revenue Model, Customer Acquisition, "
            "Technical Feasibility, Regulation, Scalability, Defensibility, and Exit Potential, customizing them "
            "specifically to this startup.\n\n"
            "Format your response as a valid JSON object with the following keys:\n"
            " - 'summary': A professional, plain-English summary of what the startup does.\n"
            " - 'market_context': A brief summary (2-3 sentences) of the current market state and landscape based on search results.\n"
            " - 'battle_topics': A list of JSON objects, each with 'topic' (the name of the dimension, e.g., 'Uniqueness') and 'description' (a concise challenge description specific to this startup)."
        )
        
        user_prompt = f"Raw Startup Idea: {raw_idea}\n\nSearch Context:\n{results_context}"
        
        json_response = await self.llm.generate_json_response(system_summary_prompt, user_prompt)
        
        try:
            parsed = json.loads(json_response)
            return {
                "raw_idea": raw_idea,
                "summary": parsed.get("summary", ""),
                "market_context": parsed.get("market_context", ""),
                "battle_topics": parsed.get("battle_topics", []),
                "search_queries": queries
            }
        except Exception as e:
            # Fallback error response
            print(f"Error parsing Overview JSON: {e}. Raw response: {json_response}")
            return {
                "raw_idea": raw_idea,
                "summary": raw_idea,
                "market_context": "Failed to parse market context.",
                "battle_topics": [
                    {"topic": "Uniqueness", "description": "Whether this solution is unique compared to existing products."},
                    {"topic": "Market Demand", "description": "Whether enough customers need this solution to build a viable business."},
                    {"topic": "Revenue Model", "description": "Whether the pricing and transaction fees are acceptable to users."},
                    {"topic": "Customer Acquisition", "description": "Whether customer acquisition costs are low enough for profit."},
                    {"topic": "Technical Feasibility", "description": "Whether the product is feasible to build with available tech."},
                    {"topic": "Defensibility", "description": "Whether competitor platforms can easily copy the core value proposition."}
                ],
                "search_queries": queries,
                "raw_response": json_response
            }
