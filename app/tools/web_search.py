import os
import time
from typing import Dict, Any
import requests
from .base import Tool


class WebSearchTool(Tool):
    """Real web search tool using SerpAPI.
    
    Provides real search results from Google via SerpAPI.
    Requires SERPAPI_API_KEY environment variable.
    """
    name = "WebSearchTool"
    description = "Search the web for factual information using Google Search via SerpAPI"
    input_schema = {
        "query": "string (required)",
        "max_results": "integer (optional, default: 5)"
    }
    
    SERPAPI_BASE_URL = "https://serpapi.com/search"
    DEFAULT_TIMEOUT = 10
    MAX_RETRIES = 3
    RETRY_DELAY = 1
    MAX_QUERY_LENGTH = 2000

    def __init__(self):
        """Initialize WebSearchTool with SerpAPI key."""
        self.api_key = os.getenv("SERPAPI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "SERPAPI_API_KEY environment variable not set. "
                "Get a free key at https://serpapi.com/"
            )

    def run(self, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a web search using SerpAPI.
        
        Args:
            arguments: Dict with 'query' (required) and optional 'max_results'
            
        Returns:
            Dict with status, query, results_count, and list of search results
            
        Raises:
            ValueError: If query is missing or empty
            Exception: If search fails after retries
        """
        query = arguments.get("query", "").strip()
        if not query:
            raise ValueError("query is required and cannot be empty")
        
        if len(query) > self.MAX_QUERY_LENGTH:
            raise ValueError(f"Query exceeds maximum length of {self.MAX_QUERY_LENGTH} characters")
        
        max_results = arguments.get("max_results", 5)
        if not isinstance(max_results, int) or max_results < 1:
            max_results = 5

        return self._search_with_retry(query, max_results)

    def _search_with_retry(self, query: str, max_results: int) -> Dict[str, Any]:
        """Execute search with retry logic for transient failures.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            Formatted search results dictionary
        """
        last_error = None
        
        for attempt in range(self.MAX_RETRIES):
            try:
                return self._execute_search(query, max_results)
            except requests.exceptions.Timeout:
                last_error = f"Search timeout (attempt {attempt + 1}/{self.MAX_RETRIES})"
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
            except requests.exceptions.ConnectionError as e:
                last_error = f"Connection error: {str(e)}"
                if attempt < self.MAX_RETRIES - 1:
                    time.sleep(self.RETRY_DELAY * (attempt + 1))
            except Exception as e:
                # Don't retry on API errors (429, 401, etc.)
                raise Exception(
                    f"Web search failed for query '{query}': {str(e)}"
                ) from e
        
        raise Exception(
            f"Web search failed after {self.MAX_RETRIES} retries: {last_error}"
        )

    def _execute_search(self, query: str, max_results: int) -> Dict[str, Any]:
        """Execute single search request to SerpAPI.
        
        Args:
            query: Search query string
            max_results: Maximum number of results to return
            
        Returns:
            Formatted search results dictionary
            
        Raises:
            Exception: If API call fails or response is invalid
        """
        params = {
            "q": query,
            "api_key": self.api_key,
            "num": max_results,
            "engine": "google"
        }
        
        try:
            response = requests.get(
                self.SERPAPI_BASE_URL,
                params=params,
                timeout=self.DEFAULT_TIMEOUT
            )
            response.raise_for_status()
        except requests.exceptions.HTTPError as e:
            # response is guaranteed to exist here because we just got it
            status_code = e.response.status_code if hasattr(e, 'response') else response.status_code
            if status_code == 401:
                raise Exception(
                    "Invalid SERPAPI_API_KEY. Get a free key at https://serpapi.com/"
                ) from e
            elif status_code == 429:
                raise Exception(
                    "SerpAPI rate limit exceeded. Please try again later."
                ) from e
            else:
                error_text = e.response.text if hasattr(e, 'response') else response.text
                raise Exception(
                    f"SerpAPI HTTP {status_code}: {error_text}"
                ) from e
        except requests.exceptions.RequestException as e:
            raise Exception(
                f"SerpAPI request failed: {str(e)}"
            ) from e

        try:
            data = response.json()
        except ValueError as e:
            raise Exception(
                f"Invalid JSON response from SerpAPI: {str(e)}"
            ) from e

        # Validate response structure
        if "error" in data:
            raise Exception(f"SerpAPI error: {data['error']}")

        # Extract organic results
        organic_results = data.get("organic_results", [])
        
        if not organic_results:
            return {
                "status": "success",
                "query": query,
                "results_count": 0,
                "results": [],
                "message": f"No results found for '{query}'"
            }
        
        # Format results
        formatted_results = [
            {
                "title": result.get("title", ""),
                "snippet": result.get("snippet", ""),
                "link": result.get("link", ""),
                "source": result.get("source", "Unknown")
            }
            for result in organic_results[:max_results]
        ]
        
        return {
            "status": "success",
            "query": query,
            "results_count": len(formatted_results),
            "results": formatted_results
        }
