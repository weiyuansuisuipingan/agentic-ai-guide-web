#!/usr/bin/env python3
"""
Static site generator for 《智能体 AI 漫游指南：从基础到系统》（中文翻译版）.
Converts the LaTeX book (source/book.tex, source/contents/part1..6.tex, source/book.bib)
and figures into a Zero2Agent-styled static documentation website in docs/.
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = ROOT_DIR / "source"
SRC_ASSETS_DIR = ROOT_DIR / "src" / "assets"
OUT_DIR = ROOT_DIR / "docs"

GITHUB_REPO_URL = "https://github.com/weiyuansuisuipingan/agentic-ai-guide-web"
UPSTREAM_ZH_URL = "https://github.com/Chasing1020/agentic-ai-guide-zh"


# ---------------------------------------------------------------------------
# Metadata & Navigation Structure
# ---------------------------------------------------------------------------

PART_DESCRIPTIONS = {
    1: {
        "eyebrow": "Part I · 基础",
        "short": "基础",
        "badge_cls": "idx-emerald",
        "summary": "构建后续所有章节所依赖的底层知识：从 Transformer 内部如何处理一段文本，到让训练成为可能的 GPU 硬件与分布式系统，再到强化学习的第一原理。",
        "prereq": [
            "熟悉基础神经网络与线性代数、概率论概念",
            "了解基本 Python 语法，无需事先具备 LLM、RL 或系统工程经验",
        ],
    },
    2: {
        "eyebrow": "Part II · RL 方法",
        "short": "RL 方法",
        "badge_cls": "idx-purple",
        "summary": "本书训练与对齐的核心：完整覆盖 PPO、DPO、GRPO 及其各类偏好优化变体（KTO、IPO、ORPO、SimPO、DAPO 等）、奖励模型训练、SFT 最佳实践、大规模系统架构与智能体轨迹级 RL。",
        "prereq": [
            "建议先阅读第一部分（Transformer 架构与强化学习导论）",
            "对概率分布、交叉熵与梯度下降有直观了解",
        ],
    },
    3: {
        "eyebrow": "Part III · 推理",
        "short": "推理",
        "badge_cls": "idx-blue",
        "summary": "探索模型能力的最前沿——教 LLM“想清楚再回答”。深入解析 DeepSeek-R1、o1/o3、QwQ、过程奖励模型（PRM）、MCTS、潜空间推理与测试时算力扩展（Test-Time Scaling）。",
        "prereq": [
            "理解 PPO / GRPO 等强化学习策略优化目标",
            "了解思维链（Chain-of-Thought）基本概念",
        ],
    },
    4: {
        "eyebrow": "Part IV · 评估",
        "short": "评估",
        "badge_cls": "idx-amber",
        "summary": "系统回答“模型和智能体到底有没有真的变好”。涵盖困惑度、pass@k、ELO 排名、LLM-as-Judge 模式、多维偏好、基准测试套件、数据污染检测与智能体评估方法论。",
        "prereq": [
            "了解大语言模型微调、对齐与推理的基本流程",
        ],
    },
    5: {
        "eyebrow": "Part V · 智能体 AI",
        "short": "智能体 AI",
        "badge_cls": "idx-cyan",
        "summary": "篇幅最大的核心工程板块：从模型出发，逐层叠加知识层（RAG）、记忆系统、编排与 Harness、循环工程、设计模式、环境与基准、MCP 协议、Agent Skills、A2A 通信、多智能体系统、主流开发框架与 Agentic UI。",
        "prereq": [
            "了解 LLM API 调用与基本的提示词工程",
            "具备 Python 工程实践基础，便于对照各章代码示例（LangGraph / CrewAI / AutoGen / ADK 等）",
        ],
    },
    6: {
        "eyebrow": "Part VI · 自测与参考",
        "short": "自测与参考",
        "badge_cls": "idx-rose",
        "summary": "工具书级别的收尾板块：包含覆盖全书所有主题的 108 道深度测验题与推导式解答、整合关键公式与失败模式诊断的速查手册，以及领域未来方向展望。",
        "prereq": [
            "适合在通读前五部分后作为知识检验与日常速查工具使用",
        ],
    },
}

TIKZ_SVGS = {
    "pipeline": """<div class="tikz-svg-wrap"><svg viewBox="0 0 880 155" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="LLM 自回归文本生成流水线">
  <defs><marker id="arr1" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor"/></marker></defs>
  <g font-family="Space Grotesk, Noto Sans SC, sans-serif" font-size="12" text-anchor="middle" fill="currentColor">
    <rect x="10" y="34" width="84" height="46" rx="6" fill="rgba(148,163,184,0.16)" stroke="currentColor" stroke-opacity="0.4"/>
    <text x="52" y="54">Raw</text><text x="52" y="70">Text</text>
    <rect x="114" y="34" width="86" height="46" rx="6" fill="rgba(59,130,246,0.15)" stroke="#3b82f6"/>
    <text x="157" y="61">Tokenizer</text>
    <rect x="220" y="34" width="82" height="46" rx="6" fill="rgba(16,185,129,0.15)" stroke="#10b981"/>
    <text x="261" y="54">Token</text><text x="261" y="70">IDs</text>
    <rect x="322" y="34" width="94" height="46" rx="6" fill="rgba(245,158,11,0.15)" stroke="#f59e0b"/>
    <text x="369" y="54">Embedding</text><text x="369" y="70">Layer</text>
    <rect x="436" y="34" width="114" height="46" rx="6" fill="rgba(244,63,94,0.14)" stroke="#f43f5e"/>
    <text x="493" y="54">Transformer</text><text x="493" y="70">Layers (×L)</text>
    <rect x="570" y="34" width="84" height="46" rx="6" fill="rgba(139,92,246,0.15)" stroke="#8b5cf6"/>
    <text x="612" y="54">Vocab</text><text x="612" y="70">Logits</text>
    <rect x="674" y="34" width="80" height="46" rx="6" fill="rgba(6,182,212,0.15)" stroke="#06b6d4"/>
    <text x="714" y="61">Decode</text>
    <rect x="774" y="34" width="94" height="46" rx="6" fill="rgba(148,163,184,0.16)" stroke="currentColor" stroke-opacity="0.4"/>
    <text x="821" y="54">Output</text><text x="821" y="70">Text</text>
    <g stroke="currentColor" stroke-width="1.6" fill="none" marker-end="url(#arr1)">
      <line x1="94" y1="57" x2="112" y2="57"/>
      <line x1="200" y1="57" x2="218" y2="57"/>
      <line x1="302" y1="57" x2="320" y2="57"/>
      <line x1="416" y1="57" x2="434" y2="57"/>
      <line x1="550" y1="57" x2="568" y2="57"/>
      <line x1="654" y1="57" x2="672" y2="57"/>
      <line x1="754" y1="57" x2="772" y2="57"/>
      <path d="M 714 80 L 714 118 L 261 118 L 261 82" stroke-dasharray="5,4"/>
    </g>
    <text x="488" y="138" font-size="11.5" opacity="0.78">自回归循环：新生成的 Token 追加回输入序列，迭代生成至 &lt;EOS&gt;</text>
  </g>
</svg></div>""",
    "chatbot_vs_agent": """<div class="tikz-svg-wrap"><svg viewBox="0 0 820 230" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="传统聊天机器人与自主 Agent 对比">
  <defs><marker id="arr2" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor"/></marker></defs>
  <g font-family="Space Grotesk, Noto Sans SC, sans-serif" font-size="12.5" text-anchor="middle" fill="currentColor">
    <rect x="16" y="18" width="330" height="190" rx="10" fill="none" stroke="currentColor" stroke-opacity="0.28" stroke-dasharray="5,4"/>
    <text x="181" y="42" font-weight="700">(a) 传统 Chatbot（单轮即时响应）</text>
    <rect x="44" y="88" width="96" height="44" rx="7" fill="rgba(59,130,246,0.15)" stroke="#3b82f6"/>
    <text x="92" y="114">User</text>
    <rect x="220" y="88" width="96" height="44" rx="7" fill="rgba(245,158,11,0.15)" stroke="#f59e0b"/>
    <text x="268" y="114">LLM</text>
    <line x1="140" y1="102" x2="218" y2="102" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr2)"/>
    <text x="179" y="95" font-size="11">prompt</text>
    <line x1="220" y1="120" x2="142" y2="120" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr2)"/>
    <text x="179" y="135" font-size="11">response</text>
    <text x="181" y="182" font-size="11" opacity="0.72">无状态工具循环，单次输入输出</text>

    <rect x="376" y="18" width="428" height="190" rx="10" fill="none" stroke="#10b981" stroke-opacity="0.45" stroke-dasharray="5,4"/>
    <text x="590" y="42" font-weight="700">(b) 自主 Agent（多轮感知-行动闭环）</text>
    <rect x="394" y="72" width="82" height="42" rx="7" fill="rgba(59,130,246,0.15)" stroke="#3b82f6"/>
    <text x="435" y="97">User</text>
    <rect x="528" y="72" width="106" height="42" rx="7" fill="rgba(245,158,11,0.15)" stroke="#f59e0b"/>
    <text x="581" y="97">LLM Agent</text>
    <rect x="692" y="72" width="90" height="42" rx="7" fill="rgba(16,185,129,0.15)" stroke="#10b981"/>
    <text x="737" y="97">Tools</text>
    <rect x="608" y="152" width="116" height="40" rx="7" fill="rgba(244,63,94,0.14)" stroke="#f43f5e"/>
    <text x="666" y="176">Environment</text>
    <line x1="476" y1="93" x2="526" y2="93" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr2)"/>
    <text x="501" y="86" font-size="11">task</text>
    <line x1="634" y1="86" x2="690" y2="86" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr2)"/>
    <text x="662" y="79" font-size="11">act</text>
    <line x1="692" y1="101" x2="636" y2="101" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr2)"/>
    <text x="662" y="116" font-size="11">obs</text>
    <line x1="737" y1="114" x2="700" y2="150" stroke="currentColor" stroke-width="1.5" marker-end="url(#arr2)"/>
    <line x1="628" y1="152" x2="588" y2="116" stroke="currentColor" stroke-width="1.5" marker-end="url(#arr2)"/>
  </g>
</svg></div>""",
    "opsd": """<div class="tikz-svg-wrap"><svg viewBox="0 0 760 135" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="SFT、OPSD 与 RL 桥接流水线">
  <defs><marker id="arr3" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse"><path d="M 0 1 L 10 5 L 0 9 z" fill="currentColor"/></marker></defs>
  <g font-family="Space Grotesk, Noto Sans SC, sans-serif" font-size="12.5" text-anchor="middle" fill="currentColor">
    <rect x="40" y="34" width="160" height="50" rx="8" fill="rgba(59,130,246,0.14)" stroke="#3b82f6"/>
    <text x="120" y="55">异策略</text><text x="120" y="73">蒸馏（SFT）</text>
    <rect x="300" y="34" width="160" height="50" rx="8" fill="rgba(16,185,129,0.15)" stroke="#10b981"/>
    <text x="380" y="55">同策略</text><text x="380" y="73">自蒸馏（OPSD）</text>
    <rect x="560" y="34" width="160" height="50" rx="8" fill="rgba(139,92,246,0.15)" stroke="#8b5cf6"/>
    <text x="640" y="55">RL</text><text x="640" y="73">(GRPO / PPO)</text>
    <line x1="200" y1="59" x2="298" y2="59" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr3)"/>
    <text x="249" y="48" font-size="11">密集，同策略</text>
    <line x1="460" y1="59" x2="558" y2="59" stroke="currentColor" stroke-width="1.6" marker-end="url(#arr3)"/>
    <text x="509" y="48" font-size="11">稀疏，探索</text>
    <text x="120" y="108" font-size="11.5" opacity="0.72">异策略，密集</text>
    <text x="380" y="108" font-size="11.5" opacity="0.72">同策略，密集</text>
    <text x="640" y="108" font-size="11.5" opacity="0.72">同策略，稀疏</text>
  </g>
</svg></div>""",
}


# ---------------------------------------------------------------------------
# Helpers: Brace Matching & Comment Stripping
# ---------------------------------------------------------------------------

def extract_braced(text: str, start_idx: int) -> Tuple[str, int]:
    """Given text[start_idx] == '{', return (inner_content, index_after_closing_brace)."""
    if start_idx >= len(text) or text[start_idx] != "{":
        return "", start_idx
    depth = 0
    i = start_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start_idx + 1 : i], i + 1
        i += 1
    return text[start_idx + 1 :], n


def extract_bracketed(text: str, start_idx: int) -> Tuple[str, int]:
    """Given text[start_idx] == '[', return (inner_content, index_after_closing_bracket)."""
    if start_idx >= len(text) or text[start_idx] != "[":
        return "", start_idx
    depth = 0
    i = start_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return text[start_idx + 1 : i], i + 1
        i += 1
    return text[start_idx + 1 :], n


def strip_latex_comments(tex: str) -> str:
    """Strip LaTeX % comments outside lstlisting and \\verb blocks."""
    out: List[str] = []
    i = 0
    n = len(tex)
    while i < n:
        if tex.startswith("\\begin{lstlisting}", i):
            end_pos = tex.find("\\end{lstlisting}", i)
            if end_pos == -1:
                out.append(tex[i:])
                break
            end_pos += len("\\end{lstlisting}")
            out.append(tex[i:end_pos])
            i = end_pos
            continue
        if tex.startswith("\\verb", i) and i + 5 < n and not tex[i + 5].isalpha():
            delim = tex[i + 5]
            end_pos = tex.find(delim, i + 6)
            if end_pos != -1:
                out.append(tex[i : end_pos + 1])
                i = end_pos + 1
                continue
        if tex[i] == "\\" and i + 1 < n:
            out.append(tex[i : i + 2])
            i += 2
            continue
        if tex[i] == "%":
            nl = tex.find("\n", i)
            if nl == -1:
                break
            # If the % was at the start of a line (possibly preceded only by spaces), drop the whole line
            if out and (not out[-1].endswith("\n")):
                # Check if current line only had whitespace before %
                joined_tail = "".join(out[-20:])
                last_nl = joined_tail.rfind("\n")
                prefix = joined_tail[last_nl + 1 :] if last_nl != -1 else joined_tail
                if prefix.strip() == "":
                    # Remove trailing spaces on this comment-only line
                    i = nl + 1
                    # trim trailing spaces from out
                    while out and out[-1] in (" ", "\t"):
                        out.pop()
                    if out and out[-1].endswith(" ") and "\n" not in out[-1]:
                        pass
                    continue
            else:
                i = nl + 1
                continue
            i = nl
            continue
        out.append(tex[i])
        i += 1
    # Clean standalone comment-only lines cleanly with line pass outside verbatim
    return "".join(out)


def clean_comments_safely(tex: str) -> str:
    """Protect lstlisting and \\verb, then remove LaTeX comments line-by-line."""
    placeholders: Dict[str, str] = {}
    counter = 0

    def stash(m: re.Match) -> str:
        nonlocal counter
        key = f"\x00VERBATIM_{counter}\x00"
        counter += 1
        placeholders[key] = m.group(0)
        return key

    tex = re.sub(r"\\begin\{lstlisting\}.*?\\end\{lstlisting\}", stash, tex, flags=re.DOTALL)
    tex = re.sub(r"\\verb([^a-zA-Z\s]).*?\1", stash, tex)

    cleaned_lines: List[str] = []
    for line in tex.splitlines():
        # Find first unescaped %
        idx = 0
        cut = None
        while idx < len(line):
            if line[idx] == "\\":
                idx += 2
                continue
            if line[idx] == "%":
                cut = idx
                break
            idx += 1
        if cut is not None:
            before = line[:cut]
            if before.strip() == "":
                # Skip comment-only lines entirely
                continue
            cleaned_lines.append(before.rstrip())
        else:
            cleaned_lines.append(line)

    result = "\n".join(cleaned_lines)
    for key, val in placeholders.items():
        result = result.replace(key, val)
    return result


# ---------------------------------------------------------------------------
# BibTeX Parser
# ---------------------------------------------------------------------------

@dataclass
class BibEntry:
    key: str
    entry_type: str
    author: str
    title: str
    year: str
    venue: str
    url: str
    index: int = 0


def clean_bib_value(val: str) -> str:
    val = val.strip()
    if (val.startswith("{") and val.endswith("}")) or (val.startswith('"') and val.endswith('"')):
        val = val[1:-1]
    val = re.sub(r"\s+", " ", val)
    val = val.replace("{", "").replace("}", "")
    val = val.replace("\\&", "&").replace("\\'", "").replace('\\"', "")
    val = val.replace("--", "–")
    return val.strip()


def parse_bib(bib_path: Path) -> Dict[str, BibEntry]:
    text = bib_path.read_text(encoding="utf-8")
    entries: Dict[str, BibEntry] = {}
    pos = 0
    pattern = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,")
    while True:
        m = pattern.search(text, pos)
        if not m:
            break
        entry_type = m.group(1).lower()
        key = m.group(2).strip()
        brace_start = text.find("{", m.start())
        body, next_pos = extract_braced(text, brace_start)
        pos = next_pos

        # Parse fields inside body (after the key,)
        comma_idx = body.find(",")
        fields_str = body[comma_idx + 1 :] if comma_idx != -1 else ""
        fields: Dict[str, str] = {}
        i = 0
        nf = len(fields_str)
        while i < nf:
            while i < nf and fields_str[i] in " \t\r\n,":
                i += 1
            if i >= nf:
                break
            eq = fields_str.find("=", i)
            if eq == -1:
                break
            fname = fields_str[i:eq].strip().lower()
            j = eq + 1
            while j < nf and fields_str[j] in " \t\r\n":
                j += 1
            if j >= nf:
                break
            if fields_str[j] == "{":
                fval, j = extract_braced(fields_str, j)
            elif fields_str[j] == '"':
                k = j + 1
                while k < nf:
                    if fields_str[k] == "\\" and k + 1 < nf:
                        k += 2
                        continue
                    if fields_str[k] == '"':
                        break
                    k += 1
                fval = fields_str[j + 1 : k]
                j = k + 1
            else:
                k = j
                while k < nf and fields_str[k] not in ",\n":
                    k += 1
                fval = fields_str[j:k]
                j = k
            fields[fname] = clean_bib_value(fval)
            i = j

        venue = fields.get("booktitle") or fields.get("journal") or fields.get("publisher") or fields.get("howpublished") or ""
        entries[key] = BibEntry(
            key=key,
            entry_type=entry_type,
            author=fields.get("author", "Unknown"),
            title=fields.get("title", key),
            year=fields.get("year", ""),
            venue=venue,
            url=fields.get("url", ""),
        )
    return entries


# ---------------------------------------------------------------------------
# Data Structures for Book Pages
# ---------------------------------------------------------------------------

@dataclass
class HeadingItem:
    level: int
    id: str
    title: str


@dataclass
class PageDoc:
    slug: str
    url: str            # relative to root docs/, e.g. "part-1/ch01/index.html"
    eyebrow: str
    title: str
    group_id: str       # "frontmatter", "part-1" .. "part-6", "references"
    group_title: str
    chapter_num: Optional[int]
    raw_tex: str
    html_body: str = ""
    headings: List[HeadingItem] = field(default_factory=list)
    plain_text: str = ""
    word_count: int = 0
    code_count: int = 0
    fig_count: int = 0
    is_quiz: bool = False


# ---------------------------------------------------------------------------
# LaTeX to HTML Converter
# ---------------------------------------------------------------------------

def slugify(text: str, used: Optional[set] = None) -> str:
    clean = re.sub(r"<[^>]+>", "", text)
    clean = re.sub(r"[^\w\u4e00-\u9fff\- ]+", "", clean).strip().lower()
    clean = re.sub(r"\s+", "-", clean)
    if not clean:
        clean = "section"
    if used is not None:
        base = clean
        k = 2
        while clean in used:
            clean = f"{base}-{k}"
            k += 1
        used.add(clean)
    return clean


class LatexConverter:
    def __init__(
        self,
        bib: Dict[str, BibEntry],
        label_map: Dict[str, Tuple[str, str]],
        root_prefix: str,
        used_ids: set,
        chapter_num: Optional[int] = None,
        is_quiz: bool = False,
    ):
        self.bib = bib
        self.label_map = label_map  # label -> (url, display_text)
        self.root_prefix = root_prefix
        self.used_ids = used_ids
        self.chapter_num = chapter_num
        self.is_quiz = is_quiz
        self.sec_num = 0
        self.subsec_num = 0
        self.subsubsec_num = 0
        self.headings: List[HeadingItem] = []
        self.code_count = 0
        self.fig_count = 0
        self.table_count = 0
        self.cited_order: List[str] = []

    def convert(self, tex: str) -> str:
        # Step 1: Extract raw blocks (lstlisting, tikzpicture, math display, figures, tables)
        # Wait: let's parse recursively at block level!
        return self._render_blocks(tex)

    def _next_cite_num(self, key: str) -> Optional[int]:
        entry = self.bib.get(key)
        if entry:
            if key not in self.cited_order:
                self.cited_order.append(key)
            return entry.index
        return None

    def _inline(self, text: str) -> str:
        """Convert inline LaTeX + preserve inline math $...$ and \\(...\\)."""
        if not text:
            return ""

        # Protect inline math and \verb first
        tokens: Dict[str, str] = {}
        tok_idx = 0

        def keep_raw(val: str) -> str:
            nonlocal tok_idx
            k = f"\x01TOK{tok_idx}\x01"
            tok_idx += 1
            tokens[k] = val
            return k

        # \verb|...|
        def handle_verb(m: re.Match) -> str:
            return keep_raw(f"<code>{html.escape(m.group(2))}</code>")

        text = re.sub(r"\\verb([^a-zA-Z\s])(.*?)\1", handle_verb, text)

        # Protect \url{...} and \href{...}{...}
        def replace_cmd_url(s: str) -> str:
            out = []
            i = 0
            while i < len(s):
                if s.startswith("\\href{", i):
                    url, j = extract_braced(s, i + 5)
                    if j < len(s) and s[j] == "{":
                        lbl, k = extract_braced(s, j)
                        url_esc = html.escape(url.replace("\\#", "#").replace("\\_", "_").replace("\\%", "%"))
                        out.append(keep_raw(f'<a href="{url_esc}" target="_blank" rel="noopener">{self._inline(lbl)}</a>'))
                        i = k
                        continue
                if s.startswith("\\url{", i):
                    url, j = extract_braced(s, i + 4)
                    url_esc = html.escape(url.replace("\\#", "#").replace("\\_", "_").replace("\\%", "%"))
                    out.append(keep_raw(f'<a href="{url_esc}" target="_blank" rel="noopener">{html.escape(url)}</a>'))
                    i = j
                    continue
                out.append(s[i])
                i += 1
            return "".join(out)

        text = replace_cmd_url(text)

        # Protect $...$ and \(...\) (but not \$)
        def protect_math(s: str) -> str:
            out = []
            i = 0
            n = len(s)
            while i < n:
                if s[i] == "\\":
                    if s.startswith("\\(", i):
                        end = s.find("\\)", i + 2)
                        if end != -1:
                            math_body = s[i : end + 2]
                            out.append(keep_raw(html.escape(math_body)))
                            i = end + 2
                            continue
                    out.append(s[i : i + 2])
                    i += 2
                    continue
                if s[i] == "$":
                    if i + 1 < n and s[i + 1] == "$":
                        end = s.find("$$", i + 2)
                        if end != -1:
                            out.append(keep_raw(html.escape(s[i : end + 2])))
                            i = end + 2
                            continue
                    end = i + 1
                    found = -1
                    while end < n:
                        if s[end] == "\\":
                            end += 2
                            continue
                        if s[end] == "$":
                            found = end
                            break
                        end += 1
                    if found != -1:
                        math_body = s[i : found + 1]
                        out.append(keep_raw(html.escape(math_body)))
                        i = found + 1
                        continue
                out.append(s[i])
                i += 1
            return "".join(out)

        text = protect_math(text)

        # Handle \texttt{...}, \textbf{...}, \emph{...}, \textit{...}, \textsuperscript{...}, \footnote{...}
        def process_braced_cmds(s: str) -> str:
            out = []
            i = 0
            n = len(s)
            cmds = {
                "\\textbf{": ("<strong>", "</strong>"),
                "\\bfseries{": ("<strong>", "</strong>"),
                "\\emph{": ("<em>", "</em>"),
                "\\textit{": ("<em>", "</em>"),
                "\\textsuperscript{": ("<sup>", "</sup>"),
                "\\underline{": ("<u>", "</u>"),
            }
            while i < n:
                matched = False
                if s.startswith("\\texttt{", i):
                    inner, j = extract_braced(s, i + 7)
                    inner_clean = (
                        inner.replace("\\_", "_")
                        .replace("\\&", "&")
                        .replace("\\%", "%")
                        .replace("\\$", "$")
                        .replace("\\#", "#")
                        .replace("\\{", "{")
                        .replace("\\}", "}")
                        .replace("\\textbackslash{}", "\\")
                        .replace("\\textbackslash", "\\")
                    )
                    out.append(keep_raw(f"<code>{html.escape(inner_clean)}</code>"))
                    i = j
                    matched = True
                elif s.startswith("\\footnote{", i):
                    inner, j = extract_braced(s, i + 9)
                    out.append(f'<span class="inline-note">（注：{self._inline(inner)}）</span>')
                    i = j
                    matched = True
                elif s.startswith("\\texorpdfstring{", i):
                    tex_part, j = extract_braced(s, i + 15)
                    if j < n and s[j] == "{":
                        _, k = extract_braced(s, j)
                        out.append(process_braced_cmds(tex_part))
                        i = k
                    else:
                        out.append(process_braced_cmds(tex_part))
                        i = j
                    matched = True
                else:
                    for prefix, (op, cl) in cmds.items():
                        if s.startswith(prefix, i):
                            inner, j = extract_braced(s, i + len(prefix) - 1)
                            out.append(f"{op}{process_braced_cmds(inner)}{cl}")
                            i = j
                            matched = True
                            break
                if not matched:
                    out.append(s[i])
                    i += 1
            return "".join(out)

        text = process_braced_cmds(text)

        # Handle \cite / \citep / \citet
        def handle_cite(m: re.Match) -> str:
            keys = [k.strip() for k in m.group(1).split(",") if k.strip()]
            parts = []
            for key in keys:
                entry = self.bib.get(key)
                if entry:
                    self._next_cite_num(key)
                    tip = html.escape(f"{entry.author} ({entry.year}). {entry.title}")
                    parts.append(
                        f'<a class="cite-link" href="{self.root_prefix}references/index.html#bib-{html.escape(key)}" title="{tip}">[{entry.index}]</a>'
                    )
                else:
                    parts.append(f'<span class="cite-link">[{html.escape(key)}]</span>')
            return keep_raw("".join(parts))

        text = re.sub(r"\\cite[tp]?\*?(?:\[[^\]]*\])?\{([^}]+)\}", handle_cite, text)

        # Handle \ref / \eqref / \autoref
        def handle_ref(m: re.Match) -> str:
            cmd = m.group(1)
            lbl = m.group(2).strip()
            info = self.label_map.get(lbl)
            if info:
                target_url, display = info
                if cmd == "eqref":
                    display = f"({display})" if not display.startswith("(") else display
                return keep_raw(f'<a class="xref-link" href="{self.root_prefix}{target_url}">{html.escape(display)}</a>')
            return keep_raw(f'<span class="xref-link">{html.escape(lbl)}</span>')

        text = re.sub(r"\\(eq|auto|page)?ref\{([^}]+)\}", lambda m: handle_ref(re.match(r"\\((?:eq|auto|page)?)ref\{([^}]+)\}", m.group(0))), text)

        # Strip \label{...}, \index{...}, \noindent, \smallskip, \medskip, \bigskip, \newpage, \clearpage, \vfill, \centering
        text = re.sub(r"\\footnotemark\[([^\]]+)\]", lambda m: keep_raw(f"<sup>[{html.escape(m.group(1))}]</sup>"), text)
        text = re.sub(r"\\label\{[^}]+\}", "", text)
        text = re.sub(r"\\(noindent|nopagebreak|pagebreak|FloatBarrier|smallskip|medskip|bigskip|newpage|clearpage|vfill|centering|raggedright|par|small|footnotesize|scriptsize|normalsize|large|Large|huge|Huge|bfseries|itshape|ttfamily)\b", "", text)
        text = re.sub(r"\\vspace\*?\{[^}]*\}", "", text)
        text = re.sub(r"\\hspace\*?\{[^}]*\}", " ", text)
        text = re.sub(r"\\setlength\{[^}]*\}\{[^}]*\}", "", text)

        # Special symbols & escapes
        replacements = [
            ("\\textbackslash{}", "\\"),
            ("\\textbackslash", "\\"),
            ("\\textregistered", "®"),
            ("\\texttrademark", "™"),
            ("\\checkmark", "✓"),
            ("\\cmark", "✓"),
            ("\\xmark", "✗"),
            ("\\ding{51}", "✓"),
            ("\\ding{55}", "✗"),
            ("\\rightarrow", "→"),
            ("\\leftarrow", "←"),
            ("\\leftrightarrow", "↔"),
            ("\\to", "→"),
            ("\\times", "×"),
            ("\\cdot", "·"),
            ("\\ldots", "…"),
            ("\\dots", "…"),
            ("\\enspace", " "),
            ("\\quad", " "),
            ("\\qquad", "  "),
            ("\\%", "%"),
            ("\\&", "&"),
            ("\\_", "_"),
            ("\\$", "$"),
            ("\\#", "#"),
            ("\\{", "{"),
            ("\\}", "}"),
            ("``", "“"),
            ("''", "”"),
            ("---", "—"),
            ("--", "–"),
            ("~", " "),
            ("\\\\", "<br>"),
        ]
        # Escape raw HTML first, EXCEPT tags we already inserted? Wait: we inserted <strong>, <em>, <u>, <sup>, <span...>
        # Better: replace escaped chars & escapes ONLY on non-tag segments, or protect our inserted tags first!
        tag_stash: Dict[str, str] = {}
        tag_i = 0

        def keep_tag(m: re.Match) -> str:
            nonlocal tag_i
            k = f"\x02TAG{tag_i}\x02"
            tag_i += 1
            tag_stash[k] = m.group(0)
            return k

        text = text.replace("\\$", keep_raw('<span class="lit-dollar">$</span>'))
        text = re.sub(r"</?(?:strong|em|u|sup|span|code|a|br)\b[^>]*>", keep_tag, text)
        for old, new in replacements:
            text = text.replace(old, new)
        # Remove leftover bare curly braces used for grouping like {---}
        text = text.replace("{", "").replace("}", "")
        text = html.escape(text, quote=False)

        for k, v in tag_stash.items():
            text = text.replace(k, v)
        for k, v in tokens.items():
            text = text.replace(k, v)
        return text

    # -----------------------------------------------------------------------
    # Block Parser
    # -----------------------------------------------------------------------

    def _find_matching_end(self, tex: str, env_name: str, start_after_begin: int) -> Tuple[str, int]:
        """Find matching \\end{env_name} handling nested environments of the same name."""
        begin_pat = f"\\begin{{{env_name}}}"
        end_pat = f"\\end{{{env_name}}}"
        depth = 1
        i = start_after_begin
        n = len(tex)
        while i < n:
            b = tex.find(begin_pat, i)
            e = tex.find(end_pat, i)
            if e == -1:
                return tex[start_after_begin:], n
            if b != -1 and b < e:
                depth += 1
                i = b + len(begin_pat)
            else:
                depth -= 1
                if depth == 0:
                    return tex[start_after_begin:e], e + len(end_pat)
                i = e + len(end_pat)
        return tex[start_after_begin:], n

    def _render_blocks(self, tex: str) -> str:
        """Sequentially parse block environments, headings, display math, and paragraphs."""
        tex = re.sub(r"\\(noindent|nopagebreak|pagebreak|FloatBarrier)\b", "", tex)
        out: List[str] = []
        para_buf: List[str] = []

        def flush_para():
            if not para_buf:
                return
            joined = "\n".join(para_buf).strip()
            para_buf.clear()
            if not joined:
                return
            # Split by blank lines into <p>
            for chunk in re.split(r"\n\s*\n", joined):
                chunk = re.sub(r"\s*\n\s*", " ", chunk).strip()
                if not chunk:
                    continue
                rendered = self._inline(chunk).strip()
                if rendered:
                    out.append(f"<p>{rendered}</p>")

        block_split_re = re.compile(r"\\\[|\$\$|\\begin\{|\\(?:section|subsection|subsubsection|paragraph)\*?\{")

        i = 0
        n = len(tex)
        while i < n:
            # Skip horizontal whitespace before checking block triggers
            if tex[i] in (" ", "\t"):
                j = i
                while j < n and tex[j] in (" ", "\t"):
                    j += 1
                # If at start of line and next token is a block trigger, advance i past spaces
                if (i == 0 or tex[i - 1] == "\n") and (
                    j < n and (
                        tex.startswith("\\[", j)
                        or tex.startswith("$$", j)
                        or tex.startswith("\\begin{", j)
                        or re.match(r"\\(section|subsection|subsubsection|paragraph)\*?\{", tex[j:])
                        or tex[j] == "\n"
                    )
                ):
                    i = j
                    continue

            if tex[i] == "\n":
                para_buf.append("\n")
                i += 1
                continue

            # Display math \[ ... \]
            if tex.startswith("\\[", i):
                end = tex.find("\\]", i + 2)
                if end != -1:
                    flush_para()
                    math = tex[i + 2 : end].strip()
                    math = re.sub(r"\\label\{[^}]+\}", "", math)
                    out.append(f'<div class="math-block">$$\n{html.escape(math)}\n$$</div>')
                    i = end + 2
                    continue

            # Display math $$ ... $$
            if tex.startswith("$$", i):
                end = tex.find("$$", i + 2)
                if end != -1:
                    flush_para()
                    math = tex[i + 2 : end].strip()
                    math = re.sub(r"\\label\{[^}]+\}", "", math)
                    out.append(f'<div class="math-block">$$\n{html.escape(math)}\n$$</div>')
                    i = end + 2
                    continue

            # Headings: \section, \subsection, \subsubsection, \paragraph
            heading_match = re.match(r"\\(section|subsection|subsubsection|paragraph)(\*)?\{", tex[i:])
            if heading_match:
                flush_para()
                htype = heading_match.group(1)
                is_starred = bool(heading_match.group(2))
                brace_pos = i + heading_match.end() - 1
                raw_title, next_i = extract_braced(tex, brace_pos)
                # Check if immediately followed by \label{...}
                m_lbl = re.match(r"\s*\\label\{([^}]+)\}", tex[next_i:])
                explicit_id = None
                if m_lbl:
                    explicit_id = slugify(m_lbl.group(1), self.used_ids)
                    next_i += m_lbl.end()
                title_html = self._inline(raw_title).strip()
                plain_title = re.sub(r"<[^>]+>", "", title_html).strip()

                num_str = ""
                if not is_starred and self.chapter_num is not None and htype in ("section", "subsection", "subsubsection"):
                    if htype == "section":
                        self.sec_num += 1
                        self.subsec_num = 0
                        self.subsubsec_num = 0
                        num_str = f"{self.chapter_num}.{self.sec_num}"
                    elif htype == "subsection":
                        self.subsec_num += 1
                        self.subsubsec_num = 0
                        num_str = f"{self.chapter_num}.{self.sec_num}.{self.subsec_num}"
                    elif htype == "subsubsection":
                        self.subsubsec_num += 1
                        num_str = f"{self.chapter_num}.{self.sec_num}.{self.subsec_num}.{self.subsubsec_num}"

                if num_str:
                    title_html = f'<span class="sec-num">{num_str}</span>{title_html}'
                    plain_title = f"{num_str} {plain_title}"

                if htype == "paragraph":
                    out.append(f'<h4 class="para-heading">{title_html}</h4>')
                else:
                    lvl = {"section": 2, "subsection": 3, "subsubsection": 4}[htype]
                    hid = explicit_id or slugify(plain_title, self.used_ids)
                    if lvl in (2, 3):
                        self.headings.append(HeadingItem(level=lvl, id=hid, title=plain_title))
                    out.append(f'<h{lvl} id="{hid}">{title_html}</h{lvl}>')
                i = next_i
                continue

            # Environments: \begin{env}
            env_match = re.match(r"\\begin\{([^\}]+)\}", tex[i:])
            if env_match:
                env = env_match.group(1)
                after_begin = i + env_match.end()
                body, next_i = self._find_matching_end(tex, env, after_begin)

                # Math environments
                if env in ("equation", "equation*", "align", "align*", "multline", "multline*", "gather", "gather*"):
                    flush_para()
                    m_lbl = re.search(r"\\label\{([^}]+)\}", body)
                    eq_id_attr = f' id="{slugify(m_lbl.group(1), self.used_ids)}"' if m_lbl else ""
                    clean_math = re.sub(r"\\label\{[^}]+\}", "", body).strip()
                    clean_math = re.sub(r"\\nonumber\b", "", clean_math)
                    if env.startswith("align"):
                        # KaTeX aligned forbids multiple \tag{}; render tags cleanly inline on each line
                        clean_math = re.sub(r"\\tag\{([^}]+)\}", r"\\qquad\\text{(\1)}", clean_math)
                        latex_math = f"\\begin{{aligned}}\n{clean_math}\n\\end{{aligned}}"
                    elif env.startswith("multline"):
                        latex_math = f"\\begin{{gathered}}\n{clean_math}\n\\end{{gathered}}"
                    else:
                        latex_math = clean_math
                    out.append(f'<div class="math-block"{eq_id_attr}>$$\n{html.escape(latex_math)}\n$$</div>')
                    i = next_i
                    continue

                # Code listings
                if env == "lstlisting":
                    flush_para()
                    opts = ""
                    code_body = body
                    if body.lstrip().startswith("["):
                        ws_len = len(body) - len(body.lstrip())
                        opts, after_opts = extract_bracketed(body, ws_len)
                        code_body = body[after_opts:]
                    lang = "python"
                    m_lang = re.search(r"language\s*=\s*([A-Za-z0-9_+-]+)", opts)
                    if m_lang:
                        lang = m_lang.group(1).lower()
                    elif re.search(r"^\s*(pip |python |git |curl |docker |make |export )", code_body, re.M):
                        lang = "bash"
                    elif code_body.lstrip().startswith("{") and '"' in code_body[:120]:
                        lang = "json"
                    caption = ""
                    m_cap = re.search(r"caption\s*=\s*", opts)
                    if m_cap:
                        c_start = m_cap.end()
                        if c_start < len(opts) and opts[c_start] == "{":
                            caption, _ = extract_braced(opts, c_start)
                        else:
                            caption = opts[c_start:].split(",")[0]
                    code_body = code_body.strip("\r\n")
                    self.code_count += 1
                    cap_html = f'<span class="code-caption">{self._inline(caption)}</span>' if caption else '<span class="code-caption"></span>'
                    out.append(
                        f'<div class="code-block">'
                        f'<div class="code-header">{cap_html}'
                        f'<div class="code-actions"><span class="code-lang">{html.escape(lang)}</span>'
                        f'<button class="code-copy-btn" type="button">复制</button></div></div>'
                        f'<pre><code class="language-{html.escape(lang)}">{html.escape(code_body)}</code></pre>'
                        f'</div>'
                    )
                    i = next_i
                    continue

                # Custom Callout boxes
                if env in ("keybox", "intuitionbox", "questionbox", "examplebox", "warningbox", "tcolorbox"):
                    flush_para()
                    box_title = ""
                    inner_body = body
                    if body.lstrip().startswith("["):
                        ws_len = len(body) - len(body.lstrip())
                        box_title, after_t = extract_bracketed(body, ws_len)
                        inner_body = body[after_t:]
                    meta = {
                        "keybox": ("callout-key", "🔑", "核心要点"),
                        "intuitionbox": ("callout-intuition", "💡", "直觉理解"),
                        "questionbox": ("callout-question", "❓", "思考题"),
                        "examplebox": ("callout-example", "🧪", "实例解析"),
                        "warningbox": ("callout-warning", "⚠️", "注意与陷阱"),
                        "tcolorbox": ("callout-note", "📌", "要点总结"),
                    }[env]
                    cls, icon, default_title = meta
                    rendered_title = self._inline(box_title).strip() if box_title.strip() else default_title
                    rendered_inner = self._render_blocks(inner_body)
                    reveal_btn = '<button class="quiz-reveal-btn" type="button">查看解答</button>' if (self.is_quiz and env == "questionbox") else ""
                    out.append(
                        f'<div class="callout {cls}">'
                        f'<div class="callout-title"><span>{icon}</span><span>{rendered_title}</span></div>'
                        f'{reveal_btn}'
                        f'<div class="callout-body">{rendered_inner}</div>'
                        f'</div>'
                    )
                    i = next_i
                    continue

                # Lists
                if env in ("itemize", "enumerate", "description"):
                    flush_para()
                    out.append(self._render_list(env, body))
                    i = next_i
                    continue

                # Figures
                if env == "figure":
                    flush_para()
                    out.append(self._render_figure(body))
                    i = next_i
                    continue

                # Tables
                if env in ("table", "tabular", "tabularx", "longtable"):
                    flush_para()
                    out.append(self._render_table(env, body))
                    i = next_i
                    continue

                # Structural wrappers (center, multicols)
                if env in ("center", "multicols"):
                    flush_para()
                    if env == "multicols" and body.lstrip().startswith("{"):
                        ws = len(body) - len(body.lstrip())
                        _, after_cols = extract_braced(body, ws)
                        body = body[after_cols:]
                    inner_html = self._render_blocks(body)
                    if env == "multicols":
                        out.append(f'<div class="glossary-cols">{inner_html}</div>')
                    else:
                        out.append(inner_html)
                    i = next_i
                    continue

                # Fallback for unknown environments: render inner
                flush_para()
                out.append(self._render_blocks(body))
                i = next_i
                continue

            # Check if we're at standalone \label{...} or \newpage or \addcontentsline
            if tex.startswith("\\label{", i):
                _, next_i = extract_braced(tex, i + 6)
                i = next_i
                continue
            if tex.startswith("\\addcontentsline{", i):
                _, j = extract_braced(tex, i + 16)
                _, j = extract_braced(tex, j)
                _, j = extract_braced(tex, j)
                i = j
                continue
            m_skip = re.match(r"\\(newpage|clearpage|vfill|smallskip|medskip|bigskip)\b", tex[i:])
            if m_skip:
                i += m_skip.end()
                continue

            # Consume up to next newline or inline block trigger into para_buf
            nl = tex.find("\n", i)
            line_end = nl if nl != -1 else n
            m_trig = block_split_re.search(tex, i + 1, line_end)
            if m_trig:
                para_buf.append(tex[i : m_trig.start()])
                i = m_trig.start()
                continue
            if nl == -1:
                para_buf.append(tex[i:])
                break
            para_buf.append(tex[i:nl])
            i = nl + 1

        flush_para()
        return "\n".join(out)

    def _render_list(self, env: str, body: str) -> str:
        # Remove optional [...] right after \begin{itemize/enumerate}
        stripped = body.lstrip()
        if stripped.startswith("["):
            _, after_opt = extract_bracketed(stripped, 0)
            body = stripped[after_opt:]

        # Split by top-level \item (ignoring \item inside nested lists)
        items: List[Tuple[str, str]] = []
        depth = 0
        pos = 0
        n = len(body)
        cur_label = ""
        cur_start = None

        token_re = re.compile(r"\\begin\{(?:itemize|enumerate|description)\}|\\end\{(?:itemize|enumerate|description)\}|\\item(?:\s*\[)?")
        for m in token_re.finditer(body):
            tok = m.group(0)
            if tok.startswith("\\begin{"):
                depth += 1
            elif tok.startswith("\\end{"):
                depth = max(0, depth - 1)
            elif depth == 0 and tok.startswith("\\item"):
                if cur_start is not None:
                    items.append((cur_label, body[cur_start:m.start()]))
                if tok.endswith("["):
                    lbl, after_b = extract_bracketed(body, m.end() - 1)
                    cur_label = lbl
                    cur_start = after_b
                else:
                    cur_label = ""
                    cur_start = m.end()
        if cur_start is not None:
            items.append((cur_label, body[cur_start:]))

        if not items:
            return self._render_blocks(body)

        tag = "ol" if env == "enumerate" else "ul"
        cls = ' class="desc-list"' if env == "description" else ""
        li_html = []
        for lbl, content in items:
            rendered = self._render_blocks(content).strip()
            # Unwrap single <p> inside <li> for cleaner spacing
            if rendered.startswith("<p>") and rendered.endswith("</p>") and rendered.count("<p>") == 1:
                rendered = rendered[3:-4]
            if env == "description" and lbl:
                li_html.append(f'<li><strong class="desc-term">{self._inline(lbl)}</strong>：{rendered}</li>')
            else:
                li_html.append(f"<li>{rendered}</li>")
        return f"<{tag}{cls}>\n" + "\n".join(li_html) + f"\n</{tag}>"

    def _render_figure(self, body: str) -> str:
        # Optional [ht!]
        if body.lstrip().startswith("["):
            ws = len(body) - len(body.lstrip())
            _, after_opt = extract_bracketed(body, ws)
            body = body[after_opt:]

        self.fig_count += 1
        cap = ""
        m_cap = re.search(r"\\caption\{", body)
        if m_cap:
            cap, _ = extract_braced(body, m_cap.end() - 1)

        m_lbl = re.search(r"\\label\{([^}]+)\}", body)
        fig_id = f' id="{slugify(m_lbl.group(1), self.used_ids)}"' if m_lbl else ""

        # Check TikZ
        if "\\begin{tikzpicture}" in body:
            if "Raw\\\\Text" in body or "Tokenizer" in body:
                svg = TIKZ_SVGS["pipeline"]
            elif "Traditional Chatbot" in body or "Autonomous Agent" in body:
                svg = TIKZ_SVGS["chatbot_vs_agent"]
            else:
                svg = TIKZ_SVGS["opsd"]
            cap_html = f"<figcaption>{self._inline(cap)}</figcaption>" if cap else ""
            return f'<figure class="doc-figure"{fig_id}>{svg}{cap_html}</figure>'

        m_img = re.search(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", body)
        if m_img:
            img_path = m_img.group(1).strip()
            img_name = Path(img_path).name
            src = f"{self.root_prefix}assets/figures/{html.escape(img_name)}"
            alt = re.sub(r"<[^>]+>", "", self._inline(cap)) if cap else img_name
            cap_html = f"<figcaption>{self._inline(cap)}</figcaption>" if cap else ""
            return f'<figure class="doc-figure"{fig_id}><img src="{src}" alt="{html.escape(alt)}">{cap_html}</figure>'

        return f'<figure class="doc-figure"{fig_id}>{self._render_blocks(body)}</figure>'

    def _render_table(self, env: str, body: str) -> str:
        # Handle outer \begin{table}...\end{table} containing tabular/tabularx
        cap = ""
        m_cap = re.search(r"\\caption\{", body)
        if m_cap:
            cap, _ = extract_braced(body, m_cap.end() - 1)

        if env == "table":
            m_inner = re.search(r"\\begin\{(tabularx?|longtable)\}", body)
            if m_inner:
                inner_env = m_inner.group(1)
                inner_body, _ = self._find_matching_end(body, inner_env, m_inner.end())
                return self._render_tabular(inner_env, inner_body, cap)
            return self._render_blocks(body)
        return self._render_tabular(env, body, cap)

    def _render_tabular(self, env: str, body: str, cap: str) -> str:
        # Strip width and column spec arguments
        s = body.lstrip()
        if env == "tabularx" and s.startswith("{"):
            _, j = extract_braced(s, 0)
            s = s[j:].lstrip()
        if s.startswith("["):
            _, j = extract_bracketed(s, 0)
            s = s[j:].lstrip()
        if s.startswith("{"):
            _, j = extract_braced(s, 0)
            s = s[j:]

        # Remove \toprule, \bottomrule, \hline, \endhead, \endfirsthead, etc., mark \midrule
        s = s.replace("\\toprule", "").replace("\\bottomrule", "").replace("\\hline", "")
        s = re.sub(r"\\cline\{[^}]+\}", "", s)
        s = re.sub(r"\\caption\{[^}]*\}\s*\\\\?", "", s)
        s = s.replace("\\endfirsthead", "").replace("\\endhead", "").replace("\\endfoot", "").replace("\\endlastfoot", "")

        has_midrule = "\\midrule" in s
        parts = s.split("\\midrule", 1) if has_midrule else [s]
        if len(parts) == 2:
            parts[1] = parts[1].replace("\\midrule", "")

        def parse_rows(chunk: str) -> List[List[Tuple[int, str]]]:
            rows: List[List[Tuple[int, str]]] = []
            # Split by \\ outside braces/math
            raw_rows: List[str] = []
            buf = []
            brace_d = 0
            in_math = False
            idx = 0
            nc = len(chunk)
            while idx < nc:
                ch = chunk[idx]
                if ch == "\\":
                    if idx + 1 < nc and chunk[idx + 1] == "\\":
                        if brace_d == 0 and not in_math:
                            raw_rows.append("".join(buf))
                            buf.clear()
                            idx += 2
                            continue
                    buf.append(chunk[idx : idx + 2])
                    idx += 2
                    continue
                if ch == "$":
                    in_math = not in_math
                elif not in_math:
                    if ch == "{":
                        brace_d += 1
                    elif ch == "}":
                        brace_d = max(0, brace_d - 1)
                buf.append(ch)
                idx += 1
            if "".join(buf).strip():
                raw_rows.append("".join(buf))

            for r in raw_rows:
                r = r.strip()
                if not r:
                    continue
                # Split by unescaped & outside braces/math
                cells: List[str] = []
                cbuf = []
                bd = 0
                im = False
                k = 0
                nr = len(r)
                while k < nr:
                    c = r[k]
                    if c == "\\":
                        cbuf.append(r[k : k + 2])
                        k += 2
                        continue
                    if c == "$":
                        im = not im
                    elif not im:
                        if c == "{":
                            bd += 1
                        elif c == "}":
                            bd = max(0, bd - 1)
                        elif c == "&" and bd == 0:
                            cells.append("".join(cbuf).strip())
                            cbuf.clear()
                            k += 1
                            continue
                    cbuf.append(c)
                    k += 1
                cells.append("".join(cbuf).strip())

                parsed_cells: List[Tuple[int, str]] = []
                for cell in cells:
                    mc = re.match(r"\\multicolumn\{(\d+)\}\s*\{", cell)
                    if mc:
                        span = int(mc.group(1))
                        _, after_align = extract_braced(cell, mc.end() - 1)
                        if after_align < len(cell) and cell[after_align] == "{":
                            inner, _ = extract_braced(cell, after_align)
                            parsed_cells.append((span, self._inline(inner)))
                        else:
                            parsed_cells.append((span, self._inline(cell[after_align:])))
                    else:
                        parsed_cells.append((1, self._inline(cell)))
                if any(txt.strip() for _, txt in parsed_cells):
                    rows.append(parsed_cells)
            return rows

        head_rows = parse_rows(parts[0]) if len(parts) == 2 else []
        body_rows = parse_rows(parts[1]) if len(parts) == 2 else parse_rows(parts[0])
        if not head_rows and body_rows:
            head_rows = [body_rows[0]]
            body_rows = body_rows[1:]

        self.table_count += 1
        cap_html = f'<div class="table-caption">{self._inline(cap)}</div>' if cap else ""
        thead_html = ""
        if head_rows:
            tr_list = []
            for r in head_rows:
                tds = "".join(f'<th colspan="{sp}">{txt}</th>' if sp > 1 else f"<th>{txt}</th>" for sp, txt in r)
                tr_list.append(f"<tr>{tds}</tr>")
            thead_html = "<thead>" + "".join(tr_list) + "</thead>"

        tbody_tr = []
        for r in body_rows:
            tds = "".join(f'<td colspan="{sp}">{txt}</td>' if sp > 1 else f"<td>{txt}</td>" for sp, txt in r)
            tbody_tr.append(f"<tr>{tds}</tr>")
        tbody_html = "<tbody>" + "".join(tbody_tr) + "</tbody>"
        return f'<div class="table-wrap">{cap_html}<table>{thead_html}{tbody_html}</table></div>'


# ---------------------------------------------------------------------------
# Book Extraction & Site Generation
# ---------------------------------------------------------------------------

def extract_pages() -> Tuple[List[PageDoc], Dict[int, str], Dict[str, BibEntry]]:
    bib = parse_bib(SOURCE_DIR / "book.bib")
    for idx, entry in enumerate(bib.values(), start=1):
        entry.index = idx

    pages: List[PageDoc] = []
    part_titles: Dict[int, str] = {}

    # 1. Frontmatter from book.tex
    book_tex = clean_comments_safely((SOURCE_DIR / "book.tex").read_text(encoding="utf-8"))
    doc_start = book_tex.find("\\begin{document}")
    body_input = book_tex.find("\\input{contents/part1}")
    front_tex = book_tex[doc_start:body_input]

    fm_slugs = {
        "免责声明": "disclaimer",
        "关于作者": "about-author",
        "前言": "preface",
        "引言": "introduction",
        "缩略语表": "glossary",
    }
    fm_matches = list(re.finditer(r"\\chapter\*\{([^}]+)\}", front_tex))
    for idx, m in enumerate(fm_matches):
        title = m.group(1).strip()
        start = m.end()
        end = fm_matches[idx + 1].start() if idx + 1 < len(fm_matches) else len(front_tex)
        chunk = front_tex[start:end]
        # Remove \addcontentsline
        chunk = re.sub(r"\\addcontentsline\{[^}]+\}\{[^}]+\}\{[^}]+\}", "", chunk)
        slug = fm_slugs.get(title, f"front-{idx+1}")
        pages.append(
            PageDoc(
                slug=slug,
                url=f"frontmatter/{slug}/index.html",
                eyebrow="卷首导读",
                title=title,
                group_id="frontmatter",
                group_title="卷首导读",
                chapter_num=None,
                raw_tex=chunk.strip(),
            )
        )

    # 2. Parts 1..6 and 30 Chapters
    ch_counter = 0
    for part_num in range(1, 7):
        part_tex = clean_comments_safely((SOURCE_DIR / "contents" / f"part{part_num}.tex").read_text(encoding="utf-8"))
        m_part = re.search(r"\\part\{([^}]+)\}", part_tex)
        part_title = m_part.group(1).strip() if m_part else f"Part {part_num}"
        part_titles[part_num] = part_title

        ch_matches = list(re.finditer(r"\\chapter\{([^}]+)\}", part_tex))
        for idx, cm in enumerate(ch_matches):
            ch_counter += 1
            ch_title = cm.group(1).strip()
            c_start = cm.end()
            c_end = ch_matches[idx + 1].start() if idx + 1 < len(ch_matches) else len(part_tex)
            chunk = part_tex[c_start:c_end].strip()
            slug = f"ch{ch_counter:02d}"
            pages.append(
                PageDoc(
                    slug=slug,
                    url=f"part-{part_num}/{slug}/index.html",
                    eyebrow=f"Part {part_num} · 第 {ch_counter:02d} 章",
                    title=f"第 {ch_counter} 章 · {ch_title}",
                    group_id=f"part-{part_num}",
                    group_title=part_title,
                    chapter_num=ch_counter,
                    raw_tex=chunk,
                    is_quiz=(ch_counter == 28),
                )
            )

    return pages, part_titles, bib


def build_label_map(pages: List[PageDoc]) -> Dict[str, Tuple[str, str]]:
    """Pre-scan \\label{...} across all chapters/sections/figures/equations to resolve \\ref{...}."""
    lmap: Dict[str, Tuple[str, str]] = {}
    for p in pages:
        # Check chapter label near start
        m_ch_lbl = re.match(r"\s*\\label\{([^}]+)\}", p.raw_tex)
        if m_ch_lbl:
            ch_disp = f"第 {p.chapter_num} 章" if p.chapter_num else p.title
            lmap[m_ch_lbl.group(1)] = (p.url, ch_disp)

        # Sections & subsections (with hierarchical numbering for numbered chapters)
        s_num = 0
        ss_num = 0
        for m in re.finditer(r"\\(section|subsection)(\*)?\{([^}]+)\}(?:\s*\\label\{([^}]+)\})?", p.raw_tex):
            htype = m.group(1)
            starred = bool(m.group(2))
            title = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", m.group(3)).strip()
            lbl = m.group(4).strip() if m.group(4) else None
            num_prefix = ""
            if not starred and p.chapter_num is not None:
                if htype == "section":
                    s_num += 1
                    ss_num = 0
                    num_prefix = f"{p.chapter_num}.{s_num} "
                elif htype == "subsection":
                    ss_num += 1
                    num_prefix = f"{p.chapter_num}.{s_num}.{ss_num} "
            if lbl:
                lmap[lbl] = (f"{p.url}#{slugify(lbl)}", f"{num_prefix}{title}")

        # Figures & Tables & Equations
        for m in re.finditer(r"\\label\{([^}]+)\}", p.raw_tex):
            lbl = m.group(1).strip()
            if lbl not in lmap:
                if lbl.startswith("fig:"):
                    lmap[lbl] = (f"{p.url}#{slugify(lbl)}", "相关图示")
                elif lbl.startswith("tab:"):
                    lmap[lbl] = (f"{p.url}", "相关表格")
                elif lbl.startswith("eq:"):
                    lmap[lbl] = (f"{p.url}#{slugify(lbl)}", "公式")
                else:
                    lmap[lbl] = (p.url, p.title)
    return lmap


# ---------------------------------------------------------------------------
# HTML Shell Builders
# ---------------------------------------------------------------------------

def render_head(title: str, root_prefix: str, css_file: str, is_doc: bool = True) -> str:
    katex_links = (
        '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.css">\n'
        '<link id="hljs-theme" rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/github.min.css">\n'
        if is_doc
        else ""
    )
    return f"""<!DOCTYPE html>
<html lang="zh-CN" data-theme="light">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)} | 智能体 AI 漫游指南</title>
  <meta name="description" content="《智能体 AI 漫游指南：从基础到系统》中文在线阅读版 —— 覆盖 Transformer、GPU 系统、RL 对齐、推理模型、RAG、MCP、A2A 与多智能体架构。">
  <link rel="icon" type="image/svg+xml" href="{root_prefix}assets/images/logo.svg">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Noto+Sans+SC:wght@400;500;700;800&family=JetBrains+Mono:wght@400;600&display=swap" rel="stylesheet">
  {katex_links}<link rel="stylesheet" href="{root_prefix}assets/css/{css_file}">
  <script>
    (function(){{
      try {{
        var t = localStorage.getItem('agentic_guide_theme');
        if (t === 'dark' || t === 'light') document.documentElement.setAttribute('data-theme', t);
      }} catch(e) {{}}
    }})();
  </script>
</head>"""


def render_search_modal() -> str:
    return """<div class="search-modal" id="search-modal" role="dialog" aria-modal="true" aria-label="站内搜索">
  <div class="search-dialog">
    <div class="search-input-wrap">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
      <input class="search-input" id="search-input" type="search" placeholder="搜索章节、公式、算法、MCP、GRPO、108 题..." autocomplete="off">
      <span class="search-kbd">ESC</span>
    </div>
    <div class="search-results" id="search-results"></div>
  </div>
</div>"""


def render_header(root_prefix: str, active_group: str) -> str:
    nav_items = [
        ("index.html", "首页", "home"),
        ("frontmatter/index.html", "导读", "frontmatter"),
        ("part-1/index.html", "基础", "part-1"),
        ("part-2/index.html", "RL 方法", "part-2"),
        ("part-3/index.html", "推理", "part-3"),
        ("part-4/index.html", "评估", "part-4"),
        ("part-5/index.html", "智能体 AI", "part-5"),
        ("part-6/index.html", "自测参考", "part-6"),
        ("references/index.html", "文献", "references"),
    ]
    nav_links = "\n".join(
        f'<a href="{root_prefix}{href}" class="{"is-active" if gid == active_group else ""}">{label}</a>'
        for href, label, gid in nav_items
    )
    return f"""<header class="doc-header">
  <div class="doc-header-inner">
    <div class="header-left">
      <button class="mobile-menu-btn" id="mobile-menu-btn" type="button" aria-label="打开目录">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><line x1="3" y1="6" x2="21" y2="6"/><line x1="3" y1="12" x2="21" y2="12"/><line x1="3" y1="18" x2="21" y2="18"/></svg>
      </button>
      <a href="{root_prefix}index.html" class="brand">
        <img src="{root_prefix}assets/images/logo.svg" alt="Agentic AI Guide logo" class="brand-logo">
        <span class="brand-text">Agentic AI 指南</span>
      </a>
    </div>
    <nav class="doc-nav" aria-label="全书板块">{nav_links}</nav>
    <div class="header-actions">
      <button class="search-trigger" type="button" data-open-search aria-label="站内搜索">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
        <span>搜索</span>
        <span class="search-kbd">Ctrl K</span>
      </button>
      <a class="github-star-btn" href="{GITHUB_REPO_URL}" target="_blank" rel="noopener" aria-label="在 GitHub 点 Star">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="currentColor"><path d="M12 .7a11.5 11.5 0 0 0-3.64 22.41c.58.11.79-.25.79-.56v-2.22c-3.22.7-3.9-1.37-3.9-1.37-.53-1.34-1.29-1.7-1.29-1.7-1.05-.72.08-.71.08-.71 1.16.08 1.78 1.2 1.78 1.2 1.03 1.77 2.71 1.26 3.37.96.1-.75.4-1.26.73-1.55-2.57-.29-5.27-1.29-5.27-5.69 0-1.26.45-2.29 1.19-3.09-.12-.29-.52-1.47.11-3.05 0 0 .97-.31 3.16 1.18a10.94 10.94 0 0 1 5.76 0c2.19-1.49 3.16-1.18 3.16-1.18.63 1.58.23 2.76.11 3.05.74.8 1.19 1.83 1.19 3.09 0 4.41-2.71 5.39-5.29 5.68.42.36.79 1.06.79 2.14v3.16c0 .31.21.68.8.56A11.5 11.5 0 0 0 12 .7Z"/></svg>
        <span>Star</span>
      </a>
      <button class="theme-toggle" id="theme-toggle" type="button" aria-label="切换主题" title="切换主题">
        <svg class="icon-sun" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
        <svg class="icon-moon" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
      </button>
    </div>
  </div>
</header>"""


def render_sidebar(
    groups: List[Tuple[str, str, str, List[PageDoc]]],
    current_url: str,
    current_group: str,
    root_prefix: str,
) -> str:
    chevron = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"/></svg>'
    blocks = []
    for gid, gtitle, gurl, items in groups:
        is_open = gid == current_group
        is_cur_part = gid == current_group
        cls = "nav-module" + (" is-open" if is_open else "") + (" is-current-part" if is_cur_part else "")
        if items:
            arts = "\n".join(
                f'<a class="nav-article {"is-current" if p.url == current_url else ""}" href="{root_prefix}{p.url}">{html.escape(p.title)}</a>'
                for p in items
            )
            blocks.append(
                f'<div class="{cls}">'
                f'<div class="nav-module-head">'
                f'<button class="nav-toggle-btn" type="button" aria-label="展开或折叠">{chevron}</button>'
                f'<a class="nav-module-link" href="{root_prefix}{gurl}">{html.escape(gtitle)}</a>'
                f'</div>'
                f'<div class="nav-articles">{arts}</div>'
                f'</div>'
            )
        else:
            blocks.append(
                f'<div class="{cls}">'
                f'<div class="nav-module-head">'
                f'<span style="width:24px;flex-shrink:0"></span>'
                f'<a class="nav-module-link" href="{root_prefix}{gurl}">{html.escape(gtitle)}</a>'
                f'</div></div>'
            )
    return f"""<aside class="doc-sidebar" aria-label="全书目录">
  <p class="sidebar-label">LEARNING MAP</p>
  {"".join(blocks)}
</aside>"""


def render_toc(headings: List[HeadingItem]) -> str:
    if not headings:
        return '<aside class="doc-toc"><p class="toc-label">本页目录</p><div id="toc-list"></div></aside>'
    items = "\n".join(
        f'<a href="#{html.escape(h.id)}" class="toc-item {"toc-h3" if h.level == 3 else "toc-h2"}" data-target="{html.escape(h.id)}">{html.escape(h.title)}</a>'
        for h in headings
    )
    return f"""<aside class="doc-toc" aria-label="本页目录">
  <p class="toc-label">本页目录</p>
  <div id="toc-list">{items}</div>
</aside>"""


def render_doc_page(
    *,
    root_prefix: str,
    title: str,
    eyebrow: str,
    active_group: str,
    current_url: str,
    groups: List[Tuple[str, str, str, List[PageDoc]]],
    article_html: str,
    headings: List[HeadingItem],
    meta_pills: List[str],
    prev_page: Optional[Tuple[str, str]],
    next_page: Optional[Tuple[str, str]],
    is_quiz: bool = False,
) -> str:
    head = render_head(title, root_prefix, "docs.css", is_doc=True)
    header = render_header(root_prefix, active_group)
    sidebar = render_sidebar(groups, current_url, active_group, root_prefix)
    toc = render_toc(headings)
    meta_html = (
        '<div class="doc-meta-bar">' + "".join(f'<span class="doc-meta-pill">{html.escape(m)}</span>' for m in meta_pills) + "</div>"
        if meta_pills
        else ""
    )
    quiz_bar = (
        '<div class="quiz-toolbar">'
        '<span>💡 共 108 道系统化自测题，建议先独立思考再核对解答。</span>'
        '<button class="quiz-toggle-btn" id="quiz-mode-toggle" type="button">开启自测模式（隐藏解答）</button>'
        "</div>"
        if is_quiz
        else ""
    )

    prev_html = (
        f'<a class="pager-btn pager-prev" href="{root_prefix}{prev_page[0]}"><span class="pager-label">← 上一篇</span><span class="pager-title">{html.escape(prev_page[1])}</span></a>'
        if prev_page
        else "<div></div>"
    )
    next_html = (
        f'<a class="pager-btn pager-next" href="{root_prefix}{next_page[0]}"><span class="pager-label">下一篇 →</span><span class="pager-title">{html.escape(next_page[1])}</span></a>'
        if next_page
        else "<div></div>"
    )

    return f"""{head}
<body data-root="{root_prefix}">
<div class="reading-progress" id="reading-progress"></div>
<div class="site-shell">
  {header}
  <main class="doc-main">
    {sidebar}
    <article class="doc-article">
      <p class="doc-eyebrow">{html.escape(eyebrow)}</p>
      <h1>{html.escape(title)}</h1>
      {meta_html}
      {quiz_bar}
      {article_html}
      <div class="article-feedback">
        <span>本页内容有帮助吗？</span>
        <button class="feedback-btn" id="btn-like" type="button">👍 有帮助</button>
        <button class="feedback-btn" id="btn-dislike" type="button">👎 待改进</button>
        <span>|</span>
        <a href="{UPSTREAM_ZH_URL}/issues/new" target="_blank" rel="noopener">译文勘误反馈 ↗</a>
      </div>
      <nav class="doc-pager" aria-label="章节导航">
        {prev_html}
        {next_html}
      </nav>
    </article>
    {toc}
  </main>
  <footer class="doc-footer">
    <div class="doc-footer-inner">
      <span>智能体 AI 漫游指南 · 原著 Haggai Roitman · 中文翻译 Chasing1020 · CC BY-SA 4.0</span>
      <div class="footer-links">
        <a href="{root_prefix}index.html">首页</a>
        <a href="{UPSTREAM_ZH_URL}" target="_blank" rel="noopener">原译本仓库</a>
        <a href="{GITHUB_REPO_URL}" target="_blank" rel="noopener">网站源码</a>
      </div>
    </div>
  </footer>
</div>
<button class="back-to-top" id="back-to-top" type="button" aria-label="回到顶部">↑</button>
<div class="lightbox-overlay" id="lightbox-overlay"><img id="lightbox-img" src="" alt=""></div>
{render_search_modal()}
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/katex.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/contrib/auto-render.min.js"></script>
<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>
<script src="{root_prefix}assets/js/search-index.js"></script>
<script src="{root_prefix}assets/js/docs.js"></script>
</body>
</html>"""


def render_homepage(
    pages: List[PageDoc],
    part_titles: Dict[int, str],
    groups: List[Tuple[str, str, str, List[PageDoc]]],
    bib_count: int,
) -> str:
    head = render_head("首页 · 从基础到系统", "./", "style.css", is_doc=False)

    # Roadmap cards (00 Frontmatter + 01..06 Parts + 07 References)
    roadmap_cards: List[str] = []
    fm_pages = [p for p in pages if p.group_id == "frontmatter"]
    roadmap_cards.append(
        f"""<a class="roadmap-card" href="./frontmatter/index.html">
  <div class="roadmap-top"><span class="roadmap-index idx-emerald">00</span><span class="module-badge module-badge--done">{len(fm_pages)} 篇 · 导读</span></div>
  <h3>卷首导读与缩略语表</h3>
  <p>包含免责声明、作者简介、2026 全景与 1.3 版更新前言、现代 AI 流水线引言及全书高频专业缩略语速查表。</p>
  <div class="roadmap-meta"><span>Frontmatter · 导读</span><span class="roadmap-arrow">进入板块 →</span></div>
</a>"""
    )
    for part_num in range(1, 7):
        pinfo = PART_DESCRIPTIONS[part_num]
        part_chs = [p for p in pages if p.group_id == f"part-{part_num}"]
        ch_range = f"第 {part_chs[0].chapter_num}–{part_chs[-1].chapter_num} 章" if len(part_chs) > 1 else f"第 {part_chs[0].chapter_num} 章"
        roadmap_cards.append(
            f"""<a class="roadmap-card" href="./part-{part_num}/index.html">
  <div class="roadmap-top"><span class="roadmap-index {pinfo['badge_cls']}">0{part_num}</span><span class="module-badge module-badge--done">{len(part_chs)} 章 · 已完成</span></div>
  <h3>Part {part_num} · {html.escape(part_titles[part_num])}</h3>
  <p>{html.escape(pinfo['summary'])}</p>
  <div class="roadmap-meta"><span>{ch_range}</span><span class="roadmap-arrow">进入板块 →</span></div>
</a>"""
        )
    roadmap_cards.append(
        f"""<a class="roadmap-card" href="./references/index.html">
  <div class="roadmap-top"><span class="roadmap-index idx-purple">07</span><span class="module-badge module-badge--done">{bib_count} 篇 · 文献</span></div>
  <h3>全书参考文献库</h3>
  <p>收录 Transformer、FlashAttention、PPO/DPO/GRPO、DeepSeek-R1、MCP、A2A、SWE-bench 等核心论文与技术报告链接。</p>
  <div class="roadmap-meta"><span>Bibliography</span><span class="roadmap-arrow">查看文献 →</span></div>
</a>"""
    )

    # 30-chapter compact directory grouped by Part
    ch_group_cards = []
    for part_num in range(1, 7):
        part_chs = [p for p in pages if p.group_id == f"part-{part_num}"]
        links = "\n".join(
            f'<li><a href="./{p.url}"><span class="chapter-num-tag">CH {p.chapter_num:02d}</span><span>{html.escape(p.title.split("·", 1)[-1].strip())}</span></a></li>'
            for p in part_chs
        )
        ch_group_cards.append(
            f"""<div class="chapter-group-card">
  <div class="chapter-group-head">
    <span class="chapter-group-title">Part {part_num} · {html.escape(part_titles[part_num])}</span>
    <a class="chapter-group-link" href="./part-{part_num}/index.html">板块概览 →</a>
  </div>
  <ul class="chapter-mini-list">{links}</ul>
</div>"""
        )

    return f"""{head}
<body data-root="./">
<div class="page-shell">
  <nav class="site-nav">
    <div class="nav-inner">
      <a href="./index.html" class="brand">
        <img src="./assets/images/logo.svg" alt="logo" class="brand-logo">
        <span class="brand-text">Agentic AI 指南</span>
      </a>
      <div class="nav-links">
        <a class="nav-link" href="./frontmatter/index.html">全书导读</a>
        <a class="nav-link" href="./part-1/index.html">基础</a>
        <a class="nav-link" href="./part-2/index.html">RL 方法</a>
        <a class="nav-link" href="./part-3/index.html">推理</a>
        <a class="nav-link" href="./part-5/index.html">智能体 AI</a>
        <a class="nav-link" href="./part-6/index.html">108 题自测</a>
      </div>
      <div class="nav-actions">
        <button class="search-trigger" type="button" data-open-search>
          <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/></svg>
          <span>搜索</span>
          <span class="search-kbd">Ctrl K</span>
        </button>
        <a class="github-star-btn" href="{GITHUB_REPO_URL}" target="_blank" rel="noopener">★ Star</a>
        <button class="theme-toggle" id="theme-toggle" type="button" aria-label="切换主题">
          <svg class="icon-sun" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>
          <svg class="icon-moon" width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>
        </button>
        <a class="nav-cta" href="./part-1/ch01/index.html">开始阅读 →</a>
      </div>
    </div>
  </nav>

  <section class="hero">
    <div class="hero-grid">
      <div>
        <div class="hero-eyebrow">📖 The Hitchhiker's Guide to Agentic AI · 中文在线全本</div>
        <h1 class="hero-title">
          智能体 AI 漫游指南
          <span class="hero-title-accent">从基础原理到生产系统</span>
        </h1>
        <p class="hero-desc">
          全书 30 章、6 大板块、598 页，系统串联 Transformer 底层机制、GPU 分布式训练、PPO/DPO/GRPO 强化学习对齐、推理模型、评估基准，到 RAG、记忆、MCP、A2A 与多智能体工程实战。
        </p>
        <div class="hero-actions">
          <a class="btn-secondary" href="./frontmatter/preface/index.html">阅读前言与导读</a>
          <a class="btn-primary" href="./part-1/ch01/index.html">从第 1 章开始读 →</a>
          <a class="btn-secondary" href="./part-6/ch28/index.html">108 道自测题</a>
        </div>
      </div>

      <div class="hero-visual">
        <div class="terminal">
          <div class="terminal-bar">
            <div class="terminal-dots"><span class="dot-r"></span><span class="dot-y"></span><span class="dot-g"></span></div>
            <span class="terminal-title">agentic_stack.py — v1.3 (2026)</span>
          </div>
          <pre class="terminal-body"><code><span class="t-kw">class</span> <span class="t-fn">AgenticSystem</span>:
    <span class="t-cm"># Part I–III: 基础架构、RL 对齐与推理涌现</span>
    backbone = <span class="t-str">"Transformer + MLA + FlashAttention"</span>
    align    = [<span class="t-str">"SFT"</span>, <span class="t-str">"PPO"</span>, <span class="t-str">"DPO"</span>, <span class="t-str">"GRPO"</span>, <span class="t-str">"RLVR"</span>]

    <span class="t-kw">def</span> <span class="t-fn">run</span>(self, goal: str):
        <span class="t-cm"># Part V: 知识 × 记忆 × 编排 × 协议</span>
        ctx = self.memory.retrieve(goal) + self.rag(goal)
        <span class="t-kw">while not</span> self.done:
            plan = self.reasoner.think(ctx)
            obs  = self.mcp.call(plan.tool)
            ctx  = self.harness.compact(ctx, obs)
        <span class="t-kw">return</span> self.a2a.handoff_or_finish(ctx)</code></pre>
        </div>
      </div>
    </div>

    <div class="credit-banner">
      <div class="credit-info">
        <span class="credit-badge">CC BY-SA 4.0</span>
        <span class="credit-text">
          原著：<strong>Haggai Roitman</strong>（Version 1.3, 2026） · 中文翻译：<strong>@Chasing1020</strong> · 完整保留公式、图解、代码与文献引用
        </span>
      </div>
      <a class="credit-link" href="{UPSTREAM_ZH_URL}" target="_blank" rel="noopener">查看中文翻译原仓库 ↗</a>
    </div>

    <div class="hero-stats">
      <div class="hero-stat-card"><div class="hero-stat-num">30</div><div class="hero-stat-label">完整正文章节</div></div>
      <div class="hero-stat-card"><div class="hero-stat-num">6</div><div class="hero-stat-label">核心技术板块</div></div>
      <div class="hero-stat-card"><div class="hero-stat-num">108</div><div class="hero-stat-label">测验题与精解</div></div>
      <div class="hero-stat-card"><div class="hero-stat-num">{bib_count}</div><div class="hero-stat-label">参考文献索引</div></div>
    </div>
  </section>

  <section class="section" id="roadmap">
    <div class="section-heading">
      <h2>全书学习路线</h2>
      <p>从底层计算与模型结构出发，经历强化学习对齐与推理模型，最终构建可落地的智能体系统。</p>
    </div>
    <div class="roadmap-grid">
      {"".join(roadmap_cards)}
    </div>
  </section>

  <section class="section" id="chapters">
    <div class="section-heading">
      <h2>30 章目录速达</h2>
      <p>点击任意章节直接进入三栏沉浸式阅读视图，支持数学公式渲染、代码高亮、图解缩放与全站搜索。</p>
    </div>
    <div class="chapter-groups">
      {"".join(ch_group_cards)}
    </div>
  </section>

  <section class="section" id="why">
    <div class="section-heading">
      <h2>为什么读这本指南</h2>
      <p>贯穿全书的三条工程原则，帮助研究者与工程师建立真正可用的全栈直觉。</p>
    </div>
    <div class="intro-grid">
      <article class="intro-card">
        <h3>先直觉，后形式化</h3>
        <p>在给出任何复杂推导或损失函数之前，先用清晰语言讲透“为什么需要它”以及它在系统里解决了什么瓶颈。</p>
      </article>
      <article class="intro-card">
        <h3>面向工程实现</h3>
        <p>全书穿插 215+ 段可直接对照的代码清单、显存预算公式、超参数对比表、架构图解与常见崩溃排查指南。</p>
      </article>
      <article class="intro-card">
        <h3>从芯片到多智能体闭环</h3>
        <p>打破“做算法的不管系统、写 Agent 的不懂底层训练”的割裂，打通 GPU 集群 → RLVR 推理 → MCP/A2A 生产编排。</p>
      </article>
    </div>
  </section>

  <footer class="site-footer">
    <div class="footer-inner">
      <span>智能体 AI 漫游指南（中文在线版） · Haggai Roitman 原著 · Chasing1020 翻译 · CC BY-SA 4.0</span>
      <div class="footer-links">
        <a href="./frontmatter/disclaimer/index.html">免责与许可</a>
        <a href="./part-6/ch29/index.html">速查手册</a>
        <a href="{UPSTREAM_ZH_URL}" target="_blank" rel="noopener">原译本仓库</a>
        <a href="{GITHUB_REPO_URL}" target="_blank" rel="noopener">GitHub</a>
      </div>
    </div>
  </footer>
</div>
{render_search_modal()}
<script src="./assets/js/search-index.js"></script>
<script src="./assets/js/docs.js"></script>
</body>
</html>"""


def build_site() -> None:
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    # Copy CSS, JS, Logo, Figures
    shutil.copytree(SRC_ASSETS_DIR, OUT_DIR / "assets", dirs_exist_ok=True)
    fig_out = OUT_DIR / "assets" / "figures"
    fig_out.mkdir(parents=True, exist_ok=True)
    for fig in (SOURCE_DIR / "figures").glob("*"):
        if fig.is_file():
            shutil.copy2(fig, fig_out / fig.name)

    pages, part_titles, bib = extract_pages()
    label_map = build_label_map(pages)

    # Convert every PageDoc's LaTeX to HTML
    for p in pages:
        depth = len(Path(p.url).parts) - 1  # e.g., frontmatter/disclaimer/index.html -> 2 -> "../../"
        root_prefix = "../" * depth
        used_ids: set = set()
        conv = LatexConverter(
            bib=bib,
            label_map=label_map,
            root_prefix=root_prefix,
            used_ids=used_ids,
            chapter_num=p.chapter_num,
            is_quiz=p.is_quiz,
        )
        p.html_body = conv.convert(p.raw_tex)
        p.headings = conv.headings
        p.code_count = conv.code_count
        p.fig_count = conv.fig_count
        plain = re.sub(r"<[^>]+>", " ", p.html_body)
        plain = html.unescape(re.sub(r"\s+", " ", plain)).strip()
        p.plain_text = plain
        p.word_count = len(plain)

    # Build sidebar groups (Frontmatter + Part 1..6 + References)
    groups: List[Tuple[str, str, str, List[PageDoc]]] = []
    groups.append(("frontmatter", "卷首导读", "frontmatter/index.html", [p for p in pages if p.group_id == "frontmatter"]))
    for part_num in range(1, 7):
        groups.append(
            (
                f"part-{part_num}",
                f"Part {part_num} · {part_titles[part_num]}",
                f"part-{part_num}/index.html",
                [p for p in pages if p.group_id == f"part-{part_num}"],
            )
        )
    groups.append(("references", f"参考文献（{len(bib)}）", "references/index.html", []))

    # Build linear reading order across all overview & content pages
    ordered_pages: List[Tuple[str, str]] = []
    ordered_pages.append(("frontmatter/index.html", "卷首导读概览"))
    for p in pages:
        if p.group_id == "frontmatter":
            ordered_pages.append((p.url, p.title))
    for part_num in range(1, 7):
        ordered_pages.append((f"part-{part_num}/index.html", f"Part {part_num} · {part_titles[part_num]}"))
        for p in pages:
            if p.group_id == f"part-{part_num}":
                ordered_pages.append((p.url, p.title))
    ordered_pages.append(("references/index.html", "全书参考文献"))

    order_idx = {url: i for i, (url, _) in enumerate(ordered_pages)}

    def get_neighbors(url: str) -> Tuple[Optional[Tuple[str, str]], Optional[Tuple[str, str]]]:
        idx = order_idx.get(url, -1)
        prev_p = ordered_pages[idx - 1] if idx > 0 else None
        next_p = ordered_pages[idx + 1] if 0 <= idx < len(ordered_pages) - 1 else None
        return prev_p, next_p

    # 1. Write content pages (frontmatter & 30 chapters)
    for p in pages:
        depth = len(Path(p.url).parts) - 1
        root_prefix = "../" * depth
        prev_p, next_p = get_neighbors(p.url)
        read_min = max(1, round(p.word_count / 420))
        pills = [f"约 {read_min} 分钟阅读", f"{len(p.headings)} 个小节"]
        if p.code_count:
            pills.append(f"{p.code_count} 段代码")
        if p.fig_count:
            pills.append(f"{p.fig_count} 张图示")

        full_html = render_doc_page(
            root_prefix=root_prefix,
            title=p.title,
            eyebrow=p.eyebrow,
            active_group=p.group_id,
            current_url=p.url,
            groups=groups,
            article_html=p.html_body,
            headings=p.headings,
            meta_pills=pills,
            prev_page=prev_p,
            next_page=next_p,
            is_quiz=p.is_quiz,
        )
        out_path = OUT_DIR / p.url
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(full_html, encoding="utf-8")

    # 2. Write Frontmatter Overview Page (Zero2Agent module overview style)
    fm_pages = [p for p in pages if p.group_id == "frontmatter"]
    fm_rows = "".join(
        f'<tr><td>0{i+1}</td><td><a href="{p.slug}/index.html">{html.escape(p.title)}</a></td><td>{html.escape(p.plain_text[:90])}...</td></tr>'
        for i, p in enumerate(fm_pages)
    )
    fm_body = f"""<p>在进入正文 30 章之前，建议先浏览卷首导读部分，了解本书的写作动机、2026 年技术全景、1.3 版新增内容以及全书统一使用的缩略语约定。</p>
<h2 id="overview">这个板块覆盖什么</h2>
<div class="table-wrap"><table>
  <thead><tr><th>#</th><th>篇章</th><th>内容摘要</th></tr></thead>
  <tbody>{fm_rows}</tbody>
</table></div>
<h2 id="start">从哪里开始</h2>
<ul>
  <li>想快速掌握全书脉络与 1.3 版新增特性，推荐阅读 <a href="preface/index.html">前言</a> 与 <a href="introduction/index.html">引言</a>。</li>
  <li>阅读后续公式或缩写遇到陌生术语时，可随时查阅 <a href="glossary/index.html">缩略语表</a>。</li>
</ul>"""
    fm_headings = [
        HeadingItem(2, "overview", "这个板块覆盖什么"),
        HeadingItem(2, "start", "从哪里开始"),
    ]
    prev_p, next_p = get_neighbors("frontmatter/index.html")
    (OUT_DIR / "frontmatter" / "index.html").write_text(
        render_doc_page(
            root_prefix="../",
            title="卷首导读与全书概览",
            eyebrow="Frontmatter · 导读",
            active_group="frontmatter",
            current_url="frontmatter/index.html",
            groups=groups,
            article_html=fm_body,
            headings=fm_headings,
            meta_pills=[f"{len(fm_pages)} 篇导读"],
            prev_page=prev_p,
            next_page=next_p,
        ),
        encoding="utf-8",
    )

    # 3. Write Part 1..6 Overview Pages (exact Zero2Agent learn-langgraph/ style!)
    for part_num in range(1, 7):
        pinfo = PART_DESCRIPTIONS[part_num]
        part_chs = [p for p in pages if p.group_id == f"part-{part_num}"]
        rows = []
        for p in part_chs:
            h2s = [h.title for h in p.headings if h.level == 2]
            if h2s:
                picked = []
                total_len = 0
                for ht in h2s:
                    if picked and total_len + len(ht) > 86:
                        break
                    picked.append(ht)
                    total_len += len(ht) + 3
                sec_preview = " · ".join(picked) + (" …" if len(picked) < len(h2s) else "")
            else:
                sec_preview = p.plain_text[:86].rstrip() + " …"
            ch_short_title = p.title.split("·", 1)[-1].strip()
            rows.append(
                f'<tr><td>{p.chapter_num:02d}</td><td><a href="{p.slug}/index.html">{html.escape(ch_short_title)}</a></td><td>{html.escape(sec_preview)}</td></tr>'
            )
        prereq_lis = "".join(f"<li>{html.escape(item)}</li>" for item in pinfo["prereq"])
        first_ch = part_chs[0]
        part_body = f"""<p>{html.escape(pinfo['summary'])}</p>
<h2 id="coverage">这个板块覆盖什么</h2>
<div class="table-wrap"><table>
  <thead><tr><th>#</th><th>章节</th><th>核心主题</th></tr></thead>
  <tbody>{"".join(rows)}</tbody>
</table></div>
<h2 id="prerequisites">前置知识</h2>
<ul>{prereq_lis}</ul>
<h2 id="where-to-start">从哪里开始</h2>
<p>点击进入本板块第一章：<a href="{first_ch.slug}/index.html">{html.escape(first_ch.title)}</a>，或从左侧 Learning Map 直接跳转至感兴趣的小节。</p>"""
        part_headings = [
            HeadingItem(2, "coverage", "这个板块覆盖什么"),
            HeadingItem(2, "prerequisites", "前置知识"),
            HeadingItem(2, "where-to-start", "从哪里开始"),
        ]
        prev_p, next_p = get_neighbors(f"part-{part_num}/index.html")
        part_out = OUT_DIR / f"part-{part_num}" / "index.html"
        part_out.parent.mkdir(parents=True, exist_ok=True)
        part_out.write_text(
            render_doc_page(
                root_prefix="../",
                title=f"Part {part_num} · {part_titles[part_num]}",
                eyebrow=pinfo["eyebrow"],
                active_group=f"part-{part_num}",
                current_url=f"part-{part_num}/index.html",
                groups=groups,
                article_html=part_body,
                headings=part_headings,
                meta_pills=[f"共 {len(part_chs)} 章"],
                prev_page=prev_p,
                next_page=next_p,
            ),
            encoding="utf-8",
        )

    # 4. Write References Page
    bib_items_html = []
    for entry in bib.values():
        url_part = f' <a href="{html.escape(entry.url)}" target="_blank" rel="noopener">[原文链接 ↗]</a>' if entry.url else ""
        venue_part = f" <em>{html.escape(entry.venue)}</em>." if entry.venue else ""
        year_part = f" ({html.escape(entry.year)})" if entry.year else ""
        bib_items_html.append(
            f'<li class="bib-item" id="bib-{html.escape(entry.key)}">'
            f'<span class="bib-num">[{entry.index}]</span>'
            f'<strong>{html.escape(entry.author)}</strong>{year_part}. '
            f'“{html.escape(entry.title)}”.{venue_part}{url_part}'
            f"</li>"
        )
    ref_body = f"""<p>本页收录原书《智能体 AI 漫游指南》引用的全部 <strong>{len(bib)}</strong> 篇论文、技术报告与开源项目参考，支持从正文的 <code>[编号]</code> 徽章直接跳转定位。</p>
<h2 id="bib-list">参考文献目录</h2>
<ul class="bib-list">{"".join(bib_items_html)}</ul>"""
    ref_dir = OUT_DIR / "references"
    ref_dir.mkdir(parents=True, exist_ok=True)
    prev_p, next_p = get_neighbors("references/index.html")
    (ref_dir / "index.html").write_text(
        render_doc_page(
            root_prefix="../",
            title="参考文献（Bibliography）",
            eyebrow="Appendix · 文献索引",
            active_group="references",
            current_url="references/index.html",
            groups=groups,
            article_html=ref_body,
            headings=[HeadingItem(2, "bib-list", "参考文献目录")],
            meta_pills=[f"{len(bib)} 篇文献"],
            prev_page=prev_p,
            next_page=next_p,
        ),
        encoding="utf-8",
    )

    # 5. Write Search Index JS (works over both HTTP and file://)
    search_items = []
    for p in pages:
        search_items.append(
            {
                "title": p.title,
                "group": f"{p.eyebrow} · {p.group_title}",
                "url": p.url,
                "headings": [h.title for h in p.headings],
                "text": p.plain_text[:4500],
            }
        )
    (OUT_DIR / "assets" / "js" / "search-index.js").write_text(
        "window.SEARCH_INDEX = " + json.dumps(search_items, ensure_ascii=False) + ";\n",
        encoding="utf-8",
    )

    # 6. Write Homepage
    (OUT_DIR / "index.html").write_text(
        render_homepage(pages, part_titles, groups, len(bib)),
        encoding="utf-8",
    )

    # 7. Write .nojekyll for GitHub Pages
    (OUT_DIR / ".nojekyll").write_text("", encoding="utf-8")

    print(f"Built {len(pages)} book pages + 7 overviews + references + homepage into {OUT_DIR}")


if __name__ == "__main__":
    build_site()
