import pytest
from unittest.mock import AsyncMock, MagicMock
from wikipathfinder.bfs import WikiPathFinder, PathNotFoundError

@pytest.fixture
def mock_api():
    api = AsyncMock()
    api.resolve_redirect.side_effect = lambda x: x
    return api

@pytest.mark.asyncio
async def test_find_path_direct_link(mock_api):
    # A -> B
    mock_api.get_outlinks.side_effect = lambda node: {"B"} if node == "A" else set()
    mock_api.get_inlinks.side_effect = lambda node: {"A"} if node == "B" else set()
    
    finder = WikiPathFinder(api_client=mock_api)
    clicks, path, _, _ = await finder.find_path("A", "B")
    
    assert clicks == 1
    assert path == ["A", "B"]

@pytest.mark.asyncio
async def test_find_path_two_hops(mock_api):
    # A -> B -> C
    
    async def mock_get_outlinks(node):
        if node == "A": return {"B"}
        if node == "B": return {"C"}
        return set()
        
    async def mock_get_inlinks(node):
        if node == "C": return {"B"}
        if node == "B": return {"A"}
        return set()
        
    mock_api.get_outlinks.side_effect = mock_get_outlinks
    mock_api.get_inlinks.side_effect = mock_get_inlinks
    
    finder = WikiPathFinder(api_client=mock_api)
    clicks, path, _, _ = await finder.find_path("A", "C")
    
    assert clicks == 2
    assert path == ["A", "B", "C"]

@pytest.mark.asyncio
async def test_find_path_no_path(mock_api):
    # A -> B, C -> D (disconnected)
    mock_api.get_outlinks.return_value = set()
    mock_api.get_inlinks.return_value = set()
    
    finder = WikiPathFinder(api_client=mock_api, max_depth=2)
    with pytest.raises(PathNotFoundError):
        await finder.find_path("A", "C")

@pytest.mark.asyncio
async def test_find_path_same_node(mock_api):
    finder = WikiPathFinder(api_client=mock_api)
    clicks, path, _, _ = await finder.find_path("A", "A")
    assert clicks == 0
    assert path == ["A"]
