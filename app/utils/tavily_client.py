import asyncio
from typing import List, Dict, Any
from tavily import AsyncTavilyClient
from app.config import settings

class TavilySearchClient:
    def __init__(self):
        self.api_key = settings.tavily_api_key
        self._client = None
        self._loop = None

    @property
    def client(self):
        if not self.api_key:
            return None
        try:
            current_loop = asyncio.get_running_loop()
        except RuntimeError:
            current_loop = None

        if self._client is None or self._loop != current_loop or (current_loop and current_loop.is_closed()):
            self._client = AsyncTavilyClient(api_key=self.api_key)
            self._loop = current_loop
        return self._client

    async def search(self, query: str, max_results: int = 5, search_depth: str = "advanced") -> List[Dict[str, Any]]:
        """Run a single search query asynchronously."""
        if not self.client:
            # Fallback mock data if API key is not present
            return [
                {
                    "title": "Mock Competitor Analysis",
                    "url": "https://example.com/mock-competitor",
                    "content": f"Mock competitor search result for '{query}'. This is placeholder content because TAVILY_API_KEY is not configured."
                }
            ]
        
        try:
            response = await self.client.search(
                query=query,
                max_results=max_results,
                search_depth=search_depth
            )
            results = response.get("results", [])
            return [
                {
                    "title": item.get("title", "No Title"),
                    "url": item.get("url", ""),
                    "content": item.get("content", "")
                }
                for item in results
            ]
        except Exception as e:
            print(f"Tavily search error for query '{query}': {e}")
            return []

    async def search_concurrently(self, queries: List[str], max_results: int = 4) -> Dict[str, List[Dict[str, Any]]]:
        """Run multiple search queries in parallel and return a combined mapping of query to results."""
        tasks = [self.search(query, max_results=max_results) for query in queries]
        results = await asyncio.gather(*tasks)
        return {query: res for query, res in zip(queries, results)}
