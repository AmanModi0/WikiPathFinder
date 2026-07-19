import asyncio
import time
from typing import List, Tuple, Optional
from .api_client import MediaWikiClient
from .config import DEFAULT_MAX_DEPTH

class PathNotFoundError(Exception):
    pass

class WikiPathFinder:
    def __init__(self, api_client: MediaWikiClient, max_depth: int = DEFAULT_MAX_DEPTH):
        self.api = api_client
        self.max_depth = max_depth
        
        # Visited dictionaries: Map Title -> Parent Title
        self.forward_visited = {}
        self.backward_visited = {}
        
        # Frontiers
        self.forward_frontier = set()
        self.backward_frontier = set()

    def _reconstruct_path(self, intersection_node: str) -> List[str]:
        # Path from start to intersection (exclusive of intersection initially to avoid duplication)
        path_forward = []
        curr = intersection_node
        while curr is not None:
            path_forward.append(curr)
            curr = self.forward_visited.get(curr)
        path_forward.reverse()

        # Path from intersection to target
        path_backward = []
        curr = self.backward_visited.get(intersection_node)
        while curr is not None:
            path_backward.append(curr)
            curr = self.backward_visited.get(curr)
            
        return path_forward + path_backward

    async def _expand_forward(self) -> Optional[str]:
        """Expands the forward frontier by one level. Returns intersection node if found."""
        new_frontier = set()
        
        async def fetch_with_node(node):
            return node, await self.api.get_outlinks(node)
            
        tasks = [asyncio.create_task(fetch_with_node(node)) for node in self.forward_frontier]
        
        try:
            for coro in asyncio.as_completed(tasks):
                try:
                    node, outlinks = await coro
                    for neighbor in outlinks:
                        if neighbor not in self.forward_visited:
                            self.forward_visited[neighbor] = node
                            new_frontier.add(neighbor)
                            
                            if neighbor in self.backward_visited:
                                return neighbor # Intersection!
                except Exception as e:
                    print(f"Error fetching: {e}")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
                        
        self.forward_frontier = new_frontier
        return None

    async def _expand_backward(self) -> Optional[str]:
        """Expands the backward frontier by one level. Returns intersection node if found."""
        new_frontier = set()
        
        async def fetch_with_node(node):
            return node, await self.api.get_inlinks(node)
            
        tasks = [asyncio.create_task(fetch_with_node(node)) for node in self.backward_frontier]
        
        try:
            for coro in asyncio.as_completed(tasks):
                try:
                    node, inlinks = await coro
                    for neighbor in inlinks:
                        if neighbor not in self.backward_visited:
                            self.backward_visited[neighbor] = node
                            new_frontier.add(neighbor)
                            
                            if neighbor in self.forward_visited:
                                return neighbor # Intersection!
                except Exception as e:
                    print(f"Error fetching: {e}")
        finally:
            for task in tasks:
                if not task.done():
                    task.cancel()
                        
        self.backward_frontier = new_frontier
        return None

    async def find_path(self, start: str, end: str) -> Tuple[int, List[str], int, float]:
        """
        Finds shortest path between start and end.
        Returns: (clicks, path, pages_explored, time_taken)
        """
        start_time = time.time()
        
        # Resolve redirects first
        start = await self.api.resolve_redirect(start)
        end = await self.api.resolve_redirect(end)
        
        if start == end:
            return 0, [start], 0, time.time() - start_time

        self.forward_visited = {start: None}
        self.backward_visited = {end: None}
        self.forward_frontier = {start}
        self.backward_frontier = {end}
        
        pages_explored = 0
        
        for round_num in range(self.max_depth * 2):
            pages_explored += len(self.forward_frontier) + len(self.backward_frontier)
            print(f"Round {round_num + 1}: Forward frontier size: {len(self.forward_frontier)}, "
                  f"Backward frontier size: {len(self.backward_frontier)}")
                  
            if len(self.forward_frontier) <= len(self.backward_frontier):
                intersection = await self._expand_forward()
            else:
                intersection = await self._expand_backward()
                
            if intersection:
                self.api.cache.flush()
                path = self._reconstruct_path(intersection)
                return len(path) - 1, path, pages_explored, time.time() - start_time
                
            if not self.forward_frontier or not self.backward_frontier:
                self.api.cache.flush()
                break # Dead end
                
            # Sync cache at the end of round
            self.api.cache.flush()
                
        raise PathNotFoundError(f"No path found within depth limit of {self.max_depth}.")
