"""Automated tests for scripts/md2docx.py and scripts/prep_transcript.py."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from docx import Document

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import md2docx  # noqa: E402
import prep_transcript  # noqa: E402


class TestMd2Docx(unittest.TestCase):
    def test_build_and_verify_zh_a4_and_outline(self) -> None:
        md = (
            "\ufeff# 演示项目——方案评审会（2026-11-01）\n\n"
            "## 一、会议概要\n\n"
            "会议确认了采购预算口径与交付时间。\n\n"
            "## 二、讨论要点\n\n"
            "### 1. 预算含安装\n\n"
            "- 现清单 12 万不含安装。\n"
            "* ==按含安装重报，安装费单列==。\n\n"
            "**这一整行是很长的加粗正文，超过了三十六个字并且带句号结尾，绝对不能被误判成一级标题。**\n\n"
            "## 三、后续工作\n\n"
            "**事项：** 重报采购清单（采购，11.5 前）\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "draft.md"
            out = Path(tmp) / "out.docx"
            src.write_text(md, encoding="utf-8")

            rc = md2docx.main([str(src), str(out), "--check", "--lint", "--mode", "inductive"])
            self.assertEqual(rc, 0)
            self.assertTrue(out.is_file())

            blocks = md2docx.parse_markdown(src.read_text(encoding="utf-8-sig"))
            # 确认超长加粗正文没有被误判成 h1
            long_bold_kinds = [k for k, t in blocks if "绝对不能被误判" in t]
            self.assertEqual(long_bold_kinds, ["body"])
            # 确认 * 列表已剥离
            star_texts = [t for _, t in blocks if "按含安装重报" in t]
            self.assertEqual(star_texts, ["==按含安装重报，安装费单列==。"])

            # 确认 A4 与大纲级别
            problems = md2docx.verify(out, blocks, "zh")
            self.assertEqual(problems, [])

    def test_legacy_heading_compatibility(self) -> None:
        legacy_md = (
            "**实验楼采购会（10.19）**\n\n"
            "**一、会议概要**\n\n"
            "正文第一段。\n\n"
            "**二、讨论要点**\n\n"
            "**1. 预算口径**\n\n"
            "正文第二段。\n\n"
            "**这句话以句号结尾，不应被当成一级标题。**\n"
        )
        blocks = md2docx.parse_markdown(legacy_md)
        kinds = [k for k, _ in blocks]
        self.assertEqual(kinds, ["title", "h1", "body", "h1", "h2", "body", "body"])

    def test_build_and_verify_en(self) -> None:
        md = (
            "# Lab Procurement — First Review (2026-11-01)\n\n"
            "## Summary\n\n"
            "Budget updated to include installation.\n\n"
            "## Discussion\n\n"
            "### 1. Keep two small benches\n\n"
            "**Prioritize schedule** and keep `two-unit` plan.\n"
        )
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "notes.md"
            out = Path(tmp) / "notes.docx"
            src.write_text(md, encoding="utf-8")
            rc = md2docx.main([str(src), str(out), "--lang", "en", "--check", "--strict-lint"])
            self.assertEqual(rc, 0)
            doc = Document(str(out))
            self.assertNotIn("`", "\n".join(p.text for p in doc.paragraphs))

    def test_lint_catches_ai_tone_and_inductive_roles(self) -> None:
        bad_md = (
            "# 项目会（11.01）\n\n"
            "## 一、讨论要点\n\n"
            "### 1. 问题\n\n"
            "值得注意的是，张老师对方案进行了深入讨论。\n\n"
            "真正的难点不是预算，而是工期。具体日期待确认。\n"
        )
        blocks = md2docx.parse_markdown(bad_md)
        warnings, confirms, _ = md2docx.lint_blocks(blocks, lang="zh", mode="inductive")
        joined = "\n".join(warnings)
        self.assertIn("段首零主语评论", joined)
        self.assertIn("公文腔", joined)
        self.assertIn("归纳模式称谓残留", joined)
        self.assertIn("翻案腔", joined)
        self.assertEqual(len(confirms), 1)

    def test_lint_does_not_flag_firstly_or_sentence_length(self) -> None:
        clean_md = (
            "# 项目会（11.01）\n\n"
            "## 一、讨论要点\n\n"
            "### 1. 顺序安排\n\n"
            "首先核对合同金额，其次补齐验收单。三地汇总新增总产值，指导老师与一名博士在总部复核。\n"
        )
        blocks = md2docx.parse_markdown(clean_md)
        warnings, _, _ = md2docx.lint_blocks(blocks, lang="zh", mode="inductive")
        self.assertEqual(warnings, [])


class TestPrepTranscript(unittest.TestCase):
    def test_short_docx_cleanup_and_long_chunking(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            # 1) 短 .docx 录音原文清洗
            docx_path = tmp_dir / "short.docx"
            doc = Document()
            doc.add_paragraph("说话人1：先看第一页。")
            doc.add_paragraph("说话人2：预算 12 万含安装。")
            doc.save(str(docx_path))

            rc = prep_transcript.main([str(docx_path), "--threshold", "500"])
            self.assertEqual(rc, 0)
            clean_txt = tmp_dir / "short_clean.txt"
            self.assertTrue(clean_txt.is_file())
            self.assertIn("预算 12 万含安装", clean_txt.read_text(encoding="utf-8"))

            # 2) 超长转录切块与重叠行校验
            long_md = tmp_dir / "long.md"
            lines = [f"说话人1：第 {i:03d} 条讨论内容，涉及指标数据与时间安排。" for i in range(1, 121)]
            long_md.write_text("\n".join(lines), encoding="utf-8")

            out_dir = tmp_dir / "chunks"
            rc2 = prep_transcript.main([
                str(long_md),
                "--threshold", "500",
                "--chunk-size", "800",
                "--overlap-lines", "3",
                "--out-dir", str(out_dir),
            ])
            self.assertEqual(rc2, 0)
            manifest = out_dir / "manifest.md"
            self.assertTrue(manifest.is_file())
            chunk_files = sorted(out_dir.glob("chunk_*.txt"))
            self.assertGreaterEqual(len(chunk_files), 3)
            # 验证最后一行没有遗漏
            self.assertIn("第 120 条讨论内容", chunk_files[-1].read_text(encoding="utf-8"))

            # 3) 无换行超长单行保护（不会塞成超大单块）
            one_line = "。".join(f"第{i}句讨论核心数据与工期安排" for i in range(1, 80)) + "。"
            chunks_1l = prep_transcript.split_lines([one_line], chunk_size=500, overlap_lines=1)
            self.assertGreaterEqual(len(chunks_1l), 2)
            self.assertTrue(all(sum(len(x) for x in c[2]) <= 600 for c in chunks_1l))


if __name__ == "__main__":
    unittest.main()
