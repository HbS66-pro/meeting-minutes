#!/usr/bin/env python3
"""会议纪要 Markdown → DOCX（只依赖 python-docx，不需要 pandoc / LibreOffice）

用法:
    python md2docx.py 草稿.md                                    # 输出同名 .docx（中文排版）
    python md2docx.py 草稿.md 成稿.docx                          # 指定输出
    python md2docx.py 草稿.md --check                            # 生成后逐段校验 Word 格式
    python md2docx.py 草稿.md --check --lint --mode inductive    # 同时做只读内容自检
    python md2docx.py 草稿.md --lint-only --mode brief           # 仅做内容自检，不生成 docx
    python md2docx.py notes.md --lang en --check                 # 英文排版：TNR、不缩进、段后 6pt

Markdown 子集:
    # 标题        → 主标题（黑体三号、居中）
    ## 标题       → 一级标题（黑体三号、大纲 1 级、与下段同页）
    ### 标题      → 二级标题（黑体四号、大纲 2 级、与下段同页）
    其他非空行    → 正文段（宋体小四、首行缩进 2 字符、固定行距 28 磅）
    兼容旧稿: 整行 **…** 当标题（无序号→主标题或一级，中文序数→一级，数字编号→二级；
             已使用 # 标题或超长/带句末标点的整句加粗不误判为标题）
    行内 **…** 加粗黑色；==…== 加粗蓝色（#0000FF）

格式常量集中在下面「格式规格」一节，改样式只改那里。
"""
from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm, Pt, RGBColor

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ------------------------------- 格式规格 -------------------------------
FONT_LATIN = "Times New Roman"
LINE_SPACING_PT = 28
FIRST_LINE_CHARS = 2
EMPHASIS_BLUE = RGBColor(0, 0, 255)
TEXT_BLACK = RGBColor(0, 0, 0)

PAGE_WIDTH_MM = 210.0       # A4 宽
PAGE_HEIGHT_MM = 297.0      # A4 高
MARGIN_TB_MM = 25.4         # 上下页边距（1 英寸）
MARGIN_LR_MM = 31.8         # 左右页边距（1.25 英寸，Word 中文默认）

SPEC = {
    "title": {"cn": "黑体", "size": 16, "bold": True, "center": True, "indent": False, "outline": None, "keep_next": True},
    "h1": {"cn": "黑体", "size": 16, "bold": True, "center": False, "indent": False, "outline": 0, "keep_next": True},
    "h2": {"cn": "黑体", "size": 14, "bold": True, "center": False, "indent": False, "outline": 1, "keep_next": True},
    "body": {"cn": "宋体", "size": 12, "bold": False, "center": False, "indent": True, "outline": None, "keep_next": False},
}

EN_SPACE_AFTER_PT = 6  # --lang en 时段后间距；英文段落不首行缩进


def get_spec(kind: str, lang: str) -> dict:
    """按语言取样式：英文走 Times New Roman、不缩进、段后 6pt"""
    spec = dict(SPEC[kind])
    if lang == "en":
        spec["cn"] = FONT_LATIN
        spec["indent"] = False
    return spec


# ------------------------------- Markdown 解析 -------------------------------
HEADING_RE = re.compile(r"^(#{1,6})\s+(.*\S)\s*$")
SEPARATOR_RE = re.compile(r"^[-*_]{3,}$")
CN_ORDINAL_RE = re.compile(r"^[一二三四五六七八九十]+、")
ARABIC_ORDINAL_RE = re.compile(r"^\d+[.、]")
SENTENCE_END_CHARS = ("。", "！", "？", "!", "?")
LEGACY_HEADING_MAX_LEN = 36


def heading_kind(level: int, has_title: bool) -> str:
    """# → 主标题（只认第一个）；## → 一级；### 及更深 → 二级"""
    if level == 1:
        return "h1" if has_title else "title"
    return "h1" if level == 2 else "h2"


def parse_markdown(text: str) -> list[tuple[str, str]]:
    """→ [(kind, text)]，kind ∈ title/h1/h2/body"""
    blocks: list[tuple[str, str]] = []
    has_title = False
    uses_atx_headings = any(HEADING_RE.match(raw.strip()) for raw in text.splitlines())

    for raw in text.splitlines():
        line = raw.strip()
        if not line or SEPARATOR_RE.match(line):
            continue

        m = HEADING_RE.match(line)
        if m:
            kind = heading_kind(len(m.group(1)), has_title)
            has_title = has_title or kind == "title"
            blocks.append((kind, m.group(2)))
            continue

        if line.startswith("- ") or line.startswith("* ") or line.startswith("> "):
            line = line[2:].strip()
            if not line:
                continue

        kind = _legacy_heading_kind(
            line,
            allow_title=not has_title,
            strict_ordinal_only=uses_atx_headings,
        )
        if kind:
            has_title = has_title or kind == "title"
            blocks.append((kind, line[2:-2].strip()))
        else:
            blocks.append(("body", line))
    return blocks


def _legacy_heading_kind(
    line: str,
    allow_title: bool,
    strict_ordinal_only: bool = False,
) -> str | None:
    """整行 **…** 视为标题（兼容旧稿）；防止误伤整行加粗正文。

    规则:
    - 行内含其他 ** 或 == 标记 → 不是标题
    - 超过 36 字，或以句末标点（。！？）结尾 → 视作加粗正文段，不误判为标题
    - 若全文已使用 #/##/### 标题（strict_ordinal_only=True），则不再把无序号的整行 **…**
      误判为标题，仅放行显式中文序数/阿拉伯数字序数的极短标题
    """
    if len(line) < 5 or not (line.startswith("**") and line.endswith("**")):
        return None
    inner = line[2:-2].strip()
    if not inner or "**" in inner or "==" in inner:
        return None
    if len(inner) > LEGACY_HEADING_MAX_LEN or inner.endswith(SENTENCE_END_CHARS):
        return None
    if CN_ORDINAL_RE.match(inner):
        return "h1"
    if ARABIC_ORDINAL_RE.match(inner):
        return "h2"
    if strict_ordinal_only:
        return None
    return "title" if allow_title else "h1"


def tokenize(text: str) -> list[tuple[str, bool, bool]]:
    """行内强调 → [(片段, 加粗, 蓝色)]；自动剥离成对行内反引号 `code`；标记不成对时原样输出并告警"""
    # 成对行内反引号 `code` 直接剥离，避免把 Markdown 代码记号印进正式 Word 文档
    if text.count("`") >= 2 and text.count("`") % 2 == 0:
        text = re.sub(r"`([^`]+)`", r"\1", text)

    if text.count("**") % 2 or text.count("==") % 2:
        print(f"[warn] 强调标记不成对，按原文输出：{text[:40]}", file=sys.stderr)
        return [(text, False, False)] if text else []

    tokens: list[tuple[str, bool, bool]] = []
    buf: list[str] = []
    bold = blue = False
    i = 0
    while i < len(text):
        if text.startswith("**", i):
            if buf:
                tokens.append(("".join(buf), bold, blue))
                buf = []
            bold = not bold
            i += 2
        elif text.startswith("==", i):
            if buf:
                tokens.append(("".join(buf), bold, blue))
                buf = []
            blue = not blue
            i += 2
        else:
            buf.append(text[i])
            i += 1
    if buf:
        tokens.append(("".join(buf), bold, blue))
    return tokens


def plain_text(text: str) -> str:
    return "".join(seg for seg, _, _ in tokenize(text))


# ------------------------------- 排版 -------------------------------
def setup_page(doc: Document) -> None:
    """设置 A4 纸张与标准页边距（取代 python-docx 默认的 US Letter）"""
    for section in doc.sections:
        section.page_width = Mm(PAGE_WIDTH_MM)
        section.page_height = Mm(PAGE_HEIGHT_MM)
        section.top_margin = Mm(MARGIN_TB_MM)
        section.bottom_margin = Mm(MARGIN_TB_MM)
        section.left_margin = Mm(MARGIN_LR_MM)
        section.right_margin = Mm(MARGIN_LR_MM)


def init_styles(doc: Document, lang: str = "zh") -> None:
    normal = doc.styles["Normal"]
    normal.font.name = FONT_LATIN
    normal.font.size = Pt(SPEC["body"]["size"])
    body_cn = FONT_LATIN if lang == "en" else SPEC["body"]["cn"]
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), body_cn)
    pf = normal.paragraph_format
    pf.line_spacing = Pt(LINE_SPACING_PT)
    pf.space_before = Pt(0)
    pf.space_after = Pt(EN_SPACE_AFTER_PT if lang == "en" else 0)


def _set_outline_level(p, level: int) -> None:
    """写入 w:outlineLvl 让标题进入 Word 左侧导航窗格（ECMA-376: 位于 jc 之后）"""
    pPr = p._p.get_or_add_pPr()
    existing = pPr.find(qn("w:outlineLvl"))
    if existing is not None:
        pPr.remove(existing)
    el = OxmlElement("w:outlineLvl")
    el.set(qn("w:val"), str(level))
    pPr.append(el)


def add_paragraph(doc: Document, spec: dict, space_after_pt: float = 0) -> object:
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if spec["keep_next"]:
        pf.keep_with_next = True
    pf.line_spacing = Pt(LINE_SPACING_PT)
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after_pt)
    if spec["indent"]:
        # 用 first_line_indent 建 w:ind（保证 pPr 子元素顺序合法），再补 firstLineChars
        pf.first_line_indent = Pt(spec["size"] * FIRST_LINE_CHARS)
        p._p.pPr.find(qn("w:ind")).set(qn("w:firstLineChars"), str(FIRST_LINE_CHARS * 100))
    if spec["center"]:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if spec["outline"] is not None:
        _set_outline_level(p, spec["outline"])
    return p


def add_run(p, text: str, spec: dict, bold: bool, blue: bool) -> None:
    run = p.add_run(text)
    run.font.name = FONT_LATIN
    run.font.size = Pt(spec["size"])
    run.font.bold = spec["bold"] or bold or blue
    run.font.color.rgb = EMPHASIS_BLUE if blue else TEXT_BLACK
    run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), spec["cn"])


def build(blocks: list[tuple[str, str]], out_path: Path, lang: str = "zh") -> Path:
    doc = Document()
    setup_page(doc)
    init_styles(doc, lang)
    space_after = EN_SPACE_AFTER_PT if lang == "en" else 0
    for kind, text in blocks:
        spec = get_spec(kind, lang)
        p = add_paragraph(doc, spec, space_after)
        for seg, bold, blue in tokenize(text):
            add_run(p, seg, spec, bold, blue)

    props = doc.core_properties
    props.title = next((plain_text(t) for k, t in blocks if k == "title"), "")
    props.author = ""
    props.last_modified_by = ""
    props.comments = ""          # 清掉 python-docx 默认的 "generated by python-docx"
    props.language = "en-US" if lang == "en" else "zh-CN"
    now = datetime.now(timezone.utc).replace(microsecond=0)
    props.created = now
    props.modified = now
    props.revision = 1
    doc.save(str(out_path))
    return out_path


# ------------------------------- 格式自检 -------------------------------
def verify(out_path: Path, blocks: list[tuple[str, str]], lang: str = "zh") -> list[str]:
    doc = Document(str(out_path))
    paras = doc.paragraphs
    problems: list[str] = []
    space_after = EN_SPACE_AFTER_PT if lang == "en" else 0

    for s_idx, sec in enumerate(doc.sections, 1):
        w_mm = sec.page_width.mm if sec.page_width else 0.0
        h_mm = sec.page_height.mm if sec.page_height else 0.0
        if abs(w_mm - PAGE_WIDTH_MM) > 0.5 or abs(h_mm - PAGE_HEIGHT_MM) > 0.5:
            problems.append(f"第 {s_idx} 节纸张不是 A4（实际 {w_mm:.1f}×{h_mm:.1f}mm）")
        tb_ok = (
            sec.top_margin is not None and abs(sec.top_margin.mm - MARGIN_TB_MM) <= 0.5
            and sec.bottom_margin is not None and abs(sec.bottom_margin.mm - MARGIN_TB_MM) <= 0.5
        )
        lr_ok = (
            sec.left_margin is not None and abs(sec.left_margin.mm - MARGIN_LR_MM) <= 0.5
            and sec.right_margin is not None and abs(sec.right_margin.mm - MARGIN_LR_MM) <= 0.5
        )
        if not (tb_ok and lr_ok):
            problems.append(f"第 {s_idx} 节页边距不符合规范（应为上下 {MARGIN_TB_MM}mm / 左右 {MARGIN_LR_MM}mm）")

    if len(paras) != len(blocks):
        problems.append(f"段落数应为 {len(blocks)}，实际 {len(paras)}")

    for idx, ((kind, text), p) in enumerate(zip(blocks, paras)):
        spec = get_spec(kind, lang)
        pf = p.paragraph_format
        tag = f"第 {idx + 1} 段（{kind}）«{plain_text(text)[:16]}»"

        if p.text != plain_text(text):
            problems.append(f"{tag} 文字不符：{p.text[:24]!r}")
        if pf.line_spacing is None or abs(pf.line_spacing.pt - LINE_SPACING_PT) > 0.01:
            problems.append(f"{tag} 行距不是固定 {LINE_SPACING_PT} 磅")
        elif pf.line_spacing_rule != WD_LINE_SPACING.EXACTLY:
            problems.append(f"{tag} 行距规则不是「固定值」")
        if pf.space_before is None or pf.space_before.pt != 0 or pf.space_after is None or abs(pf.space_after.pt - space_after) > 0.01:
            problems.append(f"{tag} 段前/段后不符（应为 0 / {space_after}pt）")

        expect_align = WD_ALIGN_PARAGRAPH.CENTER if spec["center"] else None
        if p.alignment != expect_align:
            problems.append(f"{tag} 对齐方式不符：{p.alignment}")

        ind = p._p.pPr.find(qn("w:ind")) if p._p.pPr is not None else None
        chars = ind.get(qn("w:firstLineChars")) if ind is not None else None
        if spec["indent"] and chars != str(FIRST_LINE_CHARS * 100):
            problems.append(f"{tag} 首行缩进应为 {FIRST_LINE_CHARS} 字符，实际 {chars}")
        if not spec["indent"] and chars:
            problems.append(f"{tag} 标题不应有首行缩进")

        ol = p._p.pPr.find(qn("w:outlineLvl")) if p._p.pPr is not None else None
        ol_val = ol.get(qn("w:val")) if ol is not None else None
        if spec["outline"] is not None:
            if ol_val != str(spec["outline"]):
                problems.append(f"{tag} 大纲级别应为 {spec['outline']}，实际 {ol_val}")
            if not pf.keep_with_next:
                problems.append(f"{tag} 标题未开启「与下段同页」")
        elif ol_val is not None:
            problems.append(f"{tag} 非标题段落不应设置大纲级别（实际 {ol_val}）")

        expected = tokenize(text)
        if len(p.runs) != len(expected):
            problems.append(f"{tag} 文字分段数不符（应有 {len(expected)} 个 run）")
            continue
        for run, (_, bold, blue) in zip(p.runs, expected):
            if run.font.name != FONT_LATIN:
                problems.append(f"{tag} 西文字体应为 {FONT_LATIN}，实际 {run.font.name}")
            rfonts = run._element.rPr.rFonts if run._element.rPr is not None else None
            cn = rfonts.get(qn("w:eastAsia")) if rfonts is not None else None
            if cn != spec["cn"]:
                problems.append(f"{tag} 中文字体应为 {spec['cn']}，实际 {cn}")
            if run.font.size is None or abs(run.font.size.pt - spec["size"]) > 0.01:
                problems.append(f"{tag} 字号应为 {spec['size']}pt")
            want_bold = bool(spec["bold"] or bold or blue)
            if bool(run.font.bold) != want_bold:
                problems.append(f"{tag} 加粗状态不符")
            want_color = EMPHASIS_BLUE if blue else TEXT_BLACK
            if run.font.color is None or run.font.color.rgb != want_color:
                problems.append(f"{tag} 字色不符")
    return problems


# ------------------------------- 只读内容自检（--lint） -------------------------------
# 遵循保守护栏：只检查可定位的机械红线与实测高危 AI 腔，绝不测句长/段长方差，
# 绝不误伤正文里的“首先/其次”，绝不自动改字。

ACTION_LABEL_RE = re.compile(r"^\*\*[^*]{1,48}[：:]\*\*")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")

OFFICIALESE_RULES: list[tuple[str, re.Pattern[str]]] = [
    ("公文腔/名词化", re.compile(r"进行了[^，。；]{1,10}|开展了[^，。；]{1,10}|完成了对[^，。；]{1,10}|实现了[^，。；]{0,6}提升")),
    ("公文腔套话", re.compile(r"系统梳理了|深入讨论|一致认为|高度重视|狠抓落实|进一步优化|进一步完善|阶段性成果|有待提升|形成闭环|打通最后一公里")),
]

AI_TONE_RULES_ZH: list[tuple[str, re.Pattern[str]]] = [
    ("翻案腔", re.compile(r"不是[^，。；]{1,18}[，,]而是|并非[^，。；]{1,18}[，,]而是|不在于[^，。；]{1,18}[，,]而在于|与其说[^，。；]{1,18}[，,]不如说|看似[^，。；]{1,16}[，,]实则|说到底[，,]|答案恰恰相反")),
    ("段首零主语评论/禁用起手式", re.compile(r"^(?:值得注意的是|需要指出的是|可以看出|不难看出|关键在于|更重要的是|听起来|看起来|说白了|说穿了|先说结论)[，,:：]?")),
    ("空转提示语/收束壳", re.compile(r"(?:一句话总结|核心是|原因如下|具体体现在以下几个方面|具体如下)[：:]|综上所述|总而言之|在此基础上[，,]")),
    ("典型翻译腔", re.compile(r"(?:^|[，。；])当[^，。；]{4,24}时[，,]|(?:^|[，。；])(?:对于|对)[^，。；]{2,14}(?:来说|而言)[，,]|(?:^|[，。；])就[^，。；]{2,14}而言[，,]|^(?:然而|此外|与此同时|换言之)[，,]|(?:^|[。；])(?:这意味着|这表明|这说明|换句话说)[，,]?")),
]

AI_TONE_RULES_EN: list[tuple[str, re.Pattern[str]]] = [
    ("AI filler transition", re.compile(r"\b(?:Furthermore|Moreover|In conclusion|It is worth noting that|It should be noted that|Delve into|Leverage|Holistic)\b", re.IGNORECASE)),
]

# 归纳模式称谓残留检查（仅查正文，跳过主标题里允许的外部专家标注）
# 使用常见姓氏收紧匹配，避免误报“指导老师”“三地汇总”“新增总产值”“一名博士”等普通词语
COMMON_SURNAMES = (
    "王李张刘陈杨黄赵周吴徐孙马朱胡郭何高林罗郑梁谢宋唐许韩冯邓曹"
    "彭曾肖田董袁潘于蒋蔡余杜叶程苏魏吕丁任沈姚卢姜崔钟谭陆汪范金"
    "石廖贾夏韦付方白邹孟熊秦邱江尹薛闫段雷侯龙史陶黎贺顾毛郝龚邵"
    "万钱严覃武戴莫孔向汤常康易乔赖文温鲍施牛樊葛邢安齐伍庞颜倪庄"
)
INDUCTIVE_ROLE_RE = re.compile(
    rf"(?:[{COMMON_SURNAMES}](?:老师|师兄|师姐|教授|院长|主任|书记|博士|学长|学姐))"
    rf"|(?:[{COMMON_SURNAMES}]总(?![理部产计结量额数体共和汇]))"
    r"|(?:(?:^|[，。；：\s])老师(?:指出|认为|建议|提出|质疑|要求|强调|问|说|回复|补充))"
    r"|(?:说话人\s*\d+|发言人\s*\d+)"
)

CONFIRM_RE = re.compile(r"待确认|待定|待核实?|待查|未定|暂定|to confirm|TBD", re.IGNORECASE)
BRIEF_TODO_OWNER_RE = re.compile(r"(?:——|--|—)[^（(\n]+[（(][^）)\n]+[）)]")


def lint_blocks(
    blocks: list[tuple[str, str]],
    lang: str = "zh",
    mode: str = "inductive",
) -> tuple[list[str], list[str], dict[str, int]]:
    """只读内容自检 → (告警列表, 待确认项清单, 统计信息)"""
    warnings: list[str] = []
    confirm_items: list[str] = []

    body_blocks = [(i, k, t) for i, (k, t) in enumerate(blocks, 1) if k == "body"]
    bold_spans = 0
    blue_spans = 0
    dash_count = 0
    total_chars = 0
    in_todo_section = False
    brief_item_count = 0

    for idx, (kind, raw_text) in enumerate(blocks, 1):
        clean = plain_text(raw_text)
        tag = f"第 {idx} 段（{kind}）«{clean[:18]}»"

        if kind in ("h1", "h2"):
            in_todo_section = any(k in clean for k in ("后续工作", "待办", "Next steps", "Action items"))
            continue
        if kind == "title":
            continue

        # 统计字数（中文计汉字+西文词，英文计词）
        if lang == "zh":
            total_chars += len(CJK_CHAR_RE.findall(clean))
        else:
            total_chars += len(clean.split())

        # 统计加粗数量（排除后续工作段首的 **事项：** 标签）
        text_for_bold = ACTION_LABEL_RE.sub("", raw_text) if in_todo_section else raw_text
        for seg, is_bold, is_blue in tokenize(text_for_bold):
            if seg.strip():
                if is_blue:
                    blue_spans += 1
                elif is_bold:
                    bold_spans += 1

        # 破折号计数（排除总结模式待办里的 ——责任人）
        if lang == "zh" and not (mode == "brief" and in_todo_section):
            dash_count += clean.count("——")

        # 规则检查
        rules = (OFFICIALESE_RULES + AI_TONE_RULES_ZH) if lang == "zh" else AI_TONE_RULES_EN
        for rule_name, rx in rules:
            m = rx.search(clean)
            if m:
                warnings.append(f"{tag} [{rule_name}] 命中：{m.group(0)!r}")

        # 归纳模式零人名/称谓检查
        if mode == "inductive" and lang == "zh":
            m_role = INDUCTIVE_ROLE_RE.search(clean)
            if m_role:
                warnings.append(f"{tag} [归纳模式称谓残留] 命中：{m_role.group(0)!r}")

        # 总结模式检查
        if mode == "brief":
            if ARABIC_ORDINAL_RE.match(clean):
                brief_item_count += 1
            if in_todo_section and lang == "zh" and not BRIEF_TODO_OWNER_RE.search(clean):
                warnings.append(f"{tag} [总结待办缺项] 建议补全「动作——责任人（时间）」格式")

        # 收集待确认项（非告警，供人工核销）
        if CONFIRM_RE.search(clean):
            confirm_items.append(f"第 {idx} 段：{clean[:60]}{'…' if len(clean) > 60 else ''}")

    total_emphasis = bold_spans + blue_spans
    if total_emphasis > 10:
        warnings.append(
            f"[加粗过密] 正文强调共 {total_emphasis} 处（黑粗 {bold_spans} + 蓝粗 {blue_spans}），超过 10 处上限，建议做取舍"
        )

    if lang == "zh" and total_chars >= 400:
        dash_per_k = dash_count * 1000 / total_chars
        if dash_per_k > 2.5:
            warnings.append(
                f"[破折号偏密] 正文「——」共 {dash_count} 次（{dash_per_k:.1f}/千字 > 2.5），请检查是否有戏剧停顿"
            )

    if mode == "brief":
        if lang == "zh" and total_chars > 400:
            warnings.append(f"[总结模式超长] 正文约 {total_chars} 汉字，超过 400 字上限")
        elif lang == "en" and total_chars > 400:
            warnings.append(f"[brief too long] Body has {total_chars} words (> 400 limit)")
        if brief_item_count and not (5 <= brief_item_count <= 15):
            warnings.append(f"[总结条数] 当前编号条数为 {brief_item_count}（推荐 5–15 条）")

    stats = {
        "paragraphs": len(blocks),
        "body_paragraphs": len(body_blocks),
        "chars_or_words": total_chars,
        "bold_spans": bold_spans,
        "blue_spans": blue_spans,
        "confirm_count": len(confirm_items),
    }
    return warnings, confirm_items, stats


# ------------------------------- CLI -------------------------------
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="会议纪要 Markdown → DOCX（含格式自检与只读内容自检）")
    ap.add_argument("input", type=Path, help="Markdown 草稿")
    ap.add_argument("output", type=Path, nargs="?", help="输出 docx（默认同名）")
    ap.add_argument("--check", action="store_true", help="生成后逐段校验 Word 格式（含 A4、页边距、大纲级别）")
    ap.add_argument("--lint", action="store_true", help="运行只读内容自检（公文腔、实测 AI 腔、加粗密度、归纳模式称谓、待确认项）")
    ap.add_argument("--lint-only", action="store_true", help="只做内容自检，不生成 docx")
    ap.add_argument("--strict-lint", action="store_true", help="内容自检有告警时以非零退出码结束")
    ap.add_argument("--mode", choices=["inductive", "narrative", "brief"], default="inductive",
                    help="纪要模式（影响 --lint 规则，默认 inductive）")
    ap.add_argument("--lang", choices=["zh", "en"], default="zh",
                    help="排版语言：zh=宋体/黑体、首行缩进 2 字符；en=Times New Roman、不缩进、段后 6pt")
    args = ap.parse_args(argv)

    if not args.input.is_file():
        print(f"[error] 找不到输入文件：{args.input}", file=sys.stderr)
        return 2

    try:
        text = args.input.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        print("[error] 草稿不是 UTF-8 编码，请另存为 UTF-8 再试", file=sys.stderr)
        return 2

    blocks = parse_markdown(text)
    if not blocks:
        print("[error] 草稿是空的", file=sys.stderr)
        return 2
    if not any(kind == "title" for kind, _ in blocks):
        print("[warn] 没有主标题，首行建议写「# 会议主题（日期）」", file=sys.stderr)

    exit_code = 0

    if not args.lint_only:
        out = args.output or args.input.with_suffix(".docx")
        if out.suffix.lower() != ".docx":
            out = out.with_suffix(".docx")
        out.parent.mkdir(parents=True, exist_ok=True)
        build(blocks, out, args.lang)
        print(f"已生成: {out}（{len(blocks)} 段，A4，{args.lang}）")

        if args.check:
            problems = verify(out, blocks, args.lang)
            if problems:
                print(f"格式自检未通过，{len(problems)} 处问题：", file=sys.stderr)
                for item in problems:
                    print(f"  - {item}", file=sys.stderr)
                return 1
            print(f"格式自检通过：{len(blocks)} 段（A4 / 大纲级别 / 字体行距全部达标）")

    if args.lint or args.lint_only or args.strict_lint:
        warnings, confirm_items, stats = lint_blocks(blocks, args.lang, args.mode)
        unit = "汉字" if args.lang == "zh" else "words"
        print(
            f"\n[内容自检 | mode={args.mode} | {stats['chars_or_words']} {unit} | "
            f"强调 {stats['bold_spans']} 黑 + {stats['blue_spans']} 蓝 | 待确认 {stats['confirm_count']} 处]"
        )
        if warnings:
            print(f"发现 {len(warnings)} 条建议核查项（只读提示，不自动改字）：")
            for w in warnings:
                print(f"  - {w}")
            if args.strict_lint:
                exit_code = 1
        else:
            print("内容自检通过：未命中公文腔、实测高危 AI 腔或模式红线。")
        if confirm_items:
            print(f"待人工核销项（{len(confirm_items)} 处）：")
            for c in confirm_items:
                print(f"  ? {c}")

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
