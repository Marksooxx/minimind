"""Build a single self-contained offline HTML study chapter from a chapter spec.

Design rules:
- Extracts verbatim source lines directly from the current repository checkout.
- HTML-escapes all code, commands, and special tags (<think>, <tool_call>, &).
- Uses stdlib tokenize for Python highlighting with safe plain-text fallback.
- Inlines shared CSS and JS so generated HTML works offline via file://.
"""

from __future__ import annotations

import html
import importlib.util
import io
import keyword
import re
import subprocess
import sys
import tokenize
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[2]
TEMPLATES_DIR = Path(__file__).resolve().parent
CHAPTERS_OUT_DIR = REPO_ROOT / "study" / "chapters"

PY_KEYWORDS = set(keyword.kwlist)
INLINE_TOKEN_RE = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*)")


def get_git_short_head() -> str:
    try:
        out = subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(REPO_ROOT),
            text=True,
            encoding="utf-8",
        )
        return out.strip()
    except Exception:
        return "unknown"


def highlight_python_lines(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """Highlight Python lines with stdlib tokenize; fall back to escaped plain text on partial blocks."""
    raw_lines = [text for _, text in lines]
    source = "\n".join(raw_lines) + "\n"
    line_spans: dict[int, list[tuple[int, int, str]]] = {i + 1: [] for i in range(len(raw_lines))}

    try:
        tok_iter = tokenize.generate_tokens(io.StringIO(source).readline)
        for tok in tok_iter:
            ttype, tstr, (srow, scol), (erow, ecol), _ = tok
            if ttype == tokenize.COMMENT:
                kind = "com"
            elif ttype == tokenize.STRING:
                kind = "str"
            elif ttype == tokenize.NUMBER:
                kind = "num"
            elif ttype == tokenize.NAME and tstr in PY_KEYWORDS:
                kind = "kw"
            else:
                continue

            if srow == erow:
                if srow in line_spans:
                    line_spans[srow].append((scol, ecol, kind))
            else:
                for row in range(srow, erow + 1):
                    if row not in line_spans:
                        continue
                    c_start = scol if row == srow else 0
                    c_end = ecol if row == erow else len(raw_lines[row - 1])
                    line_spans[row].append((c_start, c_end, kind))
    except (tokenize.TokenError, IndentationError):
        return [(ln, html.escape(text)) for ln, text in lines]

    rendered: list[tuple[int, str]] = []
    for idx, (ln, text) in enumerate(lines, start=1):
        spans = sorted(line_spans[idx], key=lambda item: item[0])
        parts: list[str] = []
        pos = 0
        for s, e, kind in spans:
            if s < pos:
                continue
            if s > pos:
                parts.append(html.escape(text[pos:s]))
            parts.append(f'<span class="tok-{kind}">{html.escape(text[s:e])}</span>')
            pos = e
        if pos < len(text):
            parts.append(html.escape(text[pos:]))
        rendered.append((ln, "".join(parts)))
    return rendered


def extract_repo_lines(rel_path: str, start_line: int, end_line: int) -> list[tuple[int, str]]:
    full_path = REPO_ROOT / rel_path
    if not full_path.exists():
        raise FileNotFoundError(f"Source file not found: {full_path}")
    all_lines = full_path.read_text(encoding="utf-8").splitlines()
    if start_line < 1 or end_line > len(all_lines) or start_line > end_line:
        raise ValueError(
            f"Line range {start_line}-{end_line} out of bounds for {rel_path} (total {len(all_lines)} lines)"
        )
    return [(ln, all_lines[ln - 1]) for ln in range(start_line, end_line + 1)]


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def render_inline_text(text: str) -> str:
    """Safely render `inline code` and **bold** spans without nested corruption."""
    parts: list[str] = []
    pos = 0
    for m in INLINE_TOKEN_RE.finditer(text):
        if m.start() > pos:
            parts.append(html.escape(text[pos:m.start()], quote=False))
        tok = m.group(0)
        if tok.startswith("`") and tok.endswith("`"):
            parts.append(f"<code>{html.escape(tok[1:-1], quote=False)}</code>")
        elif tok.startswith("**") and tok.endswith("**"):
            parts.append(f"<strong>{html.escape(tok[2:-2], quote=False)}</strong>")
        pos = m.end()
    if pos < len(text):
        parts.append(html.escape(text[pos:], quote=False))
    return "".join(parts)


def render_copy_chip(label: str, copy_value: str) -> str:
    return (
        f'<button type="button" class="copy-chip" data-copy="{esc(copy_value)}">'
        f'<span>{esc(label)}</span><span class="copy-status" aria-live="polite"></span>'
        f"</button>"
    )


def render_stepper(stepper: dict[str, Any]) -> str:
    steps = stepper["steps"]
    nodes_html: list[str] = []
    panels_html: list[str] = []

    for idx, step in enumerate(steps):
        if idx > 0:
            nodes_html.append('<span class="step-arrow" aria-hidden="true">→</span>')
        opt_cls = " is-optional" if step.get("optional") else ""
        nodes_html.append(
            f'<button type="button" class="step-node{opt_cls}" aria-pressed="false">'
            f'<span class="step-num">{esc(step["badge"])}</span>'
            f'<span class="step-title">{esc(step["title"])}</span>'
            f'<span class="step-sub">{esc(step["short"])}</span>'
            f"</button>"
        )

        file_chips = " ".join(
            render_copy_chip(f["label"], f["copy"]) for f in step.get("files", [])
        )
        analogy_html = ""
        if step.get("analogy"):
            analogy_html = (
                f'  <div class="analogy-strip">'
                f'    <span class="analogy-label">💡 大白话类比 / 举个例子</span>'
                f'    <span>{render_inline_text(step["analogy"])}</span>'
                f"  </div>"
            )
        micro_html = ""
        if step.get("microscope"):
            micro_html = (
                f'  <div class="microscope-strip">'
                f'    <span class="microscope-label">数据显微镜 · 以“你好”为例</span>'
                f'    <span class="microscope-data">{render_inline_text(step["microscope"])}</span>'
                f"  </div>"
            )
        panels_html.append(
            f'<div class="stepper-panel" data-step-idx="{idx}"{" hidden" if idx > 0 else ""}>'
            f'  <div class="stepper-panel-head">'
            f'    <div class="stepper-panel-title">{esc(step["badge"])} · {esc(step["title"])}</div>'
            f'    <div>{file_chips}</div>'
            f"  </div>"
            f'  <p class="prose">{render_inline_text(step["detail"])}</p>'
            f'  <div class="stepper-grid">'
            f'    <div class="stepper-cell"><strong>输入</strong>{render_inline_text(step["input"])}</div>'
            f'    <div class="stepper-cell"><strong>关键处理</strong>{render_inline_text(step["process"])}</div>'
            f'    <div class="stepper-cell"><strong>输出产物</strong>{render_inline_text(step["output"])}</div>'
            f"  </div>"
            f"{analogy_html}"
            f"{micro_html}"
            f"</div>"
        )

    return (
        f"<div data-stepper>"
        f'  <div class="stepper-track">{"".join(nodes_html)}</div>'
        f'  {"".join(panels_html)}'
        f'  <div class="stepper-controls">'
        f'    <span class="section-hint" data-step-counter aria-live="polite">第 1 / {len(steps)} 步（点击上方节点、按钮或自动播放）</span>'
        f'    <div style="display:flex;flex-wrap:wrap;gap:0.45rem;">'
        f'      <button type="button" class="btn btn-sm" data-step-play>▶ 自动播放全流程</button>'
        f'      <button type="button" class="btn btn-sm" data-step-prev disabled>上一步</button>'
        f'      <button type="button" class="btn btn-sm btn-primary" data-step-next>下一步</button>'
        f"    </div>"
        f"  </div>"
        f"</div>"
    )


def render_infer_sim(sim: dict[str, Any]) -> str:
    return (
        f'<div class="sim-shell" data-infer-sim>'
        f'  <div class="sim-toolbar">'
        f'    <div class="sim-toggles">'
        f'      <span class="toggle-group">权重模式：'
        f'        <button type="button" class="seg-btn is-active" data-sim-mode="full_sft" aria-pressed="true">--weight full_sft</button>'
        f'        <button type="button" class="seg-btn" data-sim-mode="pretrain" aria-pressed="false">--weight pretrain</button>'
        f"      </span>"
        f'      <span class="toggle-group">思考开关：'
        f'        <button type="button" class="seg-btn is-active" data-sim-think="0" aria-pressed="true">--open_thinking 0</button>'
        f'        <button type="button" class="seg-btn" data-sim-think="1" aria-pressed="false">--open_thinking 1</button>'
        f"      </span>"
        f"    </div>"
        f'    <div style="display:flex;flex-wrap:wrap;gap:0.45rem;">'
        f'      <button type="button" class="btn btn-sm btn-primary" data-sim-play>▶ 自动逐步生成</button>'
        f'      <button type="button" class="btn btn-sm" data-sim-step>单步生成 +1 词元</button>'
        f'      <button type="button" class="btn btn-sm" data-sim-reset>重置</button>'
        f"    </div>"
        f"  </div>"
        f'  <div class="sim-workspace">'
        f'    <div class="sim-card">'
        f'      <div class="sim-card-title"><span>当前序列 input_ids（逐词向后拼接）</span><span class="section-hint">示意 ID，演示真实流转</span></div>'
        f'      <div class="token-stream" data-sim-tokens></div>'
        f'      <div class="tok-legend">'
        f'        <span>⬜ 灰底：输入提示（skip_prompt=True 不重复打印）</span>'
        f'        <span>🟩 绿底：模型新生成的正文</span>'
        f'        <span>🟨 黄底：新生成但 special=false 保留的标记</span>'
        f'        <span>🟥 红底划线：结束符 EOS（ID=2，special=true 跳过）</span>'
        f"      </div>"
        f'      <p class="section-hint" style="margin-top:0.75rem;color:var(--ink);" data-sim-step-hint aria-live="polite"></p>'
        f"    </div>"
        f'    <div class="sim-card">'
        f'      <div class="sim-card-title"><span>本步 Top-4 候选词元概率（logits 采样）</span><span class="section-hint">绿条=本步选中</span></div>'
        f'      <div class="prob-list" data-sim-probs></div>'
        f'      <div class="mock-term" data-sim-term></div>'
        f'      <div class="mock-term-meta" data-sim-meta aria-live="polite"></div>'
        f"    </div>"
        f"  </div>"
        f"</div>"
    )


def render_path_sandbox(sb: dict[str, Any]) -> str:
    return (
        f'<div class="sandbox-grid" data-path-sandbox>'
        f'  <div class="sandbox-controls">'
        f'    <div class="sandbox-row"><strong>--load_from</strong>'
        f'      <span>'
        f'        <button type="button" class="seg-btn is-active" data-sb-key="load_from" data-sb-val="./model" aria-pressed="true">./model（原生）</button>'
        f'        <button type="button" class="seg-btn" data-sb-key="load_from" data-sb-val="./minimind-3" aria-pressed="false">./minimind-3（HF 目录）</button>'
        f"      </span></div>"
        f'    <div class="sandbox-row"><strong>--save_dir</strong>'
        f'      <span>'
        f'        <button type="button" class="seg-btn is-active" data-sb-key="save_dir" data-sb-val="out" aria-pressed="true">out（相对路径）</button>'
        f'        <button type="button" class="seg-btn" data-sb-key="save_dir" data-sb-val="D:\\weights" aria-pressed="false">D:\\weights（Windows 绝对路径）</button>'
        f"      </span></div>"
        f'    <div class="sandbox-row"><strong>--weight</strong>'
        f'      <span>'
        f'        <button type="button" class="seg-btn is-active" data-sb-key="weight" data-sb-val="full_sft" aria-pressed="true">full_sft</button>'
        f'        <button type="button" class="seg-btn" data-sb-key="weight" data-sb-val="pretrain" aria-pressed="false">pretrain</button>'
        f"      </span></div>"
        f'    <div class="sandbox-row"><strong>--use_moe</strong>'
        f'      <span>'
        f'        <button type="button" class="seg-btn is-active" data-sb-key="use_moe" data-sb-val="0" aria-pressed="true">0（Dense 63.91M）</button>'
        f'        <button type="button" class="seg-btn" data-sb-key="use_moe" data-sb-val="1" aria-pressed="false">1（MoE 198M-A64M）</button>'
        f"      </span></div>"
        f'    <div class="sandbox-row"><strong>--device</strong>'
        f'      <span>'
        f'        <button type="button" class="seg-btn is-active" data-sb-key="device" data-sb-val="cuda:0" aria-pressed="true">cuda:0（4060 Ti）</button>'
        f'        <button type="button" class="seg-btn" data-sb-key="device" data-sb-val="cpu" aria-pressed="false">cpu</button>'
        f"      </span></div>"
        f"  </div>"
        f'  <div class="sandbox-result" data-sb-box aria-live="polite">'
        f'    <strong data-sb-branch></strong>'
        f'    <div class="sandbox-path" data-sb-path></div>'
        f'    <p style="margin:0;font-size:0.9rem;color:var(--ink-muted);" data-sb-detail></p>'
        f'    <div>{render_copy_chip("eval_llm.py:13-32", "eval_llm.py:13-32")}</div>'
        f"  </div>"
        f"</div>"
    )


def render_predict(pred: dict[str, Any]) -> str:
    correct_count = sum(1 for o in pred["options"] if o.get("correct"))
    if correct_count != 1:
        raise ValueError(f"Predict card must have exactly 1 correct option, got {correct_count}")

    opts_html: list[str] = []
    for opt in pred["options"]:
        correct_attr = "true" if opt.get("correct") else "false"
        opts_html.append(
            f'<button type="button" class="option-btn" data-correct="{correct_attr}" aria-pressed="false">'
            f'{render_inline_text(opt["text"])}'
            f"</button>"
        )
    chip = render_copy_chip(pred["source_ref"], pred["source_ref"]) if pred.get("source_ref") else ""
    return (
        f'<div class="predict-box" data-predict>'
        f'  <div class="predict-title">{esc(pred["title"])}</div>'
        f'  <p class="prose">{render_inline_text(pred["question"])}</p>'
        f'  <div class="option-list">{"".join(opts_html)}</div>'
        f'  <input type="text" class="predict-reason" aria-label="预测理由（可选）" '
        f'placeholder="顺手写一句你的理由（可选，但先想一句印象更深）">'
        f'  <div><button type="button" class="btn btn-primary btn-sm" data-predict-reveal disabled>核对源码实际结果</button></div>'
        f'  <div class="feedback-box" role="status" aria-live="polite">'
        f"    <strong data-predict-verdict></strong> "
        f'    <span>{render_inline_text(pred["explanation"])}</span>'
        f'    <div style="margin-top:0.55rem">{chip}</div>'
        f"  </div>"
        f"</div>"
    )


def render_code_pair(block: dict[str, Any], commit: str) -> str:
    rel_path = block["file"]
    start_line = block["start_line"]
    end_line = block["end_line"]
    raw_lines = extract_repo_lines(rel_path, start_line, end_line)
    hl_lines = highlight_python_lines(raw_lines)
    loc_ref = f"{rel_path}:{start_line}-{end_line}"

    for n in block["notes"]:
        if n["start"] < start_line or n["end"] > end_line or n["start"] > n["end"]:
            raise ValueError(
                f"Note range {n['start']}-{n['end']} outside snippet {loc_ref}"
            )

    code_rows = [
        f'<div class="code-line" data-ln="{ln}"><span class="ln">{ln}</span>'
        f'<span class="lc">{code_html}</span></div>'
        for ln, code_html in hl_lines
    ]

    note_cards = []
    for n in block["notes"]:
        analogy_span = (
            f'<span class="note-analogy">💡 {render_inline_text(n["analogy"])}</span>'
            if n.get("analogy")
            else ""
        )
        note_cards.append(
            f'<button type="button" class="note-card" data-start="{n["start"]}" data-end="{n["end"]}" aria-pressed="false">'
            f'<span class="note-range">L{n["start"]}–L{n["end"]} · {esc(n["title"])}</span>'
            f'<span class="note-body">{render_inline_text(n["explain"])}</span>'
            f"{analogy_span}"
            f"</button>"
        )

    return (
        f'<div class="code-pair" data-code-pair>'
        f'  <div class="code-pair-bar">'
        f'    <span class="code-pair-title">{esc(block["title"])}</span>'
        f'    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.45rem;">'
        f'      <span class="commit-tag">{esc(block["symbol"])} @ {esc(commit)}</span>'
        f"      {render_copy_chip(loc_ref, loc_ref)}"
        f"    </div>"
        f"  </div>"
        f'  <div class="code-pair-body">'
        f'    <div class="code-pane"><div class="code-lines">{"".join(code_rows)}</div></div>'
        f'    <div class="code-notes">{"".join(note_cards)}</div>'
        f"  </div>"
        f"</div>"
    )


def render_experiment(exp: dict[str, Any], sec_id: str) -> str:
    status_cls = "status-pill-tested" if exp.get("test_status_kind") == "tested" else "status-pill-untested"
    meta_items = [
        ("工作目录", render_inline_text(exp["workdir"])),
        ("本章新增依赖", render_inline_text(exp["dependencies"])),
        ("输入样本与权重", render_inline_text(exp["inputs"])),
        ("预期产物", render_inline_text(exp["outputs"])),
        ("验证方法", render_inline_text(exp["verification"])),
        ("当前测试状态", f'<span class="{status_cls}">{esc(exp["test_status"])}</span>'),
    ]
    meta_html = "".join(
        f'<div class="exp-meta-item"><strong>{esc(k)}</strong>{v}</div>'
        for k, v in meta_items
    )

    cmds_html: list[str] = []
    for idx, cmd in enumerate(exp["commands"]):
        cid = f"cmd-{sec_id}-{idx}"
        cmds_html.append(
            f'<div class="cmd-block">'
            f'  <div class="cmd-head">'
            f'    <span>{esc(cmd["title"])}</span>'
            f'    <button type="button" class="btn btn-sm" data-copy-target="{esc(cid)}">'
            f'      <span>复制命令</span><span class="copy-status" aria-live="polite"></span>'
            f"    </button>"
            f"  </div>"
            f'  <pre class="cmd-pre" id="{esc(cid)}">{esc(cmd["code"])}</pre>'
            f'  <div class="cmd-note">{render_inline_text(cmd["note"])}</div>'
            f"</div>"
        )

    trouble_rows = "".join(
        f"<tr><td>{render_inline_text(r['symptom'])}</td>"
        f"<td>{render_inline_text(r['check'])}</td>"
        f"<td>{render_copy_chip(r['ref'], r['ref'])}</td></tr>"
        for r in exp["troubleshooting"]
    )
    trouble_title = exp.get("troubleshooting_title", f"迷你排障表（先查这 {len(exp['troubleshooting'])} 处）")

    return (
        f'<div class="exp-meta-grid">{meta_html}</div>'
        f'{"".join(cmds_html)}'
        f'<h3 style="margin:1.25rem 0 0.45rem;font-size:1.02rem;">{esc(trouble_title)}</h3>'
        f'<div class="table-wrap"><table>'
        f"<thead><tr><th>常见现象 / 报错</th><th>先查哪里 &amp; 怎么修</th><th>源码定位</th></tr></thead>"
        f"<tbody>{trouble_rows}</tbody>"
        f"</table></div>"
    )


def render_quiz(quiz: dict[str, Any], chapter_code: str) -> str:
    items_html: list[str] = []
    for idx, q in enumerate(quiz["questions"]):
        correct_count = sum(1 for o in q["options"] if o.get("correct"))
        if correct_count != 1:
            raise ValueError(f"Quiz question {idx + 1} must have exactly 1 correct option, got {correct_count}")
        opts = []
        for opt in q["options"]:
            c_attr = "true" if opt.get("correct") else "false"
            explain_html = render_inline_text(opt["explain"])
            opts.append(
                f'<button type="button" class="option-btn" data-correct="{c_attr}" '
                f'data-label="{esc(opt["label"])}" data-explain="{esc(explain_html)}" aria-pressed="false">'
                f'<strong>{esc(opt["label"])}.</strong> {render_inline_text(opt["text"])}'
                f"</button>"
            )
        items_html.append(
            f'<div class="quiz-item" data-qtitle="{esc(q["short_title"])}">'
            f'  <div class="quiz-q">{idx + 1}. {render_inline_text(q["question"])}</div>'
            f'  <div class="option-list">{"".join(opts)}</div>'
            f'  <div class="feedback-box" role="status" aria-live="polite"></div>'
            f"</div>"
        )

    oral = quiz["oral_challenge"]
    return (
        f'<div data-quiz data-chapter="{esc(chapter_code)}">'
        f'  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0.6rem;margin-bottom:0.85rem;">'
        f'    <span class="section-hint" data-quiz-score aria-live="polite"></span>'
        f'    <button type="button" class="btn btn-sm" data-quiz-summary-btn>生成可复制自测小结</button>'
        f"  </div>"
        f'  <div class="quiz-grid">{"".join(items_html)}</div>'
        f'  <textarea class="summary-area" data-quiz-summary hidden readonly aria-label="自测结果汇总"></textarea>'
        f'  <div class="oral-box">'
        f"    <strong>口述 / 改参思考题（留到对话里一起验证）：</strong>"
        f'    <p style="margin-top:0.35rem;">{render_inline_text(oral["prompt"])}</p>'
        f'    <details class="fold" style="margin-top:0.6rem;margin-bottom:0;background:#ffffff;">'
        f"      <summary>先自己想 1 分钟，再展开核对思路</summary>"
        f'      <p>{render_inline_text(oral["hint"])}</p>'
        f'      {render_copy_chip(oral["ref"], oral["ref"])}'
        f"    </details>"
        f"  </div>"
        f"</div>"
    )


def render_folds(glossary: list[dict[str, str]], cards: list[dict[str, str]]) -> str:
    g_rows = "".join(
        f"<tr><td><strong>{esc(g['term'])}</strong></td><td>{render_inline_text(g['plain'])}</td><td>{render_inline_text(g['where'])}</td></tr>"
        for g in glossary
    )
    c_items = "".join(
        f"<li><strong>{esc(c['title'])}</strong>：原误解「{render_inline_text(c['myth'])}」 → 实情「{render_inline_text(c['fact'])}」（{render_copy_chip(c['ref'], c['ref'])}）</li>"
        for c in cards
    )
    return (
        f'<details class="fold">'
        f"  <summary>本章术语速查表（默认折叠，共 {len(glossary)} 项）</summary>"
        f'  <div class="table-wrap"><table>'
        f"    <thead><tr><th>术语 / 代码标识</th><th>大白话含义</th><th>本章出现位置</th></tr></thead>"
        f"    <tbody>{g_rows}</tbody>"
        f"  </table></div>"
        f"</details>"
        f'<details class="fold">'
        f"  <summary>知识卡候选清单（验证纠错后可直接喊 AI「导出知识卡」）</summary>"
        f'  <ul style="margin:0;padding-left:1.25rem;">{c_items}</ul>'
        f"</details>"
    )


def build_chapter_html(data: dict[str, Any]) -> str:
    commit = get_git_short_head()
    css = (TEMPLATES_DIR / "base.css").read_text(encoding="utf-8")
    js = (TEMPLATES_DIR / "base.js").read_text(encoding="utf-8")

    seen_ids: set[str] = set()
    for sec in data["sections"]:
        sid = sec["id"]
        if sid in seen_ids:
            raise ValueError(f"Duplicate section id: {sid}")
        seen_ids.add(sid)

    nav_links = "".join(
        f'<a href="#{esc(sec["id"])}">{esc(sec["nav"])}</a>' for sec in data["sections"]
    )

    sections_html: list[str] = []
    for sec in data["sections"]:
        kind = sec["kind"]
        if kind == "stepper":
            body = render_stepper(sec["content"])
        elif kind == "infer_sim":
            body = render_infer_sim(sec["content"])
        elif kind == "path_sandbox":
            body = render_path_sandbox(sec["content"])
        elif kind == "predict":
            body = render_predict(sec["content"])
        elif kind == "code_pairs":
            body = "".join(render_code_pair(b, commit) for b in sec["content"])
        elif kind == "experiment":
            body = render_experiment(sec["content"], sec["id"])
        elif kind == "quiz":
            body = render_quiz(sec["content"], data["code"])
        elif kind == "folds":
            body = render_folds(sec["content"]["glossary"], sec["content"]["cards"])
        else:
            raise ValueError(f"Unknown section kind: {kind}")

        intro = f'<p class="prose">{render_inline_text(sec["intro"])}</p>' if sec.get("intro") else ""
        sections_html.append(
            f'<section class="section" id="{esc(sec["id"])}">'
            f'  <div class="section-head">'
            f'    <h2>{esc(sec["title"])}</h2>'
            f'    <span class="section-hint">{esc(sec.get("hint", ""))}</span>'
            f"  </div>"
            f"  {intro}"
            f"  {body}"
            f"</section>"
        )

    handoff = data["handoff"]
    next_href = handoff.get("next_href", "")
    if next_href and not re.match(r"^\./[A-Za-z0-9_.-]+\.html$", next_href):
        raise ValueError(f"next_href must be a relative ./chapter.html link, got: {next_href}")
    next_link = (
        f'<p style="margin-top:0.65rem;"><a href="{esc(next_href)}">下一章讲义：{esc(handoff["next_label"])}</a></p>'
        if next_href
        else f'<p style="margin-top:0.65rem;color:#065f46;font-weight:600;">下一章预告：{esc(handoff["next_label"])}</p>'
    )
    env_badge = data.get("env_badge", "环境：Windows 11 + RTX 4060 Ti 8GB")

    return f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{esc(data["code"])} · {esc(data["title"])} — MiniMind-3 学习讲义</title>
  <style>
{css}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="topbar-brand">
        <span class="chapter-pill">{esc(data["code"])}</span>
        <span>{esc(data["title"])}</span>
      </div>
      <nav class="topbar-nav" aria-label="章节导航">
        {nav_links}
        <span class="commit-tag" title="源码摘录自当前工作区，基于该 Git 提交">commit {esc(commit)}</span>
      </nav>
    </div>
  </header>

  <main class="page">
    <section class="hero">
      <div class="hero-meta">
        <span class="meta-badge">{esc(data["stage"])}</span>
        <span class="meta-badge">离线单文件讲义</span>
        <span class="meta-badge">{esc(env_badge)}</span>
      </div>
      <h1>{esc(data["code"])}｜{esc(data["title"])}</h1>
      <p class="hero-question">{render_inline_text(data["core_question"])}</p>
      <div class="hero-grid">
        <div class="hero-box">
          <div class="hero-box-label">本章可观察结果</div>
          <p>{render_inline_text(data["observable_outcome"])}</p>
        </div>
        <div class="hero-box">
          <div class="hero-box-label">前置输入</div>
          <p>{render_inline_text(data["prerequisite"])}</p>
        </div>
        <div class="hero-box">
          <div class="hero-box-label">完成验收证据</div>
          <p>{render_inline_text(data["acceptance_evidence"])}</p>
        </div>
      </div>
    </section>

    {"".join(sections_html)}

    <footer class="handoff">
      <h2>本章产出与下一章承接</h2>
      <p>{render_inline_text(handoff["summary"])}</p>
      {next_link}
    </footer>
  </main>

  <script>
{js}
  </script>
</body>
</html>
"""


def load_chapter_module(path: Path) -> dict[str, Any]:
    spec = importlib.util.spec_from_file_location("chapter_spec", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load chapter spec: {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CHAPTER


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python build_chapter.py <path_to_chapter_spec.py>")
        sys.exit(2)
    spec_path = Path(sys.argv[1]).resolve()
    data = load_chapter_module(spec_path)
    out_path = CHAPTERS_OUT_DIR / data["output_filename"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    html_text = build_chapter_html(data)
    out_path.write_text(html_text, encoding="utf-8")
    print(f"Generated: {out_path} ({len(html_text.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
