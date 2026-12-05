# 中文真实长会示例：W3C Web 中文兴趣组小程序标准化研讨会（2019-05-11）

本目录展示同一份 **公开授权中文真实长会现场记录（约 1.5 万字符 / 10,436 汉字，13 个议题）** 经 `prep_transcript.py`（自动切 2 块）与 `md2docx.py --check --strict-lint` 跑出的三种模式完整产物。

## 来源与授权声明

- **会议名称**：W3C Web 中文兴趣组「下一代移动 Web 应用（小程序/快应用）标准化研讨会」（2019 年 5 月 11 日，北京）
- **官方公开归档**：https://www.w3.org/2019/05/11-chinese-web-minutes.html
- **来源仓库**：https://github.com/w3c/chinese-ig/blob/main/meetings/2019-05-11.md
- **开源许可**：[W3C Software and Document License](https://www.w3.org/Consortium/Legal/copyright-software)。本目录的派生纪要仅用于展示 `meeting-minutes` 的三模式整理与排版效果，不代表 W3C 或任何参会机构的官方立场。

## 三模式产物

| 模式 | Markdown（已入库） | 本地生成 A4 Word 命令 |
|---|---|---|
| 叙事 `narrative` | [narrative.md](narrative.md) | `python scripts/md2docx.py examples/w3c-chinese-ig-2019-05-11/narrative.md out_narrative.docx --check --strict-lint --mode narrative` |
| 归纳 `inductive`（默认） | [inductive.md](inductive.md) | `python scripts/md2docx.py examples/w3c-chinese-ig-2019-05-11/inductive.md out_inductive.docx --check --strict-lint --mode inductive` |
| 总结 `brief` | [brief.md](brief.md) | `python scripts/md2docx.py examples/w3c-chinese-ig-2019-05-11/brief.md out_brief.docx --check --strict-lint --mode brief` |

*(生成的 `.docx` 默认被 `.gitignore` 忽略，运行上方命令即可在本地一键复现完全一致的 A4 排版文档。)*
