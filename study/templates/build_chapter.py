"""Build a single self-contained offline HTML study chapter from a chapter spec.

Shared 5 reusable primitives (data-driven, offline file:// safe):
1. stepper      — Main sequence flow + optional collapsible side-branch
2. case_sandbox — Dual/multi-output parameter case sandbox with jump-to-source links
3. infer_sim    — Data-driven autoregressive token/probability/terminal simulator
4. pos_grid     — Position-aligned matrix (for Ch02/Ch03/Ch16 tokens, labels, masks)
5. code_pairs   — Bidirectional source ↔ plain-Chinese notes with anchor keyword validation
Plus: predict, experiment (with per-step evidence capture), quiz (first-attempt trail),
      discussion_notes (living handout updates), folds (glossary & knowledge cards).
"""

from __future__ import annotations

import argparse
import html
import importlib.util
import io
import json
import keyword
import re
import subprocess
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


def extract_repo_lines(
    rel_path: str,
    start_line: int,
    end_line: int,
    anchors: list[tuple[int, str]] | None = None,
) -> list[tuple[int, str]]:
    full_path = REPO_ROOT / rel_path
    if not full_path.exists():
        raise FileNotFoundError(f"Source file not found: {full_path}")
    all_lines = full_path.read_text(encoding="utf-8").splitlines()
    if start_line < 1 or end_line > len(all_lines) or start_line > end_line:
        raise ValueError(
            f"Line range {start_line}-{end_line} out of bounds for {rel_path} (total {len(all_lines)} lines)"
        )
    if anchors:
        for ln, needle in anchors:
            if ln < 1 or ln > len(all_lines):
                raise ValueError(f"Anchor line {ln} out of bounds for {rel_path}")
            if needle not in all_lines[ln - 1]:
                raise ValueError(
                    f"Source anchor mismatch at {rel_path}:{ln}: expected {needle!r} in {all_lines[ln - 1]!r}"
                )
    return [(ln, all_lines[ln - 1]) for ln in range(start_line, end_line + 1)]


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def safe_json_script(obj: Any) -> str:
    """Serialize JSON safely for embedding inside <script type="application/json">."""
    raw = json.dumps(obj, ensure_ascii=False)
    return raw.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")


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
        nodes_html.append(
            f'<button type="button" class="step-node" aria-pressed="false">'
            f'<span class="step-num">{esc(step["badge"])}</span>'
            f'<span class="step-title">{esc(step["title"])}</span>'
            f'<span class="step-sub">{esc(step["short"])}</span>'
            f"</button>"
        )

        file_chips = " ".join(
            render_copy_chip(f["label"], f["copy"]) for f in step.get("files", [])
        )
        analogy_html = (
            f'  <div class="analogy-strip">'
            f'    <span class="analogy-label">💡 类比 / 例子</span>'
            f'    <span>{render_inline_text(step["analogy"])}</span>'
            f"  </div>"
            if step.get("analogy")
            else ""
        )
        micro_html = ""
        if step.get("microscope"):
            mlabel = step.get("microscope_label", "数据样例")
            micro_html = (
                f'  <div class="microscope-strip">'
                f'    <span class="microscope-label">🔬 {esc(mlabel)}</span>'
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

    side_html = ""
    if stepper.get("side_branch"):
        sb = stepper["side_branch"]
        sb_chips = " ".join(render_copy_chip(f["label"], f["copy"]) for f in sb.get("files", []))
        side_html = (
            f'<details class="side-branch">'
            f'  <summary>{esc(sb["summary"])}</summary>'
            f'  <p class="prose">{render_inline_text(sb["detail"])}</p>'
            f'  <div style="margin-top:0.5rem;">{sb_chips}</div>'
            f"</details>"
        )

    return (
        f"<div data-stepper>"
        f'  <div class="stepper-progress-wrap" aria-hidden="true"><div class="stepper-progress-fill" data-step-progress></div></div>'
        f'  <div class="stepper-track">{"".join(nodes_html)}</div>'
        f'  {"".join(panels_html)}'
        f'  <div class="stepper-controls">'
        f'    <span class="section-hint" data-step-counter aria-live="polite">第 1 / {len(steps)} 步</span>'
        f'    <div style="display:flex;gap:0.45rem;">'
        f'      <button type="button" class="btn btn-sm" data-step-prev disabled>上一步</button>'
        f'      <button type="button" class="btn btn-sm btn-primary" data-step-next>下一步</button>'
        f"    </div>"
        f"  </div>"
        f"  {side_html}"
        f"</div>"
    )


def render_case_sandbox(sb: dict[str, Any]) -> str:
    cases = sb["cases"]
    tabs = "".join(
        f'<button type="button" class="seg-btn{" is-active" if i == 0 else ""}" '
        f'data-case-idx="{i}" aria-pressed="{"true" if i == 0 else "false"}">{esc(c["tab"])}</button>'
        for i, c in enumerate(cases)
    )
    predict_html = render_predict(sb["lead_predict"]) if sb.get("lead_predict") else ""
    return (
        f"{predict_html}"
        f'<div style="margin-top:{("1.15rem" if predict_html else "0")};" data-case-sandbox>'
        f'  <script type="application/json">{safe_json_script(cases)}</script>'
        f'  <div class="case-tabs" role="group" aria-label="参数组合案例">{tabs}</div>'
        f'  <div class="case-stage">'
        f'    <div class="case-input-bar">'
        f'      <span data-case-input></span>'
        f'      <span class="section-hint" data-case-guess-prompt></span>'
        f"    </div>"
        f'    <button type="button" class="btn btn-sm btn-primary" data-case-reveal hidden>先心里猜一遍，再点此揭晓两栏结果</button>'
        f'    <div class="case-outputs" data-case-outputs aria-live="polite"></div>'
        f"  </div>"
        f"</div>"
    )


def render_infer_sim(sim: dict[str, Any]) -> str:
    scenarios = sim["scenarios"]
    tabs = "".join(
        f'<button type="button" class="seg-btn{" is-active" if i == 0 else ""}" '
        f'data-sim-scenario="{esc(k)}" aria-pressed="{"true" if i == 0 else "false"}">{esc(v["label"])}</button>'
        for i, (k, v) in enumerate(scenarios.items())
    )
    legend = "".join(f"<span>{esc(item)}</span>" for item in sim.get("legend", []))
    return (
        f'<div class="sim-shell" data-infer-sim>'
        f'  <script type="application/json">{safe_json_script(sim)}</script>'
        f'  <div class="sim-toolbar">'
        f'    <div class="sim-toggles"><span class="toggle-group">切换模式：{tabs}</span></div>'
        f'    <div style="display:flex;flex-wrap:wrap;gap:0.45rem;">'
        f'      <button type="button" class="btn btn-sm btn-primary" data-sim-step>单步生成 +1 词元</button>'
        f'      <button type="button" class="btn btn-sm" data-sim-all>直接看完整结果</button>'
        f'      <button type="button" class="btn btn-sm" data-sim-reset>重置</button>'
        f"    </div>"
        f"  </div>"
        f'  <div class="sim-workspace">'
        f'    <div class="sim-card">'
        f'      <div class="sim-card-title"><span>输入序列 + 逐步追加的新词元</span><span class="section-hint">仅展示真实标记 ID</span></div>'
        f'      <div class="token-stream" data-sim-tokens></div>'
        f'      <div class="tok-legend">{legend}</div>'
        f'      <p class="section-hint" style="margin-top:0.7rem;color:var(--ink);" data-sim-note aria-live="polite"></p>'
        f"    </div>"
        f'    <div class="sim-card">'
        f'      <div class="sim-card-title"><span>本步 Top-4 候选概率（教学示例）</span><span class="section-hint">真实抽样可命中非最高分项</span></div>'
        f'      <div class="prob-list" data-sim-probs></div>'
        f'      <div class="mock-term" data-sim-term></div>'
        f'      <div class="mock-term-meta" data-sim-meta aria-live="polite"></div>'
        f"    </div>"
        f"  </div>"
        f"</div>"
    )


def render_pos_grid(grid: dict[str, Any]) -> str:
    cols = grid["columns"]
    header = "<tr><th>位置 / 行</th>" + "".join(f"<th>{esc(str(c))}</th>" for c in cols) + "</tr>"
    rows_html = []
    for row in grid["rows"]:
        cells = []
        for cell in row["cells"]:
            if isinstance(cell, dict):
                cls = f' class="pos-cell-{esc(cell.get("state", "active"))}"' if cell.get("state") else ""
                cells.append(f"<td{cls}>{esc(str(cell['text']))}</td>")
            else:
                cells.append(f"<td>{esc(str(cell))}</td>")
        rows_html.append(f"<tr><td>{esc(row['label'])}</td>{''.join(cells)}</tr>")
    return f'<div class="pos-grid-wrap"><table class="pos-grid"><thead>{header}</thead><tbody>{"".join(rows_html)}</tbody></table></div>'


def render_predict(pred: dict[str, Any]) -> str:
    correct_count = sum(1 for o in pred["options"] if o.get("correct"))
    if correct_count != 1:
        raise ValueError(f"Predict card must have exactly 1 correct option, got {correct_count}")

    opts_html: list[str] = []
    for idx, opt in enumerate(pred["options"]):
        correct_attr = "true" if opt.get("correct") else "false"
        lbl = opt.get("label") or chr(65 + idx)
        opts_html.append(
            f'<button type="button" class="option-btn" data-correct="{correct_attr}" '
            f'data-label="{esc(lbl)}" aria-pressed="false">'
            f'{render_inline_text(opt["text"])}'
            f"</button>"
        )
    jump_or_chip = ""
    if pred.get("jump"):
        jump_or_chip = f'<button type="button" class="jump-chip" data-jump-code="{esc(pred["jump"])}">跳到本页源码 {esc(pred["source_ref"])}</button>'
    elif pred.get("source_ref"):
        jump_or_chip = render_copy_chip(pred["source_ref"], pred["source_ref"])
    return (
        f'<div class="predict-box" data-predict data-predict-title="{esc(pred["title"])}" data-predict-ref="{esc(pred.get("source_ref", ""))}">'
        f'  <div class="predict-title">{esc(pred["title"])}</div>'
        f'  <p class="prose">{render_inline_text(pred["question"])}</p>'
        f'  <div class="option-list">{"".join(opts_html)}</div>'
        f'  <input type="text" class="predict-reason" aria-label="预测理由（可选）" '
        f'placeholder="顺手写一句你的理由（可选；会一并带进文末复盘摘要）">'
        f'  <div><button type="button" class="btn btn-primary btn-sm" data-predict-reveal disabled>核对源码实际结果</button></div>'
        f'  <div class="feedback-box" role="status" aria-live="polite">'
        f"    <strong data-predict-verdict></strong> "
        f'    <span>{render_inline_text(pred["explanation"])}</span>'
        f'    <div style="margin-top:0.55rem">{jump_or_chip}</div>'
        f"  </div>"
        f"</div>"
    )


def render_code_pair(block: dict[str, Any], commit: str) -> str:
    rel_path = block["file"]
    start_line = block["start_line"]
    end_line = block["end_line"]
    pair_id = block["id"]
    raw_lines = extract_repo_lines(rel_path, start_line, end_line, anchors=block.get("anchors"))
    hl_lines = highlight_python_lines(raw_lines)
    loc_ref = f"{rel_path}:{start_line}-{end_line}"

    annotated_starts: set[int] = set()
    for n in block["notes"]:
        if n["start"] < start_line or n["end"] > end_line or n["start"] > n["end"]:
            raise ValueError(f"Note range {n['start']}-{n['end']} outside snippet {loc_ref}")
        annotated_starts.add(n["start"])

    code_rows = []
    for ln, code_html in hl_lines:
        if ln in annotated_starts:
            ln_html = f'<button type="button" class="ln-btn" data-ln="{ln}" title="点击定位右侧对应讲解">{ln}</button>'
        else:
            ln_html = f'<span class="ln">{ln}</span>'
        code_rows.append(
            f'<div class="code-line" data-ln="{ln}">{ln_html}<span class="lc">{code_html}</span></div>'
        )

    note_blocks = []
    for n in block["notes"]:
        inline_analogy = (
            f'<span class="note-analogy">💡 {render_inline_text(n["analogy"])}</span>'
            if n.get("analogy") and not n.get("fold_analogy")
            else ""
        )
        fold_analogy = (
            f'<details class="note-fold"><summary>💡 展开生活类比</summary><p>{render_inline_text(n["analogy"])}</p></details>'
            if n.get("analogy") and n.get("fold_analogy")
            else ""
        )
        note_blocks.append(
            f'<button type="button" class="note-card" data-start="{n["start"]}" data-end="{n["end"]}" aria-pressed="false">'
            f'<span class="note-range">L{n["start"]}–L{n["end"]} · {esc(n["title"])}</span>'
            f'<span class="note-body">{render_inline_text(n["explain"])}</span>'
            f"{inline_analogy}"
            f"</button>"
            f"{fold_analogy}"
        )

    return (
        f'<div class="code-pair" id="{esc(pair_id)}" data-code-pair>'
        f'  <div class="code-pair-bar">'
        f'    <span class="code-pair-title">{esc(block["title"])}</span>'
        f'    <div style="display:flex;flex-wrap:wrap;align-items:center;gap:0.45rem;">'
        f'      <span class="commit-tag">{esc(block["symbol"])} @ {esc(commit)}</span>'
        f"      {render_copy_chip(loc_ref, loc_ref)}"
        f"    </div>"
        f"  </div>"
        f'  <div class="code-pair-body">'
        f'    <div class="code-pane"><div class="code-lines">{"".join(code_rows)}</div></div>'
        f'    <div class="code-notes">{"".join(note_blocks)}</div>'
        f"  </div>"
        f"</div>"
    )


def render_experiment(exp: dict[str, Any], sec_id: str, chapter_code: str) -> str:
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
        if cmd.get("subcommands"):
            sub_rows = []
            for s_idx, sub in enumerate(cmd["subcommands"]):
                scid = f"{cid}-s{s_idx}"
                sub_rows.append(
                    f'<div class="subcmd-row">'
                    f'  <pre class="subcmd-code" id="{esc(scid)}">{esc(sub)}</pre>'
                    f'  <button type="button" class="btn btn-sm" data-copy-target="{esc(scid)}">'
                    f'    <span>复制</span><span class="copy-status" aria-live="polite"></span>'
                    f"  </button>"
                    f"</div>"
                )
            cmd_col = f'<div class="subcmd-list">{"".join(sub_rows)}</div>'
            full_code = "\n".join(cmd["subcommands"])
            group_copy_btn = (
                f'<button type="button" class="btn btn-sm" data-copy="{esc(full_code)}">'
                f'<span>整组复制</span><span class="copy-status" aria-live="polite"></span>'
                f"</button>"
            )
        else:
            cmd_col = f'<pre class="cmd-pre" id="{esc(cid)}">{esc(cmd["code"])}</pre>'
            group_copy_btn = (
                f'<button type="button" class="btn btn-sm" data-copy-target="{esc(cid)}">'
                f'<span>复制完整命令</span><span class="copy-status" aria-live="polite"></span>'
                f"</button>"
            )

        placeholder = cmd.get("log_placeholder", "把终端关键输出、版本号或速度贴在这里（可选）")
        cmds_html.append(
            f'<div class="exp-step" data-step-title="{esc(cmd["title"])}">'
            f'  <div class="exp-step-head">'
            f'    <label class="exp-step-check"><input type="checkbox" class="exp-step-cb"><span>{esc(cmd["title"])}</span></label>'
            f"    {group_copy_btn}"
            f"  </div>"
            f'  <div class="exp-step-body">'
            f'    <div class="exp-cmd-col">{cmd_col}</div>'
            f'    <div class="exp-side">'
            f'      <div class="exp-side-label">👀 成功时看哪里</div>'
            f'      <div>{render_inline_text(cmd["note"])}</div>'
            f'      <div class="exp-side-label">📋 实测输出留证（留空导出为“待实测”）</div>'
            f'      <textarea class="exp-log-input" aria-label="{esc(cmd["title"])} 实测记录" placeholder="{esc(placeholder)}"></textarea>'
            f"    </div>"
            f"  </div>"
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
        f'<div class="evidence-bar">'
        f'  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0.6rem;">'
        f'    <span class="section-hint">跑完后一键汇总各步实测记录，直接贴进 <code>study/学习进度.md</code> 或发给 AI 验收。</span>'
        f'    <button type="button" class="btn btn-sm btn-primary" data-evidence-export data-chapter="{esc(chapter_code)}">📋 生成实验留证 Markdown</button>'
        f"  </div>"
        f'  <textarea class="summary-area" data-evidence-out hidden readonly aria-label="实验留证 Markdown"></textarea>'
        f"</div>"
        f'<h3 style="margin:1.35rem 0 0.45rem;font-size:1rem;">{esc(trouble_title)}</h3>'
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
            f'<div class="quiz-item" data-qtitle="{esc(q["short_title"])}" data-qref="{esc(q.get("ref", ""))}">'
            f'  <div class="quiz-q">{idx + 1}. {render_inline_text(q["question"])}</div>'
            f'  <div class="option-list">{"".join(opts)}</div>'
            f'  <div class="feedback-box" role="status" aria-live="polite"></div>'
            f"</div>"
        )

    oral = quiz["oral_challenge"]
    oral_jump = (
        f'<button type="button" class="jump-chip" data-jump-code="{esc(oral["jump"])}">跳到本页源码 {esc(oral["ref"])}</button>'
        if oral.get("jump")
        else render_copy_chip(oral["ref"], oral["ref"])
    )
    return (
        f'<div data-quiz data-chapter="{esc(chapter_code)}">'
        f'  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0.6rem;margin-bottom:0.85rem;">'
        f'    <span class="section-hint" data-quiz-score aria-live="polite"></span>'
        f'    <button type="button" class="btn btn-sm" data-quiz-summary-btn>生成自测与纠错小结</button>'
        f"  </div>"
        f'  <div class="quiz-grid">{"".join(items_html)}</div>'
        f'  <textarea class="summary-area" data-quiz-summary hidden readonly aria-label="自测与纠错小结"></textarea>'
        f'  <div class="oral-box">'
        f"    <strong>🗣️ 口述 / 改参思考题（留到对话里一起验证）：</strong>"
        f'    <p style="margin-top:0.35rem;">{render_inline_text(oral["prompt"])}</p>'
        f'    <details class="fold" style="margin-top:0.6rem;margin-bottom:0;">'
        f"      <summary>先自己想 1 分钟，再展开核对思路</summary>"
        f'      <p>{render_inline_text(oral["hint"])}</p>'
        f"      {oral_jump}"
        f"    </details>"
        f"  </div>"
        f"</div>"
    )


def render_discussion_notes(notes: list[dict[str, str]]) -> str:
    if not notes:
        return '<p class="prose">本章尚无额外追问补充；后续讨论中澄清的易混点与反例会随时回写到这里，方便日后复习。</p>'
    items = []
    for n in notes:
        jump_or_chip = (
            f'<button type="button" class="jump-chip" data-jump-code="{esc(n["jump"])}">跳到本页源码 {esc(n["ref"])}</button>'
            if n.get("jump")
            else (render_copy_chip(n["ref"], n["ref"]) if n.get("ref") else "")
        )
        items.append(
            f'<div class="discussion-item">'
            f'  <div class="discussion-q">{esc(n["q"])}</div>'
            f'  <div class="discussion-a">{render_inline_text(n["a"])}</div>'
            f'  <div style="margin-top:0.45rem;">{jump_or_chip}</div>'
            f"</div>"
        )
    return f'<div class="discussion-list">{"".join(items)}</div>'


def render_folds(glossary: list[dict[str, str]], cards: list[dict[str, str]]) -> str:
    g_rows = "".join(
        f"<tr><td><strong>{esc(g['term'])}</strong></td><td>{render_inline_text(g['plain'])}</td><td>{render_inline_text(g['where'])}</td></tr>"
        for g in glossary
    )
    c_items = "".join(
        f"<li style='margin-bottom:0.55rem;'><strong>{esc(c['title'])}</strong><br>"
        f"原误解：{render_inline_text(c['myth'])}<br>"
        f"真实条件：{render_inline_text(c['fact'])}<br>"
        f"最小反例：{render_inline_text(c['counterexample'])}（{render_copy_chip(c['ref'], c['ref'])}）</li>"
        for c in cards
    )
    return (
        f'<details class="fold">'
        f"  <summary>📖 本章术语速查表（默认折叠，共 {len(glossary)} 项）</summary>"
        f'  <div class="table-wrap"><table>'
        f"    <thead><tr><th>术语 / 代码标识</th><th>大白话含义</th><th>出现位置</th></tr></thead>"
        f"    <tbody>{g_rows}</tbody>"
        f"  </table></div>"
        f"</details>"
        f'<details class="fold">'
        f"  <summary>🃏 知识卡候选清单（含最小反例；经实操确认后可喊 AI「导出知识卡」）</summary>"
        f'  <ul style="margin:0;padding-left:1.25rem;">{c_items}</ul>'
        f"</details>"
    )


def build_chapter_html(data: dict[str, Any], css_path: Path | None = None) -> str:
    commit = get_git_short_head()
    css = (css_path or (TEMPLATES_DIR / "base.css")).read_text(encoding="utf-8")
    js = (TEMPLATES_DIR / "base.js").read_text(encoding="utf-8")

    seen_ids: set[str] = set()
    for sec in data["sections"]:
        sid = sec["id"]
        if sid in seen_ids:
            raise ValueError(f"Duplicate section id: {sid}")
        seen_ids.add(sid)

    toc_items = "".join(
        f'<li><a class="toc-link" data-toc-id="{esc(sec["id"])}" href="#{esc(sec["id"])}">{esc(sec["nav"])}</a></li>'
        for sec in data["sections"]
    )
    quick_pills = "".join(
        f'<a class="quick-pill" href="#{esc(q["target"])}">{esc(q["label"])}</a>'
        for q in data.get("quick_review", [])
    )

    sections_html: list[str] = []
    for sec in data["sections"]:
        kind = sec["kind"]
        if kind == "stepper":
            body = render_stepper(sec["content"])
        elif kind == "case_sandbox":
            body = render_case_sandbox(sec["content"])
        elif kind == "infer_sim":
            body = render_infer_sim(sec["content"])
        elif kind == "pos_grid":
            body = render_pos_grid(sec["content"])
        elif kind == "predict":
            body = render_predict(sec["content"])
        elif kind == "code_pairs":
            body = "".join(render_code_pair(b, commit) for b in sec["content"])
        elif kind == "experiment":
            body = render_experiment(sec["content"], sec["id"], data["code"])
        elif kind == "quiz":
            body = render_quiz(sec["content"], data["code"])
        elif kind == "discussion_notes":
            body = render_discussion_notes(sec["content"])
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
        else f'<p style="margin-top:0.65rem;font-weight:600;color:var(--ink);">下一章预告：{esc(handoff["next_label"])}</p>'
    )
    env_badge = data.get("env_badge", "环境：Windows 11 + RTX 4060 Ti 8GB")
    hero_boxes = "".join(
        f'<div class="hero-box"><div class="hero-box-label">{esc(b["label"])}</div><p>{render_inline_text(b["text"])}</p></div>'
        for b in data["hero_boxes"]
    )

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
        <button type="button" class="btn btn-sm" data-toc-toggle aria-expanded="false" aria-controls="chapter-toc">
          <span>📑</span>
          <span data-toc-btn-label>本章目录</span>
          <span class="section-hint" data-toc-progress>1 / {len(data["sections"])}</span>
        </button>
        <span class="chapter-pill">{esc(data["code"])}</span>
        <span>{esc(data["title"])}</span>
      </div>
      <div class="topbar-actions" aria-label="快速复习入口">
        {quick_pills}
        <span class="commit-tag" title="源码摘录自当前工作区，基于该 Git 提交">commit {esc(commit)}</span>
      </div>
    </div>
  </header>

  <div class="shell">
    <aside class="toc-rail" id="chapter-toc" aria-label="本章目录">
      <div class="toc-head">
        <span>本章目录</span>
        <button type="button" class="btn btn-sm" data-toc-toggle aria-expanded="false" aria-controls="chapter-toc">收起</button>
      </div>
      <ul class="toc-list">{toc_items}</ul>
    </aside>

    <main class="main-col">
      <section class="hero">
        <div class="hero-meta">
          <span class="meta-badge">{esc(data["stage"])}</span>
          <span class="meta-badge">离线单文件讲义</span>
          <span class="meta-badge">{esc(env_badge)}</span>
        </div>
        <h1>{esc(data["code"])}｜{esc(data["title"])}</h1>
        <p class="hero-question">{render_inline_text(data["core_question"])}</p>
        <div class="hero-grid">{hero_boxes}</div>
      </section>

      {"".join(sections_html)}

      <footer class="handoff">
        <h2>🚀 本章产出与下一章承接</h2>
        <p class="prose">{render_inline_text(handoff["summary"])}</p>
        {next_link}
      </footer>
    </main>
  </div>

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
    parser = argparse.ArgumentParser(description="Build offline HTML study chapter.")
    parser.add_argument("spec", help="Path to chapter spec .py file")
    parser.add_argument("--css", default=None, help="Optional custom CSS stylesheet path")
    parser.add_argument("--out", default=None, help="Optional custom output filename inside study/chapters/")
    args = parser.parse_args()

    spec_path = Path(args.spec).resolve()
    data = load_chapter_module(spec_path)
    out_path = CHAPTERS_OUT_DIR / (args.out or data["output_filename"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    css_path = Path(args.css).resolve() if args.css else None
    html_text = build_chapter_html(data, css_path=css_path)
    out_path.write_text(html_text, encoding="utf-8")
    print(f"Generated: {out_path} ({len(html_text.encode('utf-8'))} bytes)")


if __name__ == "__main__":
    main()
