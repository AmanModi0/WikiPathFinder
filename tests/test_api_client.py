import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from wikipathfinder.api_client import MediaWikiClient
from wikipathfinder.cache import LinkCache

@pytest.fixture
def mock_cache():
    cache = MagicMock(spec=LinkCache)
    cache.get_links.return_value = None
    return cache

@pytest.fixture
def api_client(mock_cache):
    return MediaWikiClient(cache=mock_cache)

@pytest.mark.asyncio
async def test_resolve_redirect(api_client):
    # Mock _fetch to return a redirect response
    api_client._fetch = AsyncMock(return_value={
        "query": {
            "redirects": [{"from": "US", "to": "United States"}],
            "pages": {"123": {"pageid": 123, "title": "United States"}}
        }
    })
    
    result = await api_client.resolve_redirect("US")
    assert result == "United States"
    api_client._fetch.assert_called_once()

@pytest.mark.asyncio
async def test_get_outlinks_no_continue(api_client, mock_cache):
    api_client._fetch = AsyncMock(return_value={
        "query": {
            "pages": {
                "1": {"title": "A", "links": [{"title": "B"}, {"title": "C"}]}
            }
        }
    })
    
    links = await api_client.get_outlinks("A")
    assert links == {"B", "C"}
    assert api_client._fetch.call_count == 1
    mock_cache.set_links.assert_called_once_with("A", "outlinks", {"B", "C"})

@pytest.mark.asyncio
async def test_get_outlinks_with_continue(api_client, mock_cache):
    api_client._fetch = AsyncMock(side_effect=[
        {
            "continue": {"plcontinue": "123|0"},
            "query": {
                "pages": {
                    "1": {"title": "A", "links": [{"title": "B"}]}
                }
            }
        },
        {
            "query": {
                "pages": {
                    "1": {"title": "A", "links": [{"title": "C"}]}
                }
            }
        }
    ])
    
    links = await api_client.get_outlinks("A")
    assert links == {"B", "C"}
    assert api_client._fetch.call_count == 2
    mock_cache.set_links.assert_called_once_with("A", "outlinks", {"B", "C"})


