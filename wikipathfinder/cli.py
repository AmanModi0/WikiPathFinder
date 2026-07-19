import argparse
import asyncio
import sys
from .api_client import MediaWikiClient
from .cache import LinkCache
from .bfs import WikiPathFinder, PathNotFoundError
from .config import DEFAULT_MAX_DEPTH

async def async_main():
    parser = argparse.ArgumentParser(description="Find the shortest path between Wikipedia articles.")
    parser.add_argument("--start", required=True, help="Starting Wikipedia article title")
    parser.add_argument("--end", required=True, help="Target Wikipedia article title")
    parser.add_argument("--max-depth", type=int, default=DEFAULT_MAX_DEPTH,
                        help=f"Max BFS rounds in each direction (default: {DEFAULT_MAX_DEPTH})")
    parser.add_argument("--no-cache", action="store_true", help="Disable local link caching")
    
    args = parser.parse_args()
    
    print(f"Finding path from '{args.start}' to '{args.end}'...")
    
    cache = LinkCache(disabled=args.no_cache)
    
    try:
        api = MediaWikiClient(cache=cache)
        finder = WikiPathFinder(api_client=api, max_depth=args.max_depth)
        
        clicks, path, pages_explored, time_taken = await finder.find_path(args.start, args.end)
        
        print("\n--- Success! ---")
        print(f"Clicks: {clicks}")
        print(f"Path: {' -> '.join(path)}")
        print(f"Pages explored: {pages_explored}")
        print(f"Time taken: {time_taken:.2f} seconds")
        
    except PathNotFoundError as e:
        print(f"\n--- Not Found ---")
        print(e)
        sys.exit(1)
    except Exception as e:
        print(f"\n--- Error ---")
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)
    finally:
        await api.close()
        cache.close()

def main():
    try:
        asyncio.run(async_main())
    except KeyboardInterrupt:
        print("\nSearch cancelled by user.")
        sys.exit(1)

if __name__ == "__main__":
    main()
