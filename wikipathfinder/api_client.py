import asyncio
import aiohttp
from typing import Set, Tuple, Optional
from . import config
from .cache import LinkCache

class MediaWikiClient:
    def __init__(self, cache: LinkCache, session: Optional[aiohttp.ClientSession] = None):
        self.cache = cache
        self._session = session
        self._semaphore = asyncio.Semaphore(config.CONCURRENCY_LIMIT)
        self._owns_session = False

    async def get_session(self) -> aiohttp.ClientSession:
        if self._session is None:
            self._session = aiohttp.ClientSession(
                headers={"User-Agent": config.USER_AGENT},
                timeout=aiohttp.ClientTimeout(total=config.HTTP_TIMEOUT),
                connector=aiohttp.TCPConnector(limit=config.CONCURRENCY_LIMIT)
            )
            self._owns_session = True
        return self._session

    async def close(self):
        if self._owns_session and self._session:
            await self._session.close()

    async def _fetch(self, params: dict) -> dict:
        import random
        session = await self.get_session()
        params["format"] = "json"
        
        for attempt in range(config.MAX_RETRIES):
            try:
                async with self._semaphore:
                    async with session.get(config.API_BASE_URL, params=params) as response:
                        if response.status in (429, 502, 503, 504):
                            if attempt == config.MAX_RETRIES - 1:
                                raise aiohttp.ClientError(f"HTTP {response.status}")
                            # Rate limited or server error, backoff
                            await asyncio.sleep((2 ** attempt) + random.uniform(0, 1))
                            continue
                        response.raise_for_status()
                        return await response.json()
            except aiohttp.ClientError as e:
                if attempt == config.MAX_RETRIES - 1:
                    print(f"API Error fetching {params.get('titles')}: {e}")
                    raise
                await asyncio.sleep((2 ** attempt) + random.uniform(0, 1))
                
        raise Exception("Exhausted retries")

    async def resolve_redirect(self, title: str) -> str:
        """Resolves a Wikipedia page title to its final destination."""
        params = {
            "action": "query",
            "titles": title,
            "redirects": "1",
        }
        data = await self._fetch(params)
        
        query = data.get("query", {})
        redirects = query.get("redirects", [])
        if redirects:
            # Usually we just care about the final one for our start/end
            return redirects[-1]["to"]
            
        pages = query.get("pages", {})
        for page_id, page_data in pages.items():
            if page_id == "-1":
                raise ValueError(f"Page '{title}' does not exist on Wikipedia.")
            return page_data["title"]
            
        return title

    async def get_outlinks(self, title: str) -> Set[str]:
        """Gets all outgoing links from a page."""
        cached = self.cache.get_links(title, 'outlinks')
        if cached is not None:
            return cached

        params = {
            "action": "query",
            "prop": "links",
            "titles": title,
            "pllimit": "max",
            "plnamespace": "0",
        }
        
        links = set()
        while True:
            data = await self._fetch(params)
            pages = data.get("query", {}).get("pages", {})
            
            for page in pages.values():
                if "links" in page:
                    for link in page["links"]:
                        links.add(link["title"])
                        
            if "continue" in data:
                params.update(data["continue"])
            else:
                break
                
        self.cache.set_links(title, 'outlinks', links)
        return links

    async def get_inlinks(self, title: str) -> Set[str]:
        """Gets all incoming links (backlinks) to a page."""
        cached = self.cache.get_links(title, 'inlinks')
        if cached is not None:
            return cached

        params = {
            "action": "query",
            "prop": "linkshere",
            "titles": title,
            "lhlimit": "max",
            "lhnamespace": "0",
        }
        
        links = set()
        while True:
            data = await self._fetch(params)
            pages = data.get("query", {}).get("pages", {})
            
            for page in pages.values():
                if "linkshere" in page:
                    for link in page["linkshere"]:
                        links.add(link["title"])
                        
            if "continue" in data:
                params.update(data["continue"])
            else:
                break
                
        self.cache.set_links(title, 'inlinks', links)
        return links


