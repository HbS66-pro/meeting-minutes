# meeting-minutes

把 1–3 小时的会议转录整理成正式会议纪要的 Agent Skill，中英文会议都支持，附带一个独立的 Markdown 转 Word 排版脚本。

English: [README.md](README.md)

这个 skill 是在**中国国际大学生创新大赛**的备赛过程中诞生的，那阵子几乎天天开逐页打磨会、专家指导会和赶截止前的修改会，靠人工听录音理清单太费时间。后来拿去跑实验室组会、项目评审和客户沟通，套路同样顺手，就整理成了通用技能。

项目按标准 `SKILL.md` 约定编写，支持 Agent Skills 的工具都能直接加载；里面的 `scripts/md2docx.py` 也可以单独拿来把 Markdown 转成排版规范的 `.docx`。

## 三种输出模式

同一份会议转录，根据给谁看，可以按三种详细程度输出：

| 模式 | 适用场景 | 保留内容 | 常见篇幅 |
|---|---|---|---|
| 叙事 `narrative` | 内部存档、组内交接、事后复盘 | 谁提了什么、谁追问、最后怎么定下来的 | 原转录的 10–20% |
| 归纳 `inductive`（默认） | 送审、评审反馈、修改清单 | 问题、结论和改法，去掉人名 | 原转录的 8–15% |
| 总结 `brief` | 群内转发、个人待办 | 编号结论和待办事项，不留过程 | ≤400 字，5–15 条 |

### 效果对比

以 [`examples/demo.md`](examples/demo.md) 里的一小段虚构转录为例：

```text
说话人1：先过采购清单，超净台两台，预算 12 万。
说话人2：12 万含安装吗？
说话人1：不含，安装另算，大概 8 千。
说话人3：那不如买一台大的，两台小的占地方。
说话人1：大的交期 10 周，赶不上 11 月验收。
说话人2：交期优先，两台小的就两台小的，安装费写进预算。
说话人3：行，房间我来腾。
```

**归纳模式**会隐去人名，按议题整理成「现状、结论、做法」：

> **1. 预算必须写明含安装**
> 现清单 12 万不含安装，安装另需约 8 千，预算存在缺口。清单按「含安装」重报，安装费单列，避免执行时再补。
>
> **2. 维持两台小超净台**
> 改买一台大台可省空间，但交期 10 周，赶不上 11 月验收。**按交期优先，仍采购两台小台**，房间由使用方腾空。

**总结模式**直接压成重点和待办：

> **重点**
> 1. 采购预算改为含安装，总额约 12.8 万。
> 2. 仍买两台小超净台，大台交期赶不上 11 月验收。
>
> **待办**
> 1. 重报采购清单——采购（11.5）
> 2. 腾空房间——使用方（本周）

短虚构示例见 [`examples/demo.md`](examples/demo.md)；另有两套基于公开授权真实长会（均遵循 W3C Software and Document License）的三模式完整实例：

- **中文真实长会**：[`examples/w3c-chinese-ig-2019-05-11/`](examples/w3c-chinese-ig-2019-05-11/) — W3C Web 中文兴趣组小程序与快应用标准化研讨会（约 1.5 万字符、13 个议题）
- **英文真实长会**：[`examples/w3c-ccg-2025-04-01/`](examples/w3c-ccg-2025-04-01/) — W3C CCG 例会 *Identity in AT Protocol*（约 66 KB、切 7 块处理）

## 先读项目材料 + 长会防遗忘

开始整理前，skill 会先去工作区里找和这次会议相关的材料，比如上一次纪要、PPT、申报书、术语表或进度记录。摸清项目背景和上次定过的事，写出来的纪要才不容易把专业叫法写歪，也能接上上下文；如果工作区里找不到，它会先问目录在哪，不会硬猜。

遇到 1–3 小时的超长会议（转录超过 1.5 万字），先跑 `scripts/prep_transcript.py` 自动清洗 `.docx`/`.srt`/`.md`/`.txt` 并切成约 1 万字一块（带 5 行重叠上下文）和 `manifest.md` 覆盖清单，逐块写“议题账本”再合并成稿，并专门回查后 1/3 场覆盖、关键数字与待确认项，防止长会虎头蛇尾。

输出语言跟着会议本身走：中文转录出中文纪要，英文转录走 `references/en.md` 出英文纪要。

## 安装

克隆后复制到你的 agent 技能目录即可（比如 `~/.claude/skills/` 或 `~/.dsh/skills/`）：

```bash
git clone https://github.com/HbS66-pro/meeting-minutes.git
cp -r meeting-minutes ~/.dsh/skills/meeting-minutes
```

## 用法

在对话里直接吩咐：

> 转录在 `会议转录.md`，按归纳模式出纪要，存到当前目录。

平时说自然语言就行：提「要留过程 / 谁说了什么」走叙事模式；说「只要重点 / 列个待办」走总结模式；不特别指定时默认走归纳模式。

英文会议同理：

> Transcript is in `meeting.md`. Inductive minutes, please.

### 单独生成排版 docx

如果只想要 Word 排版脚本，不走 agent：

```bash
python -m pip install "python-docx>=1.0"
python scripts/md2docx.py 草稿.md 成稿.docx --check --lint --mode inductive  # 中文排版 + 内容自检
python scripts/md2docx.py 草稿.md --lint-only --mode brief                   # 只跑内容自检
python scripts/md2docx.py notes.md out.docx --lang en --check                # 英文排版
python scripts/prep_transcript.py 录音原文.docx                               # 超长转录清洗与切块
```

- `--check` 会重新打开生成的 docx，逐项核对 A4 纸张、页边距、Word 导航窗格大纲级别（`w:outlineLvl`）、字体、字号、固定行距、首行缩进、段距和强调色，有一处不符就以非零状态码退出。
- `--lint` 是只读内容自检（不自动改字、不打分、不测已被否证的句长方差），可定位公文腔、实测高危 AI 腔、加粗超 10 处、归纳模式称谓残留、总结模式超长，并汇总全部“待确认”项供人工核销。

## 默认排版规格

- **页面与导航**：A4（210 × 297 mm），上下边距 25.4 mm、左右 31.8 mm；一/二级标题写入 `w:outlineLvl` 与“与下段同页”，Word 打开即可用左侧导航窗格跳转。
- **中文（`--lang zh`，默认）**：正文宋体 12pt、西文 Times New Roman、固定行距 28 磅、首行缩进 2 字符；主标题和一级标题黑体 16pt 加粗，二级标题黑体 14pt 加粗。
- **英文（`--lang en`）**：全篇 Times New Roman、无首行缩进、段后 6pt，行距和字号与中文版一致。
- **两级强调**：`**重点**` 渲染为黑色加粗，`==更重点==` 渲染为蓝色加粗（`#0000FF`），只在影响后续决策的条款上使用。

## 如果手里只有录音

本 skill 从文字稿开始，自己不做语音识别。手里只有音视频文件时，[`references/transcription.md`](references/transcription.md) 整理了四条转写路线和选型参考：云端转写（如夸克「录音纪要」，带说话人区分）、本地 Whisper / faster-whisper、手机转写后导出 Markdown，以及桌面自动化兜底，里面也附了可直接跑的 `yt-dlp` / `ffmpeg` 提取命令。

简单选型：多人会议需要区分说话人时优先用云端；涉及保密内容时用本地 `faster-whisper`，再手动标一下发言人。

## 仓库结构

```text
meeting-minutes/
├── SKILL.md                     # 模式定义、写作规则与长会防遗忘工作流
├── references/
│   ├── modes.md                 # 三模式判据、正反例、逐页打磨与模式间改写
│   ├── writing.md               # 实测去 AI 腔白名单、禁令刹车层、公文腔与人事分寸
│   ├── transcription.md         # 音频转文字的四条路线与命令备查
│   ├── docx-format.md           # A4/大纲格式规范、支持语法、`--check` 与 `--lint`
│   └── en.md                    # 英文会议完整操作指南
├── scripts/
│   ├── prep_transcript.py       # 转录体量体检、.docx/.srt 清洗与超长会议切块
│   └── md2docx.py               # Markdown 转 A4 docx、格式校验与只读内容自检
├── tests/test_scripts.py        # 脚本自动化测试
└── examples/
    ├── demo.md                  # 短虚构转录的三种模式示例
    ├── w3c-chinese-ig-2019-05-11/ # 真实中文公开授权长会三模式完整实例
    └── w3c-ccg-2025-04-01/      # 真实英文公开授权长会三模式完整实例
```

## 注意事项

- 不包含语音识别、会议软件接入或日程提醒功能。
- 发出去之前，人名、金额、日期和关键数字还是要人工核一遍。
- 写作规则要求只写会上真实讨论过的内容，不替项目编造评价或成绩。

## 许可

MIT 协议。`examples/demo.md` 中的人名、单位、项目名称和数字均为虚构；`examples/w3c-*/` 下的两套真实长会示例改编自 W3C 公开归档记录，遵循 W3C Software and Document License（署名与出处见各自目录的 README）。
