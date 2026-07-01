"""
mmap_parser.py
MindManager .mmap 檔案解析核心模組

.mmap 格式本質上是 ZIP 壓縮包，內含 Document.xml
此模組負責解析 XML 並提取心智圖節點資料
"""

import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Optional

# MindManager XML 命名空間
NS = {
    "ap": "http://schemas.mindjet.com/MindManager/Application/2003",
    "cor": "http://schemas.mindjet.com/MindManager/Core/2003",
    "pri": "http://schemas.mindjet.com/MindManager/Primitive/2003",
}
AP = NS["ap"]


@dataclass
class Topic:
    """代表心智圖中的一個節點"""
    text: str
    notes: str = ""
    hyperlink: str = ""
    children: list["Topic"] = field(default_factory=list)
    depth: int = 0

    def to_dict(self) -> dict:
        return {
            "text": self.text,
            "notes": self.notes,
            "hyperlink": self.hyperlink,
            "depth": self.depth,
            "children": [c.to_dict() for c in self.children],
        }


def _parse_topic(elem: ET.Element, depth: int = 0) -> Topic:
    """遞迴解析單一 Topic 元素"""
    # 取得純文字
    text_elem = elem.find(f"{{{AP}}}Text")
    plain_text = ""
    if text_elem is not None:
        plain_text = text_elem.attrib.get("PlainText", "").strip()

    # 取得備註（Notes）
    notes = ""
    notes_elem = elem.find(f".//{{{AP}}}Notes")
    if notes_elem is not None:
        # 收集所有文字片段
        notes = "".join(notes_elem.itertext()).strip()

    # 取得超連結
    hyperlink = ""
    uri_elem = elem.find(f"{{{AP}}}Hyperlink/{{{AP}}}Uri")
    if uri_elem is None:
        uri_elem = elem.find(f".//{{{AP}}}DocumentPath")
    if uri_elem is not None:
        hyperlink = uri_elem.attrib.get("Value", "") or (uri_elem.text or "")

    topic = Topic(text=plain_text, notes=notes, hyperlink=hyperlink, depth=depth)

    # 遞迴解析子節點
    sub_topics_elem = elem.find(f"{{{AP}}}SubTopics")
    if sub_topics_elem is not None:
        for child_elem in sub_topics_elem:
            if child_elem.tag == f"{{{AP}}}Topic":
                topic.children.append(_parse_topic(child_elem, depth + 1))

    return topic


def parse_mmap(filepath: str) -> Topic:
    """
    解析 .mmap 檔案，回傳根節點 Topic

    Args:
        filepath: .mmap 檔案的完整路徑

    Returns:
        根節點 Topic 物件（包含所有子節點）

    Raises:
        FileNotFoundError: 找不到檔案
        ValueError: 不是有效的 .mmap 檔案
    """
    try:
        with zipfile.ZipFile(filepath, "r") as z:
            if "Document.xml" not in z.namelist():
                raise ValueError(f"不是有效的 .mmap 檔案：{filepath}")
            xml_content = z.read("Document.xml")
    except zipfile.BadZipFile:
        raise ValueError(f"無法開啟 .mmap 檔案（可能已損毀）：{filepath}")

    root = ET.fromstring(xml_content)

    one_topic = root.find(f"{{{AP}}}OneTopic")
    if one_topic is None:
        raise ValueError("找不到 OneTopic 元素，檔案格式異常")

    root_topic_elem = one_topic.find(f"{{{AP}}}Topic")
    if root_topic_elem is None:
        raise ValueError("找不到根節點 Topic")

    return _parse_topic(root_topic_elem, depth=0)


# ─── 輸出格式化工具 ────────────────────────────────────────────────────────────

def topic_to_markdown(topic: Topic, include_notes: bool = True) -> str:
    """將 Topic 樹狀結構轉換為 Markdown 格式"""
    lines = []

    def _render(t: Topic, depth: int):
        indent = "  " * depth
        lines.append(f"{indent}- {t.text}")
        if include_notes and t.notes:
            for note_line in t.notes.splitlines():
                lines.append(f"{indent}  > {note_line}")
        if t.hyperlink:
            lines.append(f"{indent}  🔗 {t.hyperlink}")
        for child in t.children:
            _render(child, depth + 1)

    _render(topic, 0)
    return "\n".join(lines)


def topic_to_text(topic: Topic) -> str:
    """將 Topic 樹狀結構轉換為純文字（縮排格式）"""
    lines = []

    def _render(t: Topic, depth: int):
        indent = "  " * depth
        lines.append(f"{indent}{t.text}")
        for child in t.children:
            _render(child, depth + 1)

    _render(topic, 0)
    return "\n".join(lines)


def search_topics(topic: Topic, keyword: str, case_sensitive: bool = False) -> list[dict]:
    """
    在心智圖中搜尋包含關鍵字的節點

    Returns:
        list of dicts，每筆包含：path（路徑）、text（節點文字）、depth（深度）
    """
    results = []
    kw = keyword if case_sensitive else keyword.lower()

    def _search(t: Topic, path: list[str]):
        text_to_check = t.text if case_sensitive else t.text.lower()
        notes_to_check = t.notes if case_sensitive else t.notes.lower()
        if kw in text_to_check or kw in notes_to_check:
            results.append({
                "text": t.text,
                "path": " > ".join(path + [t.text]),
                "depth": t.depth,
                "notes": t.notes,
                "hyperlink": t.hyperlink,
            })
        for child in t.children:
            _search(child, path + [t.text])

    _search(topic, [])
    return results


def count_topics(topic: Topic) -> dict:
    """統計節點數量"""
    total = 0
    max_depth = 0

    def _count(t: Topic):
        nonlocal total, max_depth
        total += 1
        max_depth = max(max_depth, t.depth)
        for child in t.children:
            _count(child)

    _count(topic)
    return {"total_topics": total, "max_depth": max_depth}
