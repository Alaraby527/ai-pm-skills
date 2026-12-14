#!/usr/bin/env python3
"""面卡（mianka）Skill 的确定性工具：初始化、抽题、校验、题库聚合与统计。

只依赖 Python 标准库。所有写入用临时文件 + 原子替换。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import signal
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

DIMENSIONS = [
    "专业硬实力",
    "通用软实力",
    "行业业务认知",
    "自我认知与动机",
    "应变抗压",
    "岗位匹配",
]
RATINGS = ["答倒", "有瑕疵", "答好", "待补"]
FOLLOWUP_KINDS = ["没讲清", "真感兴趣", "质疑真假"]
MISS_REASONS = ["基础没准备好", "没接住深挖", "现场讲乱"]
DEFAULT_SUBDIR = "80-复盘/面卡"
CONFIG_ENV = "MIANKA_CONFIG"
DEFAULT_CONFIG = Path.home() / ".mianka" / "config.json"


# ---------------------------------------------------------------- 基础工具

def now_local() -> datetime:
    return datetime.now().astimezone()


def now_iso() -> str:
    return now_local().isoformat(timespec="seconds")


def read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def atomic_write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def load_json(path: Path, default):
    if not path.exists():
        return default
    try:
        return json.loads(read_text(path))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"JSON 解析失败：{path}：{exc}")


def save_json(path: Path, data) -> None:
    atomic_write(path, json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def config_path(args) -> Path:
    if getattr(args, "config", None):
        return Path(args.config).expanduser().resolve()
    env = os.environ.get(CONFIG_ENV)
    if env:
        return Path(env).expanduser().resolve()
    return DEFAULT_CONFIG


def load_config(args, required=True) -> dict:
    path = config_path(args)
    if not path.exists():
        if required:
            raise SystemExit(
                f"未找到配置：{path}\n先运行：python3 scripts/mianka.py init --vault <Obsidian 库路径>"
            )
        return {}
    cfg = load_json(path, {})
    if "workspace" not in cfg:
        raise SystemExit(f"配置缺少 workspace：{path}")
    return cfg


def workspace_from_config(cfg: dict) -> Path:
    return Path(cfg["workspace"]).expanduser().resolve()


def clean_cell(text: str) -> str:
    return text.strip().strip("|").strip()


def one_line(text: str, limit: int = 120) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


# ---------------------------------------------------------------- Markdown 解析

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.S)


def parse_frontmatter(text: str):
    match = FRONTMATTER_RE.match(text)
    if not match:
        return {}, text
    raw = match.group(1)
    data = {}
    for line in raw.splitlines():
        line = line.rstrip()
        if not line or line.lstrip().startswith("#") or ":" not in line:
            continue
        key, value = line.split(":", 1)
        key, value = key.strip(), value.strip()
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            items = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
            data[key] = items
        else:
            data[key] = value.strip("'\"")
    body = text[match.end():]
    return data, body


def section_map(body: str) -> dict:
    sections = {}
    current = None
    lines = []
    for line in body.splitlines():
        m = re.match(r"^##\s*([①-⑩])\s*(.*)$", line)
        if m:
            if current:
                sections[current] = "\n".join(lines).strip()
            current = m.group(1)
            lines = []
        elif current:
            lines.append(line)
    if current:
        sections[current] = "\n".join(lines).strip()
    return sections


QUESTION_RE = re.compile(r"^###\s+(Q\d+)\s*[｜|]\s*(.*)$", re.M)


def split_questions(body: str):
    matches = list(QUESTION_RE.finditer(body))
    out = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        block = body[start:end]
        cut = re.search(r"^##\s*[①-⑩]", block, re.M)
        if cut:
            block = block[: cut.start()]
        out.append({"qnum": m.group(1), "title": m.group(2).strip(), "block": block})
    return out


FIELD_RE = re.compile(r"^-\s*([^：:\n]+)[：:]\s*(.*)$")


def question_fields(block: str) -> dict:
    fields = {}
    for line in block.splitlines():
        m = FIELD_RE.match(line.strip())
        if m:
            key = m.group(1).strip()
            if key not in fields:
                fields[key] = m.group(2).strip()
    return fields


def block_after(block: str, label: str) -> str:
    idx = block.find(label)
    if idx < 0:
        return ""
    rest = block[idx + len(label):]
    rest = re.sub(r"^[^\n]*\n?", "", rest, count=1)
    stop = re.search(r"^(?:\*\*|###|##\s)", rest, re.M)
    if stop:
        rest = rest[: stop.start()]
    lines = []
    for line in rest.splitlines():
        line = line.rstrip()
        if line.lstrip().startswith(">"):
            line = line.lstrip()[1:].lstrip()
        lines.append(line)
    return "\n".join(lines).strip()


def parse_rating(value: str) -> str:
    for r in RATINGS:
        if value.startswith(r):
            return r
    return ""


def parse_bool_cn(value: str) -> bool:
    return value.strip().startswith("是")


def find_option(value: str, options) -> str:
    for opt in options:
        if opt in value:
            return opt
    return ""


def question_data(q: dict) -> dict:
    fields = question_fields(q["block"])
    return {
        "qnum": q["qnum"],
        "title": q["title"],
        "question": fields.get("问题") or q["title"],
        "dimension": find_option(fields.get("维度", ""), DIMENSIONS),
        "sub_dimension": find_option(fields.get("副维度", ""), DIMENSIONS),
        "topic": fields.get("考察点", "").strip(),
        "rating": parse_rating(fields.get("评级", "")),
        "blind": parse_bool_cn(fields.get("盲区", "否")),
        "self_rating": fields.get("自评", "").strip(),
        "followup_kind": find_option(fields.get("追问类型", ""), FOLLOWUP_KINDS),
        "miss_reason": find_option(fields.get("错因", ""), MISS_REASONS),
        "hook": fields.get("钩子", "").strip(),
        "my_answer": block_after(q["block"], "**我的回答"),
        "reference_answer": block_after(q["block"], "**参考回答"),
        "optimized_answer": block_after(q["block"], "**优化回答"),
        "blind_evidence": block_after(q["block"], "**盲区证据"),
        "prep_card": block_after(q["block"], "**备战卡"),
        "fields": fields,
    }


def parse_card(path: Path) -> dict:
    text = read_text(path)
    fm, body = parse_frontmatter(text)
    return {
        "path": path,
        "text": text,
        "frontmatter": fm,
        "body": body,
        "sections": section_map(body),
        "questions": [question_data(q) for q in split_questions(body)],
    }


def table_rows(section: str):
    rows = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [clean_cell(c) for c in line.strip("|").split("|")]
        if not cells:
            continue
        if all(re.fullmatch(r":?-{2,}:?", c) for c in cells):
            continue
        if cells[0] in ("优先级", "#", "类型", "题", "公司", "考察点"):
            continue
        rows.append(cells)
    return rows


# ---------------------------------------------------------------- 初始化

SEED_OVERVIEW = """# 沉淀库总览

> 还没有复盘记录。跑完第一场面试后，这里会自动生成六维统计。

| 维度 | 题目数 | 答倒数 | 盲区数 | 薄弱信号 | 需复习 |
|---|---|---|---|---|---|
| 专业硬实力 | 0 | 0 | 0 |  | 0 |
| 通用软实力 | 0 | 0 | 0 |  | 0 |
| 行业业务认知 | 0 | 0 | 0 |  | 0 |
| 自我认知与动机 | 0 | 0 | 0 |  | 0 |
| 应变抗压 | 0 | 0 | 0 |  | 0 |
| 岗位匹配 | 0 | 0 | 0 |  | 0 |

## 高频题 Top 5

（暂无）

## 待验证信号

（暂无——同一追问类型/跨题信号至少出现 2 场才升级）
"""

SEED_DIM = """# {dim}

> 0 题 · 答倒 0 · 盲区 0

## 题目索引

| ID | 问题 | 考察点 | 最近评级 | 盲区 | 出现次数 | 最近来源 | 状态 |
|---|---|---|---|---|---|---|---|

## 题目明细

（暂无）
"""

SEED_INSIGHT = """# 共性短板

> 至少完成 2 场完整复盘后，再手动触发跨场分析。

## 用户否决记录

- （暂无）
"""


def cmd_init(args) -> int:
    if args.vault:
        vault = Path(args.vault).expanduser().resolve()
        if not vault.exists():
            print(f"库路径不存在：{vault}")
            return 2
        workspace = vault / args.subdir
        vault_root = str(vault)
    elif args.standalone:
        vault = None
        workspace = Path.home() / "Documents" / "面卡"
        vault_root = ""
    else:
        print("需要 --vault <Obsidian 库路径>，或用 --standalone 建在 ~/Documents/面卡")
        return 2
    cfg_path = config_path(args)
    if cfg_path.exists() and not getattr(args, "force", False):
        old = load_json(cfg_path, {})
        if old.get("workspace") and Path(old["workspace"]).expanduser().resolve() != workspace.resolve():
            print(f"配置已存在，且指向另一个工作区：{old['workspace']}")
            print(f"如需切换，请加 --force（当前目标：{workspace}）")
            return 2

    for sub in ["面试卡片", "沉淀库", "data/versions"]:
        (workspace / sub).mkdir(parents=True, exist_ok=True)

    bank_path = workspace / "data" / "bank.json"
    if not bank_path.exists():
        save_json(bank_path, {"version": 1, "next_id": 1, "cards": [], "questions": []})

    overview = workspace / "沉淀库" / "00-总览.md"
    if not overview.exists():
        atomic_write(overview, SEED_OVERVIEW)
    for dim in DIMENSIONS:
        path = workspace / "沉淀库" / f"{dim}.md"
        if not path.exists():
            atomic_write(path, SEED_DIM.format(dim=dim))
    insight = workspace / "共性短板.md"
    if not insight.exists():
        atomic_write(insight, SEED_INSIGHT)
    inbox = workspace / "data" / "inbox.md"
    if not inbox.exists():
        atomic_write(inbox, "# 待复盘池\n\n")

    cfg = {
        "workspace": str(workspace),
        "vault_root": vault_root,
        "experience_dirs": [
            "20-素材库/工作经历",
            "20-素材库/项目经历",
            "20-素材库/技能栈",
        ],
        "profile_dirs": ["10-个人信息"],
        "created_at": now_iso(),
    }
    save_json(config_path(args), cfg)

    print(f"✅ 初始化完成\n工作区：{workspace}\n配置：{config_path(args)}")
    if vault_root:
        print("经历库将读取：" + "、".join(f"{vault_root}/{d}" for d in cfg["experience_dirs"]))
    return 0


# ---------------------------------------------------------------- 上下文

def experience_index(cfg: dict) -> list[str]:
    vault_root = cfg.get("vault_root", "")
    if not vault_root:
        return []
    vault = Path(vault_root).expanduser()
    out = []
    for d in cfg.get("experience_dirs", []):
        base = vault / d
        if not base.exists():
            continue
        for path in sorted(base.rglob("*.md")):
            if path.name.startswith(".") or any(part.startswith(".") for part in path.relative_to(base).parts):
                continue
            text = read_text(path)
            title = next((l.lstrip("# ").strip() for l in text.splitlines() if l.startswith("# ")), path.stem)
            meta = {}
            in_basic = False
            for line in text.splitlines():
                if line.startswith("## "):
                    in_basic = line.strip() == "## 基本信息"
                    continue
                if in_basic and line.strip().startswith("- **"):
                    m = re.match(r"-\s*\*\*(.+?)\*\*[：:]\s*(.*)", line.strip())
                    if m:
                        meta[m.group(1)] = m.group(2)
            role = meta.get("岗位", "")
            period = meta.get("时间", "")
            extra = "｜".join(x for x in [role, period] if x)
            out.append(f"- `{d}/{path.name}`｜{title}" + (f"｜{extra}" if extra else ""))
    return out


def recent_cards(workspace: Path, limit: int = 4) -> list[str]:
    folder = workspace / "面试卡片"
    if not folder.exists():
        return []
    paths = sorted(folder.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True)[:limit]
    out = []
    for p in paths:
        fm, _ = parse_frontmatter(read_text(p))
        out.append(
            f"- {p.stem}｜{fm.get('company','?')} · {fm.get('role','?')} · {fm.get('round','?')}｜{fm.get('status','?')}"
        )
    return out


def cmd_context(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank = load_json(workspace / "data" / "bank.json", {"cards": [], "questions": []})
    stats = compute_stats(bank)
    print("# 面卡上下文\n")
    print(f"- 工作区：{workspace}")
    print(f"- 库根：{cfg.get('vault_root','')}")
    print(f"- 已复盘：{stats['cards']} 场 / {stats['questions']} 道题")
    print(f"- 薄弱维度：{'、'.join(stats['weak_dimensions']) or '暂无'}")
    print("\n## 经历库索引（按需打开原文，不要全量读）\n")
    items = experience_index(cfg)
    print("\n".join(items) if items else "（未找到经历素材；请检查配置的 experience_dirs）")
    print("\n## 最近卡片\n")
    cards = recent_cards(workspace)
    print("\n".join(cards) if cards else "（暂无卡片）")
    print("\n## 六维速览\n")
    for dim, s in stats["dimensions"].items():
        print(f"- {dim}：{s['total']} 题 / 答倒 {s['dao']} / 盲区 {s['blind']}" + (" ⚠️" if s["weak"] else ""))
    return 0


# ---------------------------------------------------------------- 输入与建卡

def cmd_note(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    inbox = workspace / "data" / "inbox.md"
    existing = read_text(inbox) if inbox.exists() else "# 待复盘池\n\n"
    text = args.text
    if args.file:
        text = read_text(Path(args.file).expanduser()) + ("\n" + text if text else "")
    if not text.strip():
        print("没有可记录的内容")
        return 2
    stamp = now_local().strftime("%Y-%m-%d %H:%M")
    line = f"- [{stamp}] {' '.join(text.split())}\n"
    atomic_write(inbox, existing.rstrip() + "\n" + line)
    print(f"✅ 已记入 {inbox}")
    return 0


def sanitize(part: str) -> str:
    part = (part or "").strip()
    part = "待补" if part in ("", "待补", "-") else part
    part = re.sub(r"[\\/:*?\"<>|\s]+", "-", part)
    part = re.sub(r"-{2,}", "-", part).strip("-")
    return part or "待补"


def cmd_new(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    date = args.date or now_local().strftime("%Y-%m-%d")
    company = sanitize(args.company)
    role = sanitize(args.role)
    rnd = sanitize(args.round)
    card_id = f"{date}-{company}-{role}-{rnd}"
    folder = workspace / "面试卡片"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{card_id}.md"
    n = 2
    while path.exists():
        path = folder / f"{card_id}-{n}.md"
        n += 1
    card_id = path.stem
    status = "草稿"
    body = f"""---
type: 面卡
card_id: {card_id}
company: {company}
role: {role}
round: {rnd}
date: {date}
status: {status}
signals: []
regenerated: 0
---

# {company} · {role} · {rnd} · {date}

> ⚠️ 本报告基于你的回忆与转写还原，可能与实际有偏差；所有判断都需要面试中的具体表现支撑，结论是建议不是事实。
> 🎧 转写看不出语气、停顿、被打断和说话长短；有录音时，请先听录音，再看报告。

## ① 岗位拆解

（待补岗位信息后解锁）

## ② 基本信息

| 公司 | 岗位 | 轮次 | 日期 | 时长 | 结果 |
|---|---|---|---|---|---|
| {company} | {role} | {rnd} | {date} | 待补 | 待补 |

## ③ 完整还原

### 开场

（待填写）

### 项目讲述

（待填写）

### 提问环节

（待填写）

### 反问环节

（待填写）

### 追问点

| # | 追问原话 | 类型 | 证据说明 |
|---|---|---|---|

## ④ 全量题复盘表

### Q1｜待填写

- 问题：待填写
- 维度：待填写
- 副维度：无
- 考察点：待填写
- 评级：待补
- 盲区：否
- 自评：
- 追问类型：
- 错因：
- 钩子：

**我的回答（原话）**

待补

**参考回答**

（待填写）

**优化回答**

（待填写）

**盲区证据**

无

**备战卡（仅待补题）**

（待填写）

## ⑤ 盲区警示

本场无盲区。

### 下次可再用的钩子

（待填写）

## ⑥ 准备端复盘

- [ ] 人设立住了吗？面试官有没有追问我埋的钩子？
- [ ] 哪个故事没被接住？为什么（太泛 / 没数据 / 跟 JD 无关）？
- [ ] 时间分配有没有失控（自我介绍超时 / 故事讲太细）？
- [ ] 反问有没有问到位？他的回答里有没有让我改变判断的信息？

## ⑦ 短板四分类

| 类型 | 问题 | 根因 | 改进方法 | 优先级 |
|---|---|---|---|---|
| 显性短板 |  |  |  |  |
| 隐性短板 |  |  |  |  |
| 表达短板 |  |  |  |  |
| 匹配短板 |  |  |  |  |

## ⑧ 改进清单

| 优先级 | 改进项 | 具体行动 | 验证标准 | 截止建议 |
|---|---|---|---|---|
| P0 |  |  |  |  |

## ⑨ 下次面试前必做

1. 待填写

## ⑩ 原始输入

### 转写稿 / 纪要

（粘贴原文）

### 用户速记

（粘贴原文）

### JD

（粘贴原文）
"""
    atomic_write(path, body)
    print(path)
    return 0


# ---------------------------------------------------------------- 转写解析

TURN_RE = re.compile(r"^[\[\(（]?(\d{1,2}:\d{2}(?::\d{2})?)[\]\)）]?\s*([^：:\n]{1,20})[：:]\s*(.*)$")
AT_SPEAKER_TIME_RE = re.compile(r"^@([^\n]{1,20}?)\s+(\d{1,2}:\d{2}(?::\d{2})?)$")
SPEAKER_ONLY_RE = re.compile(r"^[\[\(（]?(\d{1,2}:\d{2}(?::\d{2})?)[\]\)）]?\s*([^：:\n]{1,20})\s*$")
PLAIN_SPEAKER_RE = re.compile(r"^([^：:\n]{1,12})[：:]\s*(.+)$")
SMALLTALK_RE = re.compile(r"(摄像头|听见|声音|信号|网络|共享屏幕|马上开始|再见|谢谢大家|辛苦了|听不清|卡了)")
PROCESS_RE = re.compile(r"(你有什么问题|你还有什么问题|有什么想问|想问我们|反问环节)")
BACKCHANNEL = {
    "嗯", "哦", "啊", "呃", "诶", "对", "对的", "对对", "对对对", "是", "是的", "是的是的",
    "好", "好的", "好好", "好嘞", "行", "可以", "可以可以", "ok", "okay", "没错", "没有",
    "收到", "明白", "了解", "没问题", "嗯哼", "然后呢", "是的呢",
}
CANDIDATE_HINT = re.compile(r"(面试官您好|我叫|以上是我的?自我介绍|我的?实习经历|我主要)")
INTERVIEWER_HINT = re.compile(r"(请[^。？！]{0,10}(?:做个?|进行)?(?:自我介绍|介绍一下?你自己)|先做个?自我介绍|你先?介绍|你[^。？！]{0,8}(?:介绍一下|说说|讲讲))")


def to_seconds(stamp: str) -> int:
    parts = [int(x) for x in stamp.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


def substantive(text: str) -> bool:
    cleaned = re.sub(r"[\s，,。！!？?、；;：:]", "", text)
    if not cleaned:
        return False
    tokens = [t for t in re.split(r"[\s，,。！!？?、；;：:]+", text) if t]
    if tokens and all(t.lower() in BACKCHANNEL for t in tokens):
        return False
    if SMALLTALK_RE.search(text) and len(cleaned) < 20:
        return False
    return len(cleaned) >= 8


def parse_turns(text: str) -> list[dict]:
    turns = []
    current = None
    for raw in text.splitlines():
        line = raw.replace("\u200b", "").strip()
        if not line:
            continue
        m = AT_SPEAKER_TIME_RE.match(line)
        if m:
            if current:
                turns.append(current)
            current = {"time": m.group(2), "seconds": to_seconds(m.group(2)), "speaker": m.group(1).strip(), "text": ""}
            continue
        m = TURN_RE.match(line)
        if m:
            if current:
                turns.append(current)
            current = {"time": m.group(1), "seconds": to_seconds(m.group(1)), "speaker": m.group(2).strip(), "text": m.group(3).strip()}
            continue
        m = SPEAKER_ONLY_RE.match(line)
        if m:
            if current:
                turns.append(current)
            current = {"time": m.group(1), "seconds": to_seconds(m.group(1)), "speaker": m.group(2).strip(), "text": ""}
            continue
        m = PLAIN_SPEAKER_RE.match(line)
        if m and len(m.group(1)) <= 8:
            if current:
                turns.append(current)
            current = {"time": "", "seconds": len(turns), "speaker": m.group(1).strip(), "text": m.group(2).strip()}
            continue
        if current:
            current["text"] += "\n" + line
        else:
            current = {"time": "", "seconds": 0, "speaker": "未知", "text": line}
    if current:
        turns.append(current)
    return turns


def infer_roles(turns: list[dict], speaker_map: Optional[dict]) -> dict:
    if speaker_map:
        interviewer = next((k for k, v in speaker_map.items() if v in ("面试官", "interviewer")), None)
        candidate = next((k for k, v in speaker_map.items() if v in ("我", "候选人", "candidate")), None)
        if interviewer or candidate:
            return {"interviewer": interviewer, "candidate": candidate, "single": False}
    speakers = {}
    for t in turns:
        speakers.setdefault(t["speaker"], []).append(t)
    candidate = None
    interviewer = None
    for sp, items in speakers.items():
        joined = "\n".join(t["text"] for t in items)
        if re.search(r"^(我|候选人|candidate)", sp, re.I) and not candidate:
            candidate = sp
        if re.search(r"(面试官|interviewer|^hr)", sp, re.I) and not interviewer:
            interviewer = sp
        if CANDIDATE_HINT.search(joined) and not candidate and sp != interviewer:
            candidate = sp
        if INTERVIEWER_HINT.search(joined) and not interviewer and sp != candidate:
            interviewer = sp
    if candidate and interviewer and candidate != interviewer:
        return {"interviewer": interviewer, "candidate": candidate, "single": False}
    if candidate and not interviewer:
        others = [sp for sp in speakers if sp != candidate]
        if others:
            return {"interviewer": others[0], "candidate": candidate, "single": False}
        return {"interviewer": None, "candidate": candidate, "single": True}
    if len(speakers) == 1:
        sp, items = next(iter(speakers.items()))
        total = sum(len(t["text"]) for t in items)
        long_turns = sum(1 for t in items if len(t["text"]) >= 60)
        if CANDIDATE_HINT.search("\n".join(t["text"] for t in items)) or (long_turns >= 2 and total >= 400):
            return {"interviewer": None, "candidate": sp, "single": True}
        return {"interviewer": sp, "candidate": None, "single": True}
    qmax = None
    qcount = -1
    for sp, items in speakers.items():
        n = sum(1 for t in items if re.search(r"[？?]", t["text"]))
        if n > qcount:
            qcount, qmax = n, sp
    if qmax:
        others = [sp for sp in speakers if sp != qmax]
        return {"interviewer": qmax, "candidate": others[0] if others else None, "single": False}
    return {"interviewer": None, "candidate": None, "single": False}


def role_of(turn: dict, roles: dict) -> str:
    sp = turn["speaker"]
    if roles.get("candidate") == sp:
        return "我"
    if roles.get("interviewer"):
        if roles["interviewer"] == sp or re.search(r"(面试官|interviewer|^hr)", sp, re.I):
            return "面试官"
    return sp


def question_sentences(text: str) -> str:
    text = text.strip()
    sentences = re.split(r"(?<=[。？！?!])\s*", text)
    qs = [s.strip() for s in sentences if re.search(r"[？?]", s)]
    if INTERVIEWER_HINT.search(text):
        intro = [s.strip() for s in sentences if INTERVIEWER_HINT.search(s)]
        if intro:
            return " ".join(intro)
    if qs:
        return " ".join(qs)
    if len(text) <= 40 and re.match(r"^(请|能否|能不能|说说|聊聊|讲讲|介绍|先说说|为什么|怎么|如何|你觉得|你当时)", text):
        return text
    return ""


def cmd_parse(args) -> int:
    path = Path(args.file).expanduser()
    if not path.exists():
        print(f"文件不存在：{path}")
        return 2
    text = read_text(path).replace("\u200b", "").replace("\u200c", "").replace("\u200d", "").replace("\ufeff", "")
    turns = parse_turns(text)
    speaker_map = None
    if args.speaker_map:
        speaker_map = load_json(Path(args.speaker_map).expanduser(), {})
    roles = infer_roles(turns, speaker_map)
    for t in turns:
        t["role"] = role_of(t, roles)

    questions = []
    pending = None
    answers = []

    def flush():
        nonlocal pending, answers
        if not pending:
            answers = []
            return
        real = substantive("\n".join(answers))
        if SMALLTALK_RE.search(pending["question"]) and len(pending["question"]) < 30:
            pending, answers = None, []
            return
        if PROCESS_RE.search(pending["question"]):
            pending, answers = None, []
            return
        if pending["question"].strip():
            questions.append(
                {
                    "order": len(questions) + 1,
                    "time": pending["time"],
                    "question": pending["question"],
                    "answer": "\n".join(a for a in answers).strip(),
                    "answer_status": "已答" if real else "待补",
                    "answer_turns": len(answers),
                }
            )
        pending, answers = None, []

    if roles.get("interviewer"):
        for t in turns:
            if t["role"] == "面试官":
                q = question_sentences(t["text"])
                if q:
                    flush()
                    pending = {"time": t["time"], "question": q}
                elif not pending and len(t["text"]) <= 40:
                    pending = {"time": t["time"], "question": t["text"]}
            elif t["role"] == "我" and pending:
                answers.append(t["text"])
        flush()

    topics = []
    if roles.get("single") and roles.get("candidate") and not questions:
        chunk = []
        chunk_start = ""
        last_sec = None
        for t in turns:
            if t["role"] != "我":
                continue
            if last_sec is not None and t["seconds"] - last_sec > 120 and chunk:
                topics.append({"time": chunk_start, "text": "\n".join(chunk)})
                chunk = []
            if not chunk:
                chunk_start = t["time"]
            chunk.append(t["text"])
            last_sec = t["seconds"]
        if chunk:
            topics.append({"time": chunk_start, "text": "\n".join(chunk)})
        topics = [
            {"time": x["time"], "excerpt": one_line(x["text"], 120), "chars": len(x["text"])}
            for x in topics
            if len(x["text"]) >= 40
        ]

    warnings = []
    if roles.get("single") and roles.get("candidate") and not questions:
        warnings.append("只有候选人单侧录音：题面需按回答反推并标 [推断]，等用户核对。")
    if not turns:
        warnings.append("没有解析出回合：请确认转写格式包含时间戳/说话人，或改用纯文本段落。")
    if not questions and turns:
        warnings.append("未识别到面试官提问：可能是单侧录音、或者说话人标签缺失。")

    result = {
        "file": str(path),
        "turn_count": len(turns),
        "duration": turns[-1]["time"] if turns and turns[-1]["time"] else "",
        "speakers": {k: v for k, v in roles.items() if v},
        "candidate_only": bool(roles.get("single") and roles.get("candidate") and not roles.get("interviewer")),
        "questions": questions,
        "topics": topics,
        "warnings": warnings,
        "turns": [
            {"time": t["time"], "speaker": t["speaker"], "role": t["role"], "text": t["text"]}
            for t in turns
        ],
    }
    out = json.dumps(result, ensure_ascii=False, indent=2)
    if args.out:
        atomic_write(Path(args.out).expanduser(), out + "\n")
        print(f"✅ 已写入 {args.out}")
    else:
        print(out)
    return 0


# ---------------------------------------------------------------- 校验

def section_text(card: dict, num: str) -> str:
    return card["sections"].get(num, "")


def cmd_check(args) -> int:
    path = Path(args.card).expanduser()
    if not path.exists():
        print(f"卡片不存在：{path}")
        return 2
    card = parse_card(path)
    fm = card["frontmatter"]
    errors = []
    warnings = []

    for key in ["type", "card_id", "company", "role", "round", "date", "status"]:
        if key not in fm or not str(fm.get(key, "")).strip():
            errors.append(f"frontmatter 缺 {key}")
    if fm.get("type") != "面卡":
        errors.append("frontmatter type 必须是「面卡」")
    if fm.get("status") not in ("草稿", "完整"):
        errors.append("status 只能是 草稿/完整")

    if "基于你的回忆" not in card["text"] or "偏差" not in card["text"]:
        errors.append("缺少记忆失真声明")
    if "录音" not in card["text"]:
        errors.append("缺少听录音声明")

    for num, name in [("①", "岗位拆解"), ("②", "基本信息"), ("③", "完整还原"), ("④", "全量题复盘表"),
                      ("⑤", "盲区警示"), ("⑥", "准备端复盘"), ("⑦", "短板四分类"), ("⑧", "改进清单"),
                      ("⑨", "下次面试前必做")]:
        if num not in card["sections"]:
            errors.append(f"缺少第 {num} 段「{name}」")
    if "⑩" not in card["sections"]:
        warnings.append("缺少第 ⑩ 段「原始输入」：原始输入必须保留，建议补上")
    elif len(card["sections"]["⑩"].strip()) < 10:
        warnings.append("第 ⑩ 段「原始输入」为空")

    questions = card["questions"]
    if not questions:
        errors.append("全量题复盘表里一道题都没有")
    blind_qs = []
    for q in questions:
        tag = q["qnum"]
        if not q["fields"].get("问题"):
            errors.append(f"{tag} 缺「- 问题：」原话字段")
        if not q["dimension"]:
            errors.append(f"{tag} 维度缺失或不是六维之一")
        if not q["topic"] or q["topic"] == "待填写":
            errors.append(f"{tag} 考察点为空")
        if not q["question"] or q["question"] == "待填写":
            errors.append(f"{tag} 缺「问题」原话")
        if not q["rating"]:
            errors.append(f"{tag} 评级缺失或非法（答倒/有瑕疵/答好/待补）")
        if not q["reference_answer"] or q["reference_answer"] in ("（待填写）", "待填写"):
            errors.append(f"{tag} 参考回答为空")
        if q["rating"] != "待补":
            if not q["my_answer"] or q["my_answer"] in ("待补", "待填写"):
                errors.append(f"{tag} 我的回答为空（可标待补并给备战卡）")
            if not q["optimized_answer"] or q["optimized_answer"] in ("（待填写）", "待填写"):
                errors.append(f"{tag} 优化回答为空")
        if q["rating"] in ("答倒", "有瑕疵") and not q["miss_reason"]:
            errors.append(f"{tag} 评级为{q['rating']}，必须给错因（基础没准备好/没接住深挖/现场讲乱）")
        if q["rating"] in ("答好", "待补") and q["miss_reason"]:
            warnings.append(f"{tag} 评级为{q['rating']}，错因应为空")
        self_good = "好" in q["self_rating"]
        if self_good and q["rating"] in ("答倒", "有瑕疵") and not q["blind"]:
            errors.append(f"{tag} 自评「当时觉得好」但评级为{q['rating']}，必须标盲区并引原话")
        if self_good and q["followup_kind"] in ("没讲清", "质疑真假") and not q["blind"]:
            errors.append(f"{tag} 自评「当时觉得好」但追问为{q['followup_kind']}，必须标盲区并引原话")
        if q["blind"]:
            blind_qs.append(q)
            if not q["blind_evidence"] or q["blind_evidence"] in ("无", "（待填写）", "待填写"):
                errors.append(f"{tag} 标了盲区，但盲区证据为空（必须引原话）")
        if q["rating"] == "待补":
            if q["blind"]:
                errors.append(f"{tag} 待补题不能标盲区：待补题不评级、不进盲区")
            if not q["prep_card"] or q["prep_card"] in ("（待填写）", "待填写"):
                errors.append(f"{tag} 待补题缺备战卡（考察点+追问预判+参考回答）")
        if q["followup_kind"] == "真感兴趣" and not q["hook"]:
            warnings.append(f"{tag} 追问类型为真感兴趣，建议补钩子")
        if q["rating"] != "待补" and q["rating"] != "答好" and not q["blind"]:
            warnings.append(f"{tag} 评级为{q['rating']}但未标盲区：请确认是否符合盲区规则")

    if blind_qs:
        sec5 = section_text(card, "⑤")
        missing = [q["qnum"] for q in blind_qs if q["qnum"] not in sec5 and q["title"] not in sec5]
        if missing:
            errors.append("盲区题没进第 ⑤ 段盲区表：" + "、".join(missing))
    role = fm.get("role", "")
    jd_section = section_text(card, "⑩")
    jd_present = bool(re.search(r"###\s*JD\s*\n+(?!（粘贴原文）)\S", jd_section))
    if role not in ("", "待补") or jd_present:
        sec1 = section_text(card, "①")
        if not sec1.strip() or "待补岗位信息" in sec1:
            errors.append("有岗位/JD，但第 ① 段岗位拆解为空")
    else:
        sec1 = section_text(card, "①")
        if "待补" not in sec1:
            warnings.append("岗位信息为空时，第 ① 段应写「待补岗位信息后解锁」")

    sec7 = section_text(card, "⑦")
    rows7 = table_rows(sec7)
    filled7 = [r for r in rows7 if len(r) >= 2 and r[1].strip()]
    if not filled7:
        warnings.append("第 ⑦ 段短板四分类没有填任何具体短板")

    sec8 = section_text(card, "⑧")
    rows8 = table_rows(sec8)
    good8 = [r for r in rows8 if len(r) >= 4 and r[2].strip() and r[3].strip()]
    if not good8:
        errors.append("第 ⑧ 段改进清单没有合法行（必须含具体行动 + 验证标准）")
    if any(q["rating"] == "答倒" for q in questions):
        p0_rows = [r for r in good8 if r[0].strip().upper().startswith("P0")]
        if not p0_rows:
            errors.append("有答倒题，但第 ⑧ 段没有 P0 改进项")

    sec9 = section_text(card, "⑨")
    actions = re.findall(r"^\s*\d+[.、)]\s*(.+)$", sec9, re.M)
    actions = [a for a in actions if a.strip() and "待填写" not in a]
    if not actions:
        errors.append("第 ⑨ 段至少要有 1 条下次必做")
    if len(actions) > 3:
        errors.append(f"第 ⑨ 段下次必做 {len(actions)} 条，超过 3 条")

    print(f"卡片：{path}")
    print(f"题目：{len(questions)}｜盲区：{len(blind_qs)}｜异常：{len(errors)}")
    if warnings:
        print("\n⚠️ 提醒")
        for w in warnings:
            print(f"- {w}")
    if errors:
        print("\n❌ 必须修改")
        for e in errors:
            print(f"- {e}")
        return 1
    print("\n✅ 校验通过")
    return 0


# ---------------------------------------------------------------- 题库

def normalize_question(text: str) -> str:
    return re.sub(r"[\s，,。！!？?、；;：:（）()「」【】\[\]\"'“”‘’·\-—_/]+", "", text).lower()


def bigrams(text: str) -> set:
    t = normalize_question(text)
    return {t[i:i + 2] for i in range(len(t) - 1)}


def similarity(a: str, b: str) -> float:
    """字符 bigram Jaccard。宁可漏合并，也不把「缺点/优点」这类题错并。"""
    ba, bb = bigrams(a), bigrams(b)
    if not ba or not bb:
        return 0.0
    return len(ba & bb) / len(ba | bb)


def find_match(bank: dict, question: str, dimension: str):
    norm = normalize_question(question)
    for q in bank["questions"]:
        if q["dimension"] != dimension:
            continue
        if normalize_question(q["question"]) == norm:
            return q
    best = None
    best_score = 0.0
    for q in bank["questions"]:
        if q["dimension"] != dimension:
            continue
        score = similarity(q["question"], question)
        if score > best_score:
            best, best_score = q, score
    if best is not None and best_score >= 0.72:
        return best
    return None


def cmd_bank(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    path = Path(args.card).expanduser()
    if not path.exists():
        print(f"卡片不存在：{path}")
        return 2
    card = parse_card(path)
    fm = card["frontmatter"]
    card_id = fm.get("card_id") or path.stem
    bank_path = workspace / "data" / "bank.json"
    bank = load_json(bank_path, {"version": 1, "next_id": 1, "cards": [], "questions": []})
    bank.setdefault("cards", [])
    bank.setdefault("questions", [])
    bank.setdefault("next_id", 1)

    card_rec = next((c for c in bank["cards"] if c["card_id"] == card_id), None)
    rec = {
        "card_id": card_id,
        "company": fm.get("company", "待补"),
        "role": fm.get("role", "待补"),
        "round": fm.get("round", "待补"),
        "date": fm.get("date", ""),
        "status": fm.get("status", "草稿"),
        "signals": fm.get("signals", []) if isinstance(fm.get("signals"), list) else [],
    }
    if card_rec:
        card_rec.update(rec)
    else:
        bank["cards"].append(rec)

    added = 0
    merged = 0
    for q in card["questions"]:
        if not q["question"] or q["question"] == "待填写":
            continue
        dimension = q["dimension"] or "通用软实力"
        match = find_match(bank, q["question"], dimension)
        attempt = {
            "card_id": card_id,
            "q_ref": q["qnum"],
            "date": fm.get("date", ""),
            "rating": q["rating"] or "待补",
            "blind": bool(q["blind"]),
            "followup_kind": q["followup_kind"] or "",
            "miss_reason": q["miss_reason"] or "",
        }
        if match:
            merged += 1
            match.setdefault("attempts", [])
            existing = next((a for a in match["attempts"] if a.get("card_id") == card_id and a.get("q_ref") == q["qnum"]), None)
            if existing:
                existing.update(attempt)
            else:
                match["attempts"].append(attempt)
            if not match.get("topic"):
                match["topic"] = q["topic"]
            match["updated_at"] = now_iso()
        else:
            added += 1
            qid = f"Q{bank['next_id']:03d}"
            bank["next_id"] += 1
            bank["questions"].append(
                {
                    "id": qid,
                    "question": q["question"],
                    "dimension": dimension,
                    "sub_dimension": q["sub_dimension"] or None,
                    "topic": q["topic"],
                    "attempts": [attempt],
                    "status": "需复习",
                    "standard_answer": "",
                    "note": "",
                    "created_at": now_iso(),
                    "updated_at": now_iso(),
                }
            )

    save_json(bank_path, bank)
    stats = render_bank(workspace, bank)
    print(json.dumps({"added": added, "merged": merged, **stats}, ensure_ascii=False, indent=2))
    print(f"\n✅ 题库已更新：{workspace / '沉淀库'}")
    return 0


def compute_stats(bank: dict) -> dict:
    questions = bank.get("questions", [])
    dims = {}
    for dim in DIMENSIONS:
        qs = [q for q in questions if q.get("dimension") == dim]
        dao = [q for q in qs if any(a.get("rating") == "答倒" for a in q.get("attempts", []))]
        blind = [q for q in qs if any(a.get("blind") for a in q.get("attempts", []))]
        review = [q for q in qs if q.get("status") == "需复习"]
        problem = [
            q for q in qs
            if any(a.get("rating") == "答倒" or a.get("blind") for a in q.get("attempts", []))
        ]
        dims[dim] = {
            "total": len(qs),
            "dao": len(dao),
            "blind": len(blind),
            "weak": len(problem) >= 2,
            "review": len(review),
        }
    weak_dims = [d for d, s in dims.items() if s["weak"]]
    top = sorted(
        [q for q in questions if len(q.get("attempts", [])) >= 2],
        key=lambda q: len(q["attempts"]),
        reverse=True,
    )[:5]
    kinds = {}
    signals = {}
    for q in questions:
        for a in q.get("attempts", []):
            if a.get("followup_kind"):
                kinds.setdefault(a["followup_kind"], set()).add(a.get("card_id", ""))
    for c in bank.get("cards", []):
        for s in c.get("signals", []) or []:
            signals.setdefault(s, set()).add(c.get("card_id", ""))
    return {
        "cards": len(bank.get("cards", [])),
        "questions": len(questions),
        "dimensions": dims,
        "weak_dimensions": weak_dims,
        "top_questions": [
            {"id": q["id"], "question": q["question"], "dimension": q["dimension"], "count": len(q["attempts"]), "status": q.get("status", "")}
            for q in top
        ],
        "followup_kinds": {k: len(v) for k, v in kinds.items()},
        "cross_signals": {k: len(v) for k, v in signals.items()},
    }


def render_bank(workspace: Path, bank: dict) -> dict:
    stats = compute_stats(bank)
    dim_dir = workspace / "沉淀库"
    dim_dir.mkdir(parents=True, exist_ok=True)

    overview = [
        "# 沉淀库总览",
        "",
        f"> 更新于 {now_local().strftime('%Y-%m-%d %H:%M')} · 共 {stats['cards']} 场面试 · {stats['questions']} 道题",
        "",
        "| 维度 | 题目数 | 答倒数 | 盲区数 | 薄弱信号 | 需复习 |",
        "|---|---|---|---|---|---|",
    ]
    for dim in DIMENSIONS:
        s = stats["dimensions"][dim]
        overview.append(
            f"| {dim} | {s['total']} | {s['dao']} | {s['blind']} | {'⚠️' if s['weak'] else ''} | {s['review']} |"
        )
    overview += ["", "## 高频题 Top 5", ""]
    if stats["top_questions"]:
        for q in stats["top_questions"]:
            overview.append(f"- **{q['id']}** {q['question']}（{q['dimension']} · 出现 {q['count']} 次 · {q['status']}）")
    else:
        overview.append("（暂无重复题）")
    overview += ["", "## 待验证信号", ""]
    signals = []
    for k, n in stats["followup_kinds"].items():
        if n >= 2:
            signals.append(f"- 追问类型「{k}」出现在 {n} 场")
    for k, n in stats["cross_signals"].items():
        if n >= 2:
            signals.append(f"- 跨题信号「{k}」出现在 {n} 场")
    overview.append("\n".join(signals) if signals else "（暂无——同一追问类型/跨题信号至少出现 2 场才升级）")
    atomic_write(dim_dir / "00-总览.md", "\n".join(overview) + "\n")

    for dim in DIMENSIONS:
        qs = [q for q in bank.get("questions", []) if q.get("dimension") == dim]
        s = stats["dimensions"][dim]
        lines = [
            f"# {dim}",
            "",
            f"> {s['total']} 题 · 答倒 {s['dao']} · 盲区 {s['blind']}" + (" · ⚠️ 薄弱信号" if s["weak"] else ""),
            "",
            "## 题目索引",
            "",
            "| ID | 问题 | 考察点 | 最近评级 | 盲区 | 出现次数 | 最近来源 | 状态 |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for q in qs:
            attempts = sorted(q.get("attempts", []), key=lambda a: (a.get("date", ""), a.get("card_id", "")))
            last = attempts[-1] if attempts else {}
            blind = "是" if any(a.get("blind") for a in attempts) else "否"
            source = last.get("card_id", "")
            qtext = q["question"].replace("|", "｜")
            topic = (q.get("topic") or "").replace("|", "｜")
            lines.append(
                f"| {q['id']} | {one_line(qtext, 60)} | {one_line(topic, 30)} | {last.get('rating','')} | {blind} | {len(attempts)} | {source} | {q.get('status','')} |"
            )
        lines += ["", "## 题目明细", ""]
        if not qs:
            lines.append("（暂无）")
        for q in qs:
            attempts = sorted(q.get("attempts", []), key=lambda a: (a.get("date", ""), a.get("card_id", "")))
            last = attempts[-1] if attempts else {}
            lines.append(f"### {q['id']}｜{q.get('topic') or one_line(q['question'], 30)}")
            lines.append("")
            lines.append(f"- 问题：{q['question']}")
            lines.append(f"- 考察点：{q.get('topic','')}")
            links = []
            for a in attempts:
                links.append(f"{a.get('card_id','')}（{a.get('q_ref','')} · {a.get('rating','')}{' · 盲区' if a.get('blind') else ''}）")
            lines.append(f"- 出现：{len(attempts)} 次（" + "；".join(links) + "）")
            lines.append(f"- 最近评级：{last.get('rating','')}" + (" · 盲区" if last.get("blind") else ""))
            lines.append(f"- 状态：{q.get('status','')}")
            lines.append(f"- 当前标准答案：{q.get('standard_answer') or '（未设定）'}")
            if q.get("note"):
                lines.append(f"- 备注：{q['note']}")
            lines.append("- 历史回答：")
            for a in attempts:
                lines.append(f"  - [[{a.get('card_id','')}]]（{a.get('q_ref','')}）{a.get('rating','')}（{a.get('date','')}）")
            lines.append("")
        atomic_write(dim_dir / f"{dim}.md", "\n".join(lines) + "\n")
    return stats


def cmd_stats(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank = load_json(workspace / "data" / "bank.json", {"cards": [], "questions": []})
    stats = compute_stats(bank)
    if args.json:
        print(json.dumps(stats, ensure_ascii=False, indent=2))
        return 0
    print(f"共 {stats['cards']} 场面试 · {stats['questions']} 道题")
    for dim in DIMENSIONS:
        s = stats["dimensions"][dim]
        print(f"- {dim}：{s['total']} 题 / 答倒 {s['dao']} / 盲区 {s['blind']}" + (" ⚠️ 薄弱" if s["weak"] else ""))
    if stats["top_questions"]:
        print("\n高频题：")
        for q in stats["top_questions"]:
            print(f"- {q['id']} {q['question']}（{q['count']} 次）")
    return 0


def cmd_bank_list(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank = load_json(workspace / "data" / "bank.json", {"questions": []})
    dims = [args.dimension] if args.dimension else DIMENSIONS
    for dim in dims:
        qs = [q for q in bank.get("questions", []) if q.get("dimension") == dim]
        print(f"\n## {dim}（{len(qs)}）")
        for q in qs:
            print(f"- {q['id']}｜{q.get('status','')}｜{len(q.get('attempts', []))} 次｜{q['question']}")
    return 0


def cmd_bank_show(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank = load_json(workspace / "data" / "bank.json", {"questions": []})
    q = next((x for x in bank.get("questions", []) if x["id"].lower() == args.id.lower()), None)
    if not q:
        print(f"未找到 {args.id}")
        return 2
    print(json.dumps(q, ensure_ascii=False, indent=2))
    return 0


def cmd_bank_set(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank_path = workspace / "data" / "bank.json"
    bank = load_json(bank_path, {"questions": []})
    q = next((x for x in bank.get("questions", []) if x["id"].lower() == args.id.lower()), None)
    if not q:
        print(f"未找到 {args.id}")
        return 2
    if args.status:
        if args.status not in ("需复习", "已掌握"):
            print("status 只能是 需复习 / 已掌握")
            return 2
        q["status"] = args.status
    if args.standard is not None:
        q["standard_answer"] = args.standard
    if args.note is not None:
        q["note"] = args.note
    q["updated_at"] = now_iso()
    save_json(bank_path, bank)
    render_bank(workspace, bank)
    print(f"✅ {q['id']} 已更新")
    return 0


def cmd_bank_remove_card(args) -> int:
    cfg = load_config(args)
    workspace = workspace_from_config(cfg)
    bank_path = workspace / "data" / "bank.json"
    bank = load_json(bank_path, {"cards": [], "questions": []})
    card_id = args.card
    bank["cards"] = [c for c in bank.get("cards", []) if c.get("card_id") != card_id]
    removed_attempts = 0
    kept = []
    for q in bank.get("questions", []):
        before = len(q.get("attempts", []))
        q["attempts"] = [a for a in q.get("attempts", []) if a.get("card_id") != card_id]
        removed_attempts += before - len(q["attempts"])
        if q["attempts"] or before == 0:
            kept.append(q)
    bank["questions"] = kept
    save_json(bank_path, bank)
    render_bank(workspace, bank)
    print(f"✅ 已移除 {card_id} 的 {removed_attempts} 条记录")
    return 0


# ---------------------------------------------------------------- 入口

def main() -> int:
    # 被 `head` 等管道截断时安静退出，不打印 BrokenPipe 栈
    if hasattr(signal, "SIGPIPE"):
        signal.signal(signal.SIGPIPE, signal.SIG_DFL)

    # 兼容 `bank --card <path>` 写法：等价于 `bank add --card <path>`
    if "bank" in sys.argv:
        i = sys.argv.index("bank")
        if i + 1 < len(sys.argv) and sys.argv[i + 1].startswith("-"):
            sys.argv.insert(i + 1, "add")

    parser = argparse.ArgumentParser(prog="mianka.py", description="面卡 Skill 工具")
    parser.add_argument("--config", help="配置文件路径（默认 ~/.mianka/config.json）")
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("init", help="初始化工作区")
    p.add_argument("--vault", help="Obsidian 库根路径")
    p.add_argument("--standalone", action="store_true", help="不依赖 Obsidian，建在 ~/Documents/面卡")
    p.add_argument("--subdir", default=DEFAULT_SUBDIR, help="工作区相对路径")
    p.add_argument("--force", action="store_true", help="配置已指向其他工作区时强行切换")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("context", help="输出上下文摘要")
    p.set_defaults(func=cmd_context)

    p = sub.add_parser("note", help="往待复盘池记一条")
    p.add_argument("--text", default="")
    p.add_argument("--file")
    p.set_defaults(func=cmd_note)

    p = sub.add_parser("new", help="建一张卡片骨架")
    p.add_argument("--company", default="")
    p.add_argument("--role", default="")
    p.add_argument("--round", default="一面")
    p.add_argument("--date")
    p.set_defaults(func=cmd_new)

    p = sub.add_parser("parse", help="解析转写稿")
    p.add_argument("--file", required=True)
    p.add_argument("--speaker-map")
    p.add_argument("--out")
    p.set_defaults(func=cmd_parse)

    p = sub.add_parser("check", help="校验卡片报告")
    p.add_argument("--card", required=True)
    p.set_defaults(func=cmd_check)

    p = sub.add_parser("bank", help="题目入库/查询/维护")
    bank_sub = p.add_subparsers(dest="bank_command", required=True)
    b = bank_sub.add_parser("add", help="把卡片全量题入库")
    b.add_argument("--card", required=True)
    b.set_defaults(func=cmd_bank)
    b = bank_sub.add_parser("list")
    b.add_argument("--dimension")
    b.set_defaults(func=cmd_bank_list)
    b = bank_sub.add_parser("show")
    b.add_argument("--id", required=True)
    b.set_defaults(func=cmd_bank_show)
    b = bank_sub.add_parser("set")
    b.add_argument("--id", required=True)
    b.add_argument("--status")
    b.add_argument("--standard")
    b.add_argument("--note")
    b.set_defaults(func=cmd_bank_set)
    b = bank_sub.add_parser("remove-card")
    b.add_argument("--card", required=True)
    b.set_defaults(func=cmd_bank_remove_card)

    p = sub.add_parser("stats", help="题库统计")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_stats)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
