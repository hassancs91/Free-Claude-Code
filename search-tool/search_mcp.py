"""Web search for Claude Code with a free model: one tool, web_search, through DuckDuckGo. No key.

Claude Code starts it by itself after you add it once (see the README of the project):

    claude mcp add --scope user search -- python FULL-PATH/search_mcp.py
"""

import html
import json
import re
import sys
import urllib.parse
import urllib.request

TOOL = {
    "name": "web_search",
    "description": "Search the web. Returns the top results: title, address and a short text.",
    "inputSchema": {
        "type": "object",
        "properties": {"query": {"type": "string", "description": "What to search for"}},
        "required": ["query"],
    },
}
AGENT = "Mozilla/5.0 (X11; Linux x86_64; rv:128.0) Gecko/20100101 Firefox/128.0"
LINK = re.compile(r'<a[^>]*class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', re.S)
SNIPPET = re.compile(r'class="result__snippet"[^>]*>(.*?)</a>', re.S)


def clean(text: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", text)).strip()


def read_page(query: str) -> str:
    address = "https://html.duckduckgo.com/html/?" + urllib.parse.urlencode({"q": query})
    request = urllib.request.Request(address, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(request, timeout=20) as reply:
        return reply.read().decode("utf-8", "replace")


def results(page: str) -> str:
    """The first six results of DuckDuckGo's page as text: title, address, short text."""
    snippets = [clean(s) for s in SNIPPET.findall(page)]
    lines = []
    for index, (link, title) in enumerate(LINK.findall(page)[:6]):
        target = urllib.parse.parse_qs(urllib.parse.urlparse(html.unescape(link)).query)
        link = target.get("uddg", [link])[0]
        text = snippets[index] if index < len(snippets) else ""
        lines.append(f"{index + 1}. {clean(title)}\n   {link}\n   {text}")
    return "\n".join(lines)


def search(query: str) -> str:
    try:
        page = read_page(query)
    except OSError as error:
        return f"The search failed ({type(error).__name__})."
    if "bots use DuckDuckGo" in page:  # its "are you human" page: stop, never try to pass it
        return (
            "DuckDuckGo is refusing automatic searches right now, so nothing was searched. "
            "Tell the user this, and don't answer from memory as if you had searched."
        )
    return results(page) or "No results."


def main() -> None:
    sys.stdin.reconfigure(encoding="utf-8")  # Windows would read it in another alphabet
    for line in sys.stdin:
        try:
            message = json.loads(line)
        except ValueError:
            continue
        if "id" not in message:
            continue
        method = message.get("method")
        if method == "initialize":
            version = message.get("params", {}).get("protocolVersion", "2024-11-05")
            result = {
                "protocolVersion": version,
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "search", "version": "1"},
            }
        elif method == "tools/list":
            result = {"tools": [TOOL]}
        elif method == "tools/call":
            query = str(message.get("params", {}).get("arguments", {}).get("query", ""))[:300]
            result = {"content": [{"type": "text", "text": search(query)}]}
        else:
            result = {}
        print(json.dumps({"jsonrpc": "2.0", "id": message["id"], "result": result}), flush=True)


if __name__ == "__main__":
    main()
