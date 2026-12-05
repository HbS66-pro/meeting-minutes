#!/usr/bin/env python3
"""超长会议转录预处理与切块脚本（防止 1–3 小时会议在整理时遗忘细节）

支持输入：.txt / .md / .srt / .docx（常见会议软件导出的录音原文）
功能：
  1. 统计转录体量（字符数、汉字数、行数），判断是否需要分段提取（默认阈值 15,000 字）
  2. 将 .docx / .srt 统一清洗为纯文本 UTF-8
  3. 超过阈值（或指定 --force-chunk）时，按自然段切分为带重叠上下文的若干块，
     落盘到指定目录并生成 manifest.md 覆盖清单，供 agent 逐块建「议题账本」后再合并成稿

用法:
    python prep_transcript.py 录音原文.md
    python prep_transcript.py 录音原文.docx --out-dir _chunks
    python prep_transcript.py 录音原文.txt --chunk-size 10000 --overlap-lines 5 --force-chunk
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
SRT_NOISE_RE = re.compile(r"^\d+$|-->")
SENTENCE_SPLIT_RE = re.compile(r"(?<=[。！？!?])\s*")
DEFAULT_THRESHOLD = 15000
DEFAULT_CHUNK_SIZE = 10000
DEFAULT_OVERLAP_LINES = 5


def _normalize_long_lines(lines: list[str], max_line_len: int) -> list[str]:
    """若导出工具把整场压成无换行超长行，按句末标点拆开，避免单块撑爆上下文"""
    out: list[str] = []
    for ln in lines:
        if len(ln) <= max_line_len:
            out.append(ln)
            continue
        parts = [p.strip() for p in SENTENCE_SPLIT_RE.split(ln) if p.strip()]
        buf = ""
        for part in parts:
            if buf and len(buf) + len(part) > max_line_len:
                out.append(buf)
                buf = part
            else:
                buf = (buf + part) if buf else part
            while len(buf) > max_line_len:
                out.append(buf[:max_line_len])
                buf = buf[max_line_len:]
        if buf:
            out.append(buf)
    return out


def read_transcript(path: Path) -> list[str]:
    """读取 .txt / .md / .srt / .docx，返回去空行后的行列表"""
    suffix = path.suffix.lower()
    if suffix == ".docx":
        try:
            from docx import Document
        except ImportError as exc:
            raise RuntimeError("读取 .docx 需要 python-docx（pip install python-docx）") from exc
        doc = Document(str(path))
        lines = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
        return lines

    text = path.read_text(encoding="utf-8-sig")
    raw_lines = [ln.strip() for ln in text.splitlines()]
    if suffix == ".srt":
        return [ln for ln in raw_lines if ln and not SRT_NOISE_RE.search(ln)]
    return [ln for ln in raw_lines if ln]


def count_metrics(lines: list[str]) -> dict[str, int]:
    joined = "\n".join(lines)
    cjk = len(CJK_RE.findall(joined))
    total_chars = sum(len(ln) for ln in lines)
    words = len(joined.split())
    return {
        "lines": len(lines),
        "total_chars": total_chars,
        "cjk_chars": cjk,
        "words": words,
        "effective_len": cjk if cjk >= total_chars * 0.3 else words,
    }


def split_lines(
    lines: list[str],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap_lines: int = DEFAULT_OVERLAP_LINES,
) -> list[tuple[int, int, list[str]]]:
    """按字符预算切块，保留行边界与重叠上下文 → [(start_line_1based, end_line_1based, chunk_lines)]"""
    if not lines:
        return []
    lines = _normalize_long_lines(lines, max(200, chunk_size // 2))
    chunks: list[tuple[int, int, list[str]]] = []
    n = len(lines)
    start = 0

    while start < n:
        acc = 0
        end = start
        while end < n:
            line_len = len(lines[end])
            if end > start and acc + line_len > chunk_size:
                break
            acc += line_len
            end += 1
        chunks.append((start + 1, end, lines[start:end]))
        if end >= n:
            break
        next_start = max(start + 1, end - overlap_lines)
        start = next_start
    return chunks


def write_chunks(
    source: Path,
    chunks: list[tuple[int, int, list[str]]],
    out_dir: Path,
    metrics: dict[str, int],
) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_lines = [
        f"# 转录切块覆盖清单：{source.name}",
        "",
        f"- 总行数：{metrics['lines']} 行 ｜ 总字符：{metrics['total_chars']} ｜ 汉字：{metrics['cjk_chars']}",
        f"- 切块数：{len(chunks)} 块（每块逐一提取议题账本，全部打勾后再合并成稿）",
        "",
        "| 块 | 文件 | 原文行号 | 字数 | 覆盖状态 | 涉及议题/页码 |",
        "|---|---|---|---|---|---|",
    ]
    for idx, (s_ln, e_ln, c_lines) in enumerate(chunks, 1):
        fname = f"chunk_{idx:02d}.txt"
        fpath = out_dir / fname
        header = f"=== Chunk {idx}/{len(chunks)} | Lines {s_ln}-{e_ln} of {metrics['lines']} ===\n"
        fpath.write_text(header + "\n".join(c_lines) + "\n", encoding="utf-8")
        c_chars = sum(len(x) for x in c_lines)
        manifest_lines.append(f"| {idx} | `{fname}` | L{s_ln}–L{e_ln} | {c_chars} | [ ] | |")

    manifest_lines.extend([
        "",
        "## 逐块提取账本模板（防止长会遗忘）",
        "每读完一块，按议题或页码记 5 栏，不凭记忆硬撑：",
        "- **议题 / 页码**：",
        "- **现状或原话依据**：",
        "- **结论 / 改法**：",
        "- **关键数字 / 日期 / 责任人**：",
        "- **分歧或待确认**：",
        "",
        "> 成稿后请删除本临时目录，避免敏感转录副本残留。",
    ])
    manifest_path = out_dir / "manifest.md"
    manifest_path.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    return manifest_path


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="会议转录体量检测、清洗与超长切块")
    ap.add_argument("input", type=Path, help="转录文件（.txt / .md / .srt / .docx）")
    ap.add_argument("--out-dir", type=Path, help="切块输出目录（默认与源文件同目录下的 _chunks_<文件名>）")
    ap.add_argument("--threshold", type=int, default=DEFAULT_THRESHOLD,
                    help=f"触发切块的字符阈值（默认 {DEFAULT_THRESHOLD}）")
    ap.add_argument("--chunk-size", type=int, default=DEFAULT_CHUNK_SIZE,
                    help=f"每块目标字符数（默认 {DEFAULT_CHUNK_SIZE}）")
    ap.add_argument("--overlap-lines", type=int, default=DEFAULT_OVERLAP_LINES,
                    help=f"相邻块重叠行数，防断句丢上下文（默认 {DEFAULT_OVERLAP_LINES}）")
    ap.add_argument("--force-chunk", action="store_true", help="即使未超阈值也执行切块")
    ap.add_argument("--export-txt", type=Path, help="顺带导出清洗后的完整纯文本 UTF-8（适合 .docx/.srt）")
    args = ap.parse_args(argv)

    if not args.input.is_file():
        print(f"[error] 找不到转录文件：{args.input}", file=sys.stderr)
        return 2

    try:
        lines = read_transcript(args.input)
    except Exception as exc:
        print(f"[error] 读取失败：{exc}", file=sys.stderr)
        return 2

    if not lines:
        print("[error] 转录文件无有效正文", file=sys.stderr)
        return 2

    metrics = count_metrics(lines)
    print(
        f"转录体检：{args.input.name} | {metrics['lines']} 行 | "
        f"{metrics['total_chars']} 字符（汉字 {metrics['cjk_chars']}）"
    )

    if args.export_txt:
        args.export_txt.parent.mkdir(parents=True, exist_ok=True)
        args.export_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
        print(f"已导出纯文本：{args.export_txt}")

    need_chunk = args.force_chunk or metrics["total_chars"] > args.threshold
    if not need_chunk:
        if args.input.suffix.lower() in (".docx", ".srt") and not args.export_txt:
            clean_path = args.input.with_name(args.input.stem + "_clean.txt")
            clean_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            print(f"已自动提取纯文本：{clean_path}")
        print(f"判定：未超过 {args.threshold} 字符，可直接整篇通读成稿。")
        return 0

    out_dir = args.out_dir or args.input.with_name(f"_chunks_{args.input.stem}")
    chunks = split_lines(lines, args.chunk_size, args.overlap_lines)
    manifest = write_chunks(args.input, chunks, out_dir, metrics)
    print(f"判定：属于超长会议转录（>{args.threshold} 字符），已切为 {len(chunks)} 块。")
    print(f"切块目录：{out_dir}")
    print(f"覆盖清单：{manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
