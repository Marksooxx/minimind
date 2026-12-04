/* MiniMind-3 Study Workbook — Pure Data-Driven Offline Runtime
 * Zero hardcoded chapter content, zero network calls, zero localStorage dependency.
 */
(function () {
  "use strict";

  function escHtml(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  }

  /* 1. Safe Clipboard Copy (Per-Button Timer + Clean Manual Fallback) */
  var copyTimers = new WeakMap();
  var fallbackBoxes = new WeakMap();

  function clearFallback(btn) {
    var oldBox = fallbackBoxes.get(btn);
    if (oldBox && oldBox.parentNode) oldBox.parentNode.removeChild(oldBox);
    fallbackBoxes.delete(btn);
  }

  function handleCopy(btn) {
    var text = btn.getAttribute("data-copy") || "";
    var targetId = btn.getAttribute("data-copy-target");
    if (!text && targetId) {
      var targetEl = document.getElementById(targetId);
      if (targetEl) text = targetEl.textContent || targetEl.value || "";
    }
    var statusEl = btn.querySelector(".copy-status");
    var prevTimer = copyTimers.get(btn);
    if (prevTimer) {
      clearTimeout(prevTimer);
      copyTimers.delete(btn);
    }

    function showManualFallback() {
      clearFallback(btn);
      if (statusEl) statusEl.textContent = "请按 Ctrl+C 手动复制";
      var box = document.createElement("div");
      box.className = "fallback-copy-box";
      box.textContent = "浏览器限制自动写入剪贴板，已为你选中内容，请按 Ctrl+C 复制：";
      var ta = document.createElement("textarea");
      ta.rows = Math.min(6, Math.max(2, text.split("\n").length));
      ta.readOnly = true;
      ta.setAttribute("aria-label", "手动复制内容框");
      ta.value = text;
      box.appendChild(ta);
      var anchor = btn.closest(".exp-step, .subcmd-row") || btn.parentElement;
      if (anchor && anchor.parentNode) {
        anchor.parentNode.insertBefore(box, anchor.nextSibling);
      } else {
        document.body.appendChild(box);
      }
      fallbackBoxes.set(btn, box);
      ta.focus();
      ta.select();
    }

    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      navigator.clipboard.writeText(text).then(function () {
        clearFallback(btn);
        if (statusEl) {
          statusEl.textContent = "已复制";
          var tid = setTimeout(function () {
            statusEl.textContent = "";
            copyTimers.delete(btn);
          }, 2000);
          copyTimers.set(btn, tid);
        }
      }).catch(showManualFallback);
    } else {
      showManualFallback();
    }
  }

  function setOptionTag(opt, tagText) {
    var tag = opt.querySelector(".option-tag");
    if (!tagText) {
      if (tag) tag.remove();
      return;
    }
    if (!tag) {
      tag = document.createElement("span");
      tag.className = "option-tag";
      opt.appendChild(tag);
    }
    tag.textContent = tagText;
  }

  /* 2. Collapsible Left TOC (Default Collapsed) + Active-Section Tracker */
  var shellEl = document.querySelector(".shell");
  var tocToggleBtns = Array.prototype.slice.call(document.querySelectorAll("[data-toc-toggle]"));
  var tocRail = document.querySelector(".toc-rail");
  var tocLinks = tocRail ? Array.prototype.slice.call(tocRail.querySelectorAll(".toc-link[data-toc-id]")) : [];
  var tocCounters = Array.prototype.slice.call(document.querySelectorAll("[data-toc-progress]"));
  var sections = Array.prototype.slice.call(document.querySelectorAll("section.section[id]"));

  function setTocOpen(open) {
    if (!shellEl) return;
    shellEl.classList.toggle("is-toc-open", open);
    tocToggleBtns.forEach(function (btn) {
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      var labelEl = btn.querySelector("[data-toc-btn-label]");
      if (labelEl) labelEl.textContent = open ? "收起目录" : "本章目录";
    });
  }

  tocToggleBtns.forEach(function (btn) {
    btn.addEventListener("click", function () {
      var isOpen = shellEl && shellEl.classList.contains("is-toc-open");
      setTocOpen(!isOpen);
    });
  });

  tocLinks.forEach(function (a) {
    a.addEventListener("click", function () {
      if (window.innerWidth <= 1180) setTocOpen(false);
    });
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && shellEl && shellEl.classList.contains("is-toc-open")) {
      setTocOpen(false);
    }
  });

  function setActiveToc(secId) {
    var idxFound = -1;
    tocLinks.forEach(function (a, i) {
      var hit = a.getAttribute("data-toc-id") === secId;
      a.classList.toggle("is-active", hit);
      if (hit) idxFound = i;
    });
    if (idxFound >= 0) {
      var txt = (idxFound + 1) + " / " + tocLinks.length;
      tocCounters.forEach(function (el) { el.textContent = txt; });
    }
  }

  if ("IntersectionObserver" in window && sections.length > 0) {
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) setActiveToc(entry.target.id);
      });
    }, { rootMargin: "-15% 0px -65% 0px", threshold: 0 });
    sections.forEach(function (s) { observer.observe(s); });
  }
  if (sections.length > 0) setActiveToc(sections[0].id);

  /* 3. Jump-to-Source-Line Helper (Works from Sandbox, Quiz, Quick Review) */
  var codePairsById = {};

  function jumpToCode(targetSpec) {
    var parts = String(targetSpec || "").split(":");
    var pairId = parts[0];
    var targetLine = parseInt(parts[1], 10);
    var api = codePairsById[pairId];
    if (!api) return;
    api.el.scrollIntoView({ behavior: "smooth", block: "start" });
    if (!isNaN(targetLine)) {
      api.selectByLine(targetLine, false);
    }
  }

  document.addEventListener("click", function (e) {
    var copyBtn = e.target.closest("[data-copy], [data-copy-target]");
    if (copyBtn) {
      handleCopy(copyBtn);
      return;
    }
    var jumpBtn = e.target.closest("[data-jump-code]");
    if (jumpBtn) {
      jumpToCode(jumpBtn.getAttribute("data-jump-code"));
    }
  });

  /* 4. Flow Stepper (Main Sequence Only — No Auto-Play) */
  document.querySelectorAll("[data-stepper]").forEach(function (root) {
    var nodes = Array.prototype.slice.call(root.querySelectorAll(".step-node"));
    var panels = Array.prototype.slice.call(root.querySelectorAll(".stepper-panel[data-step-idx]"));
    var prevBtn = root.querySelector("[data-step-prev]");
    var nextBtn = root.querySelector("[data-step-next]");
    var counterEl = root.querySelector("[data-step-counter]");
    var progressFill = root.querySelector("[data-step-progress]");
    var current = 0;

    function activate(idx) {
      if (idx < 0 || idx >= nodes.length) return;
      current = idx;
      nodes.forEach(function (n, i) {
        var active = i === idx;
        n.classList.toggle("is-active", active);
        n.setAttribute("aria-pressed", active ? "true" : "false");
      });
      panels.forEach(function (p, i) { p.hidden = i !== idx; });
      if (prevBtn) prevBtn.disabled = idx === 0;
      if (nextBtn) nextBtn.disabled = idx === nodes.length - 1;
      if (progressFill) progressFill.style.width = (((idx + 1) / nodes.length) * 100).toFixed(1) + "%";
      if (counterEl) counterEl.textContent = "第 " + (idx + 1) + " / " + nodes.length + " 步";
    }

    nodes.forEach(function (n, i) {
      n.addEventListener("click", function () { activate(i); });
    });
    if (prevBtn) prevBtn.addEventListener("click", function () { activate(current - 1); });
    if (nextBtn) nextBtn.addEventListener("click", function () { activate(current + 1); });
    activate(0);
  });

  /* 5. Data-Driven Dual-Branch Case Sandbox */
  document.querySelectorAll("[data-case-sandbox]").forEach(function (root) {
    var dataEl = root.querySelector('script[type="application/json"]');
    if (!dataEl) return;
    var cases = JSON.parse(dataEl.textContent || "[]");
    var tabBtns = Array.prototype.slice.call(root.querySelectorAll("[data-case-idx]"));
    var inputEl = root.querySelector("[data-case-input]");
    var guessPromptEl = root.querySelector("[data-case-guess-prompt]");
    var revealBtn = root.querySelector("[data-case-reveal]");
    var outputsEl = root.querySelector("[data-case-outputs]");
    var activeIdx = 0;

    function renderOutputs(c) {
      var html = "";
      c.outputs.forEach(function (o) {
        var dangerCls = o.danger ? " is-danger" : "";
        var jumpHtml = o.jump
          ? '<button type="button" class="jump-chip" data-jump-code="' + escHtml(o.jump) + '">跳到本页源码 ' + escHtml(o.ref) + "</button>"
          : (o.ref ? '<button type="button" class="copy-chip" data-copy="' + escHtml(o.ref) + '"><span>' + escHtml(o.ref) + '</span><span class="copy-status" aria-live="polite"></span></button>' : "");
        html += '<div class="case-out-card' + dangerCls + '">'
          + '<div class="case-out-label">' + escHtml(o.label) + "</div>"
          + '<div class="case-out-verdict">' + escHtml(o.verdict) + "</div>"
          + '<div class="case-out-expr">' + escHtml(o.expr) + "</div>"
          + '<div class="case-out-explain">' + escHtml(o.explain) + "</div>"
          + "<div>" + jumpHtml + "</div>"
          + "</div>";
      });
      if (outputsEl) {
        outputsEl.innerHTML = html;
        outputsEl.hidden = false;
      }
    }

    function selectCase(idx, autoReveal) {
      activeIdx = idx;
      var c = cases[idx];
      if (!c) return;
      tabBtns.forEach(function (b, i) {
        b.classList.toggle("is-active", i === idx);
        b.setAttribute("aria-pressed", i === idx ? "true" : "false");
      });
      if (inputEl) inputEl.textContent = c.command;
      if (guessPromptEl) guessPromptEl.textContent = c.guess_prompt || "";
      if (autoReveal) {
        renderOutputs(c);
        if (revealBtn) revealBtn.hidden = true;
      } else {
        if (outputsEl) {
          outputsEl.hidden = true;
          outputsEl.innerHTML = "";
        }
        if (revealBtn) revealBtn.hidden = false;
      }
    }

    tabBtns.forEach(function (b, i) {
      b.addEventListener("click", function () { selectCase(i, false); });
    });
    if (revealBtn) {
      revealBtn.addEventListener("click", function () {
        renderOutputs(cases[activeIdx]);
        revealBtn.hidden = true;
      });
    }
    selectCase(0, true);
  });

  /* 6. Data-Driven Autoregressive Simulator */
  document.querySelectorAll("[data-infer-sim]").forEach(function (root) {
    var dataEl = root.querySelector('script[type="application/json"]');
    if (!dataEl) return;
    var cfg = JSON.parse(dataEl.textContent || "{}");
    var scenarios = cfg.scenarios || {};
    var scenarioKeys = Object.keys(scenarios);
    var activeKey = scenarioKeys[0] || "";
    var stepIdx = 0;

    var tabBtns = Array.prototype.slice.call(root.querySelectorAll("[data-sim-scenario]"));
    var tokenStream = root.querySelector("[data-sim-tokens]");
    var probList = root.querySelector("[data-sim-probs]");
    var termEl = root.querySelector("[data-sim-term]");
    var metaEl = root.querySelector("[data-sim-meta]");
    var noteEl = root.querySelector("[data-sim-note]");
    var stepBtn = root.querySelector("[data-sim-step]");
    var allBtn = root.querySelector("[data-sim-all]");
    var resetBtn = root.querySelector("[data-sim-reset]");

    function render() {
      var sc = scenarios[activeKey];
      if (!sc) return;
      var tokHtml = "";
      sc.prompt_tokens.forEach(function (tk) {
        var sub = tk.sub ? '<span class="tok-chip-id">' + escHtml(tk.sub) + "</span>" : "";
        tokHtml += '<span class="tok-chip ' + escHtml(tk.cls || "is-prompt") + '"><span>' + escHtml(tk.t) + "</span>" + sub + "</span>";
      });
      var outText = "";
      for (var i = 0; i < stepIdx; i++) {
        var pk = sc.steps[i].pick;
        var psub = pk.sub ? '<span class="tok-chip-id">' + escHtml(pk.sub) + "</span>" : "";
        tokHtml += '<span class="tok-chip ' + escHtml(pk.cls || "is-gen") + '"><span>' + escHtml(pk.t) + "</span>" + psub + "</span>";
        outText += pk.show || "";
      }
      if (tokenStream) tokenStream.innerHTML = tokHtml;

      if (probList) {
        if (stepIdx === 0) {
          probList.innerHTML = '<div class="section-hint">' + escHtml(sc.initial_hint || "点击「单步生成 +1 词元」观察本步采样结果。") + "</div>";
        } else {
          var curStep = sc.steps[stepIdx - 1];
          var rows = "";
          curStep.cands.forEach(function (c) {
            rows += '<div class="prob-row' + (c.picked ? " is-picked" : "") + '">'
              + "<span>" + escHtml(c.t) + "</span>"
              + '<div class="prob-bar-bg"><div class="prob-bar-fill" style="width:' + Number(c.p) + '%"></div></div>'
              + "<span>" + Number(c.p) + "%" + (c.picked ? " 选中" : "") + "</span>"
              + "</div>";
          });
          probList.innerHTML = rows;
        }
      }

      if (termEl) {
        termEl.textContent = sc.term_prefix + outText + (stepIdx < sc.steps.length ? "▌" : "");
      }
      if (metaEl) {
        metaEl.textContent = stepIdx >= sc.steps.length
          ? "演示完成：共 " + sc.steps.length + " 步（教学示例概率，真实输出以你本机实测为准）"
          : "进度：第 " + stepIdx + " / " + sc.steps.length + " 步";
      }
      if (noteEl) {
        noteEl.textContent = stepIdx === 0 ? sc.prompt_note : sc.steps[stepIdx - 1].note;
      }
      if (stepBtn) stepBtn.disabled = stepIdx >= sc.steps.length;
    }

    tabBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        activeKey = btn.getAttribute("data-sim-scenario");
        stepIdx = 0;
        tabBtns.forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });

    if (stepBtn) {
      stepBtn.addEventListener("click", function () {
        var sc = scenarios[activeKey];
        if (sc && stepIdx < sc.steps.length) {
          stepIdx += 1;
          render();
        }
      });
    }
    if (allBtn) {
      allBtn.addEventListener("click", function () {
        var sc = scenarios[activeKey];
        if (sc) {
          stepIdx = sc.steps.length;
          render();
        }
      });
    }
    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        stepIdx = 0;
        render();
      });
    }

    render();
  });

  /* 7. Predict-First Cards (Tracks First Choice + Reason for Export) */
  var predictRecords = [];

  document.querySelectorAll("[data-predict]").forEach(function (box, idx) {
    var opts = Array.prototype.slice.call(box.querySelectorAll(".option-btn"));
    var revealBtn = box.querySelector("[data-predict-reveal]");
    var reasonInput = box.querySelector(".predict-reason");
    var feedback = box.querySelector(".feedback-box");
    var title = box.getAttribute("data-predict-title") || ("预测题 " + (idx + 1));
    var ref = box.getAttribute("data-predict-ref") || "";
    var chosen = null;
    var rec = { title: title, ref: ref, firstLabel: null, firstCorrect: null, finalLabel: null, finalCorrect: null, reason: "" };
    predictRecords.push(rec);

    opts.forEach(function (opt) {
      opt.addEventListener("click", function () {
        chosen = opt;
        opts.forEach(function (o) {
          o.classList.remove("is-selected", "is-correct", "is-wrong");
          o.setAttribute("aria-pressed", o === opt ? "true" : "false");
          setOptionTag(o, o === opt ? "当前选择" : "");
        });
        opt.classList.add("is-selected");
        if (feedback) feedback.classList.remove("is-open", "is-ok", "is-err");
        if (revealBtn) revealBtn.disabled = false;
      });
    });

    if (revealBtn) {
      revealBtn.addEventListener("click", function () {
        if (!chosen) return;
        var isRight = chosen.getAttribute("data-correct") === "true";
        var label = chosen.getAttribute("data-label") || chosen.textContent.trim().slice(0, 1);
        if (rec.firstLabel === null) {
          rec.firstLabel = label;
          rec.firstCorrect = isRight;
        }
        rec.finalLabel = label;
        rec.finalCorrect = isRight;
        rec.reason = reasonInput ? reasonInput.value.trim() : "";

        opts.forEach(function (o) {
          o.classList.remove("is-selected", "is-correct", "is-wrong");
          if (o.getAttribute("data-correct") === "true") {
            o.classList.add("is-correct");
            setOptionTag(o, o === chosen ? "预测命中 · 正确答案" : "正确答案");
          } else if (o === chosen) {
            o.classList.add("is-wrong");
            setOptionTag(o, "你的预测 · 有偏差");
          } else {
            setOptionTag(o, "");
          }
        });
        if (feedback) {
          feedback.classList.add("is-open", isRight ? "is-ok" : "is-err");
          feedback.classList.remove(isRight ? "is-err" : "is-ok");
          var verdict = feedback.querySelector("[data-predict-verdict]");
          if (verdict) {
            verdict.textContent = isRight
              ? "预测命中（正确）："
              : "预测与源码实际行为有偏差（已标出正确答案）：";
          }
        }
      });
    }
  });

  /* 8. Bidirectional Code ↔ Plain-Chinese Highlighting (Click Line Number OR Note Card) */
  document.querySelectorAll("[data-code-pair]").forEach(function (pair) {
    var pairId = pair.getAttribute("id") || "";
    var notes = Array.prototype.slice.call(pair.querySelectorAll(".note-card"));
    var lines = Array.prototype.slice.call(pair.querySelectorAll(".code-line"));

    function highlightRange(start, end, activeCard, shouldScroll) {
      notes.forEach(function (c) {
        c.classList.toggle("is-active", c === activeCard);
        c.setAttribute("aria-pressed", c === activeCard ? "true" : "false");
      });
      var firstMatch = null;
      lines.forEach(function (el) {
        var ln = parseInt(el.getAttribute("data-ln"), 10);
        var hit = ln >= start && ln <= end;
        el.classList.toggle("is-hl", hit);
        if (hit && !firstMatch) firstMatch = el;
      });
      if (shouldScroll && firstMatch && window.innerWidth > 920) {
        firstMatch.scrollIntoView({ block: "nearest", inline: "nearest" });
      }
    }

    function selectByLine(ln, scrollToNote) {
      var matched = null;
      notes.forEach(function (card) {
        var s = parseInt(card.getAttribute("data-start"), 10);
        var e = parseInt(card.getAttribute("data-end"), 10);
        if (ln >= s && ln <= e && !matched) matched = card;
      });
      if (matched) {
        var s = parseInt(matched.getAttribute("data-start"), 10);
        var e = parseInt(matched.getAttribute("data-end"), 10);
        highlightRange(s, e, matched, false);
        if (scrollToNote) matched.scrollIntoView({ block: "nearest", inline: "nearest" });
      }
    }

    notes.forEach(function (card) {
      card.addEventListener("click", function () {
        var s = parseInt(card.getAttribute("data-start"), 10);
        var e = parseInt(card.getAttribute("data-end"), 10);
        highlightRange(s, e, card, true);
      });
    });

    pair.querySelectorAll(".ln-btn[data-ln]").forEach(function (lnBtn) {
      lnBtn.addEventListener("click", function () {
        selectByLine(parseInt(lnBtn.getAttribute("data-ln"), 10), true);
      });
    });

    if (notes.length > 0) {
      var s0 = parseInt(notes[0].getAttribute("data-start"), 10);
      var e0 = parseInt(notes[0].getAttribute("data-end"), 10);
      highlightRange(s0, e0, notes[0], false);
    }

    if (pairId) {
      codePairsById[pairId] = { el: pair, selectByLine: selectByLine };
    }
  });

  /* 9. Quiz (Preserves First-Attempt Mistake Trail!) */
  var quizRecords = {};

  document.querySelectorAll("[data-quiz]").forEach(function (quizRoot) {
    var items = Array.prototype.slice.call(quizRoot.querySelectorAll(".quiz-item"));
    var summaryBtn = quizRoot.querySelector("[data-quiz-summary-btn]");
    var summaryArea = quizRoot.querySelector("[data-quiz-summary]");
    var scoreBadge = quizRoot.querySelector("[data-quiz-score]");
    var chap = quizRoot.getAttribute("data-chapter") || "章节";

    function updateScore() {
      var answered = 0;
      var correct = 0;
      items.forEach(function (item, idx) {
        var r = quizRecords[idx];
        if (r) {
          answered += 1;
          if (r.finalCorrect) correct += 1;
        }
      });
      if (scoreBadge) {
        scoreBadge.textContent = "自查记录：已答 " + answered + " / " + items.length + " 题，当前答对 " + correct + " 题";
      }
    }

    items.forEach(function (item, idx) {
      var opts = Array.prototype.slice.call(item.querySelectorAll(".option-btn"));
      var fb = item.querySelector(".feedback-box");
      var qTitle = item.getAttribute("data-qtitle") || ("第" + (idx + 1) + "题");
      var qRef = item.getAttribute("data-qref") || "";

      opts.forEach(function (opt) {
        opt.addEventListener("click", function () {
          var isRight = opt.getAttribute("data-correct") === "true";
          var reason = opt.getAttribute("data-explain") || "";
          var label = opt.getAttribute("data-label") || "";
          var prev = quizRecords[idx];
          if (!prev) {
            quizRecords[idx] = {
              q: qTitle, ref: qRef,
              firstLabel: label, firstCorrect: isRight,
              finalLabel: label, finalCorrect: isRight
            };
          } else {
            prev.finalLabel = label;
            prev.finalCorrect = isRight;
          }

          opts.forEach(function (o) {
            o.classList.remove("is-selected", "is-correct", "is-wrong");
            o.setAttribute("aria-pressed", o === opt ? "true" : "false");
            if (o.getAttribute("data-correct") === "true") {
              o.classList.add("is-correct");
              setOptionTag(o, o === opt ? "回答正确" : "正确答案");
            } else if (o === opt) {
              o.classList.add("is-wrong");
              setOptionTag(o, "你的选择 · 有误");
            } else {
              setOptionTag(o, "");
            }
          });

          if (fb) {
            fb.classList.add("is-open", isRight ? "is-ok" : "is-err");
            fb.classList.remove(isRight ? "is-err" : "is-ok");
            fb.innerHTML = "<strong>" + (isRight ? "回答正确：" : "回答有误：") + "</strong>" + reason;
          }
          updateScore();
        });
      });
    });

    if (summaryBtn && summaryArea) {
      summaryBtn.addEventListener("click", function () {
        var lines = ["### " + chap + " 自测与纠错记录"];
        predictRecords.forEach(function (p) {
          if (p.firstLabel) {
            var line = "- 预测题（" + p.title + "）：首答 " + p.firstLabel + (p.firstCorrect ? "（命中）" : "（偏差→改为 " + p.finalLabel + "）");
            if (p.reason) line += "；理由：「" + p.reason + "」";
            if (p.ref) line += "（`" + p.ref + "`）";
            lines.push(line);
          }
        });
        items.forEach(function (item, idx) {
          var r = quizRecords[idx];
          if (!r) {
            lines.push("- 第" + (idx + 1) + "题：未作答");
          } else {
            var trail = r.firstLabel === r.finalLabel
              ? "选 " + r.finalLabel + "（" + (r.finalCorrect ? "一次答对" : "有误") + "）"
              : "首答 " + r.firstLabel + "（" + (r.firstCorrect ? "对" : "误") + "）→ 纠正为 " + r.finalLabel + "（" + (r.finalCorrect ? "对" : "误") + "）";
            lines.push("- 第" + (idx + 1) + "题（" + r.q + "）：" + trail + (r.ref ? "（`" + r.ref + "`）" : ""));
          }
        });
        summaryArea.value = lines.join("\n");
        summaryArea.hidden = false;
        summaryArea.focus();
        summaryArea.select();
      });
    }

    updateScore();
  });

  /* 10. Experiment Evidence Markdown Exporter */
  document.querySelectorAll("[data-evidence-export]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var root = btn.closest("section.section") || document;
      var outArea = root.querySelector("[data-evidence-out]");
      var chap = btn.getAttribute("data-chapter") || "章节";
      var steps = Array.prototype.slice.call(root.querySelectorAll(".exp-step"));
      var lines = ["### " + chap + " 实验留证记录（可直接贴入 学习进度.md）"];
      steps.forEach(function (st, i) {
        var title = st.getAttribute("data-step-title") || ("步骤 " + (i + 1));
        var chk = st.querySelector(".exp-step-cb");
        var logEl = st.querySelector(".exp-log-input");
        var done = chk && chk.checked ? "[x]" : "[ ]";
        var val = logEl && logEl.value.trim() ? logEl.value.trim().replace(/\n/g, " | ") : "待实测";
        lines.push("- " + done + " **" + title + "**：" + val);
      });
      if (outArea) {
        outArea.value = lines.join("\n");
        outArea.hidden = false;
        outArea.focus();
        outArea.select();
      }
    });
  });
})();
