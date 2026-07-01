"""
server.py
.mmap 檔案解析 MCP Server

使用 fastmcp 建立本地 MCP Server，提供以下工具：
  - read_mmap       : 讀取並回傳完整階層結構（JSON）
  - mmap_to_markdown: 將 .mmap 轉換為 Markdown 格式
  - search_mmap     : 搜尋包含關鍵字的節點
  - mmap_stats      : 回傳節點統計資訊

啟動方式：
  python server.py
"""

from fastmcp import FastMCP
from mmap_parser import parse_mmap, topic_to_markdown, topic_to_text, search_topics, count_topics
import json
import os

mcp = FastMCP(
    name="mmap-reader",
    instructions=(
        "這是一個 MindManager .mmap 檔案解析工具。\n"
        "可以讀取、搜尋及轉換 .mmap 格式的心智圖檔案。\n"
        "呼叫工具時請提供 .mmap 檔案的完整路徑。"
    ),
)


# ─── 工具定義 ─────────────────────────────────────────────────────────────────

@mcp.tool()
def read_mmap(filepath: str) -> str:
    """
    讀取 .mmap 檔案並以 JSON 格式回傳完整的心智圖階層結構。

    Args:
        filepath: .mmap 檔案的完整路徑，例如 D:/projects/design.mmap

    Returns:
        JSON 格式的心智圖節點樹狀結構
    """
    filepath = os.path.normpath(filepath)
    if not os.path.exists(filepath):
        return json.dumps({"error": f"找不到檔案：{filepath}"}, ensure_ascii=False)
    if not filepath.lower().endswith(".mmap"):
        return json.dumps({"error": "請提供 .mmap 格式的檔案"}, ensure_ascii=False)

    try:
        root = parse_mmap(filepath)
        stats = count_topics(root)
        result = {
            "file": os.path.basename(filepath),
            "stats": stats,
            "root": root.to_dict(),
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def mmap_to_markdown(filepath: str, include_notes: bool = True) -> str:
    """
    將 .mmap 檔案轉換為 Markdown 格式的大綱文字。

    Args:
        filepath: .mmap 檔案的完整路徑
        include_notes: 是否包含節點備註（預設 True）

    Returns:
        Markdown 格式的心智圖內容
    """
    filepath = os.path.normpath(filepath)
    if not os.path.exists(filepath):
        return f"❌ 找不到檔案：{filepath}"
    if not filepath.lower().endswith(".mmap"):
        return "❌ 請提供 .mmap 格式的檔案"

    try:
        root = parse_mmap(filepath)
        md = topic_to_markdown(root, include_notes=include_notes)
        stats = count_topics(root)
        header = (
            f"# {root.text}\n\n"
            f"> 來源檔案：`{os.path.basename(filepath)}`  \n"
            f"> 節點總數：{stats['total_topics']}　最大深度：{stats['max_depth']}\n\n"
            "---\n\n"
        )
        return header + md
    except Exception as e:
        return f"❌ 解析失敗：{e}"


@mcp.tool()
def search_mmap(filepath: str, keyword: str, case_sensitive: bool = False) -> str:
    """
    在 .mmap 檔案中搜尋包含特定關鍵字的節點。

    Args:
        filepath: .mmap 檔案的完整路徑
        keyword: 要搜尋的關鍵字
        case_sensitive: 是否區分大小寫（預設 False）

    Returns:
        JSON 格式的搜尋結果，包含匹配節點的路徑與內容
    """
    filepath = os.path.normpath(filepath)
    if not os.path.exists(filepath):
        return json.dumps({"error": f"找不到檔案：{filepath}"}, ensure_ascii=False)

    try:
        root = parse_mmap(filepath)
        results = search_topics(root, keyword, case_sensitive=case_sensitive)
        return json.dumps(
            {
                "keyword": keyword,
                "total_found": len(results),
                "results": results,
            },
            ensure_ascii=False,
            indent=2,
        )
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


@mcp.tool()
def mmap_stats(filepath: str) -> str:
    """
    回傳 .mmap 檔案的統計資訊（節點數、最大深度、根節點名稱等）。

    Args:
        filepath: .mmap 檔案的完整路徑

    Returns:
        JSON 格式的統計資訊
    """
    filepath = os.path.normpath(filepath)
    if not os.path.exists(filepath):
        return json.dumps({"error": f"找不到檔案：{filepath}"}, ensure_ascii=False)

    try:
        root = parse_mmap(filepath)
        stats = count_topics(root)
        file_size = os.path.getsize(filepath)
        result = {
            "file": os.path.basename(filepath),
            "file_size_kb": round(file_size / 1024, 1),
            "root_topic": root.text,
            "top_level_topics": len(root.children),
            **stats,
        }
        return json.dumps(result, ensure_ascii=False, indent=2)
    except Exception as e:
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ─── 啟動 ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("🚀 mmap MCP Server 啟動中...")
    mcp.run(transport="stdio")
