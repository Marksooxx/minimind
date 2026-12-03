/* MiniMind-3 Study Workbook — Offline Interactive Runtime
 * Zero network calls, zero localStorage dependency.
 */
(function () {
  "use strict";

  /* 1. Safe Clipboard Copy with Per-Button Timer & Clean Fallback */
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
      var anchor = btn.closest(".cmd-block") || btn.parentElement;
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

  document.addEventListener("click", function (e) {
    var btn = e.target.closest("[data-copy], [data-copy-target]");
    if (btn) handleCopy(btn);
  });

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

  /* 2. Pipeline Stepper with Auto-Play & Persistent Controls */
  document.querySelectorAll("[data-stepper]").forEach(function (root) {
    var nodes = Array.prototype.slice.call(root.querySelectorAll(".step-node"));
    var panels = Array.prototype.slice.call(root.querySelectorAll(".stepper-panel[data-step-idx]"));
    var prevBtn = root.querySelector("[data-step-prev]");
    var nextBtn = root.querySelector("[data-step-next]");
    var playBtn = root.querySelector("[data-step-play]");
    var counterEl = root.querySelector("[data-step-counter]");
    var current = 0;
    var playTimer = null;

    function stopAuto() {
      if (playTimer) {
        clearInterval(playTimer);
        playTimer = null;
      }
      if (playBtn) playBtn.textContent = "▶ 自动播放全流程";
    }

    function activate(idx) {
      if (idx < 0 || idx >= nodes.length) return;
      current = idx;
      nodes.forEach(function (n, i) {
        var active = i === idx;
        n.classList.toggle("is-active", active);
        n.setAttribute("aria-pressed", active ? "true" : "false");
      });
      panels.forEach(function (p, i) {
        p.hidden = i !== idx;
      });
      if (prevBtn) prevBtn.disabled = idx === 0;
      if (nextBtn) nextBtn.disabled = idx === nodes.length - 1;
      if (counterEl) counterEl.textContent = "第 " + (idx + 1) + " / " + nodes.length + " 步（点击上方节点、按钮或自动播放）";
    }

    nodes.forEach(function (n, i) {
      n.addEventListener("click", function () {
        stopAuto();
        activate(i);
      });
    });

    if (prevBtn) prevBtn.addEventListener("click", function () { stopAuto(); activate(current - 1); });
    if (nextBtn) nextBtn.addEventListener("click", function () { stopAuto(); activate(current + 1); });
    if (playBtn) {
      playBtn.addEventListener("click", function () {
        if (playTimer) {
          stopAuto();
          return;
        }
        if (current >= nodes.length - 1) activate(0);
        playBtn.textContent = "⏸ 暂停播放";
        playTimer = setInterval(function () {
          if (current >= nodes.length - 1) {
            stopAuto();
          } else {
            activate(current + 1);
          }
        }, 2200);
      });
    }

    activate(0);
  });

  /* 3. Interactive Visual Lab: Autoregressive Generation Simulator */
  document.querySelectorAll("[data-infer-sim]").forEach(function (root) {
    var mode = "full_sft";
    var think = "0";
    var stepIdx = 0;
    var timer = null;

    var promptStream = root.querySelector("[data-sim-tokens]");
    var probList = root.querySelector("[data-sim-probs]");
    var termEl = root.querySelector("[data-sim-term]");
    var metaEl = root.querySelector("[data-sim-meta]");
    var stepHint = root.querySelector("[data-sim-step-hint]");
    var playBtn = root.querySelector("[data-sim-play]");
    var stepBtn = root.querySelector("[data-sim-step]");
    var resetBtn = root.querySelector("[data-sim-reset]");

    var SCENARIOS = {
      "full_sft_0": {
        promptTokens: [
          { t: "<|im_start|>", id: 1, cls: "is-prompt" },
          { t: "user\\n", id: 812, cls: "is-prompt" },
          { t: "你好", id: 3189, cls: "is-prompt" },
          { t: "<|im_end|>", id: 2, cls: "is-prompt" },
          { t: "<|im_start|>", id: 1, cls: "is-prompt" },
          { t: "assistant\\n", id: 904, cls: "is-prompt" },
          { t: "<think>\\n\\n</think>", id: "25..26", cls: "is-prompt" }
        ],
        steps: [
          {
            pick: { t: "你好", id: 3189, cls: "is-gen", show: "你好" },
            cands: [
              { t: "你好", p: 78, picked: true },
              { t: "哈喽", p: 12 },
              { t: "很高兴", p: 7 },
              { t: "请问", p: 3 }
            ],
            note: "步骤 1：模型看完整个对话模板，对 6400 个候选词打分，采样选中「你好」，TextStreamer 输出到终端。"
          },
          {
            pick: { t: "！", id: 412, cls: "is-gen", show: "！" },
            cands: [
              { t: "！", p: 66, picked: true },
              { t: "，", p: 24 },
              { t: "呀", p: 6 },
              { t: "。", p: 4 }
            ],
            note: "步骤 2：把刚才选出的「你好」拼回输入末尾，再算一次，采样出「！」。"
          },
          {
            pick: { t: "我是", id: 2041, cls: "is-gen", show: "我是" },
            cands: [
              { t: "我是", p: 58, picked: true },
              { t: "有什么", p: 26 },
              { t: "请问", p: 11 },
              { t: "今天", p: 5 }
            ],
            note: "步骤 3：循环继续，每次只预测 1 个新词元并追加入序列。"
          },
          {
            pick: { t: "MiniMind", id: 5201, cls: "is-gen", show: "MiniMind" },
            cands: [
              { t: "MiniMind", p: 74, picked: true },
              { t: "一个", p: 16 },
              { t: "AI", p: 7 },
              { t: "助手", p: 3 }
            ],
            note: "步骤 4：选中「MiniMind」，终端实时追加显示。"
          },
          {
            pick: { t: "<|im_end|>", id: 2, cls: "is-eos", show: "" },
            cands: [
              { t: "<|im_end|>", p: 88, picked: true },
              { t: "。", p: 8 },
              { t: "，", p: 3 },
              { t: "助手", p: 1 }
            ],
            note: "步骤 5：采到结束符 <|im_end|>（ID=2，special=true），generate() 立刻终止循环，且 TextStreamer 跳过它不打印。"
          }
        ]
      },
      "full_sft_1": {
        promptTokens: [
          { t: "<|im_start|>", id: 1, cls: "is-prompt" },
          { t: "user\\n", id: 812, cls: "is-prompt" },
          { t: "你好", id: 3189, cls: "is-prompt" },
          { t: "<|im_end|>", id: 2, cls: "is-prompt" },
          { t: "<|im_start|>", id: 1, cls: "is-prompt" },
          { t: "assistant\\n", id: 904, cls: "is-prompt" },
          { t: "<think>\\n", id: 25, cls: "is-prompt" }
        ],
        steps: [
          {
            pick: { t: "对方在打招呼", id: 4108, cls: "is-gen", show: "对方在打招呼" },
            cands: [
              { t: "对方在打招呼", p: 64, picked: true },
              { t: "用户问好", p: 22 },
              { t: "我应该", p: 10 },
              { t: "先回应", p: 4 }
            ],
            note: "步骤 1：--open_thinking 1 把开头 <think> 放进了输入提示（被 skip_prompt=True 跳过），模型先生成思考正文。"
          },
          {
            pick: { t: "</think>\\n", id: 26, cls: "is-tag-kept", show: "</think>\n" },
            cands: [
              { t: "</think>", p: 81, picked: true },
              { t: "，", p: 11 },
              { t: "。", p: 6 },
              { t: "礼貌", p: 2 }
            ],
            note: "步骤 2：模型生成闭合标签 </think>（ID=26）。因 tokenizer_config.json 里 special=false，它会被保留打印，不会被过滤！"
          },
          {
            pick: { t: "你好！", id: 3190, cls: "is-gen", show: "你好！" },
            cands: [
              { t: "你好！", p: 77, picked: true },
              { t: "你好，", p: 15 },
              { t: "很高兴", p: 6 },
              { t: "请问", p: 2 }
            ],
            note: "步骤 3：思考结束，接着输出正式中文回复。"
          },
          {
            pick: { t: "<|im_end|>", id: 2, cls: "is-eos", show: "" },
            cands: [
              { t: "<|im_end|>", p: 90, picked: true },
              { t: "请问", p: 6 },
              { t: "我是", p: 3 },
              { t: "。", p: 1 }
            ],
            note: "步骤 4：遇到结束符 ID=2（special=true），循环结束且不打印结束符。"
          }
        ]
      },
      "pretrain_0": {
        promptTokens: [
          { t: "<|im_start|>", id: 1, cls: "is-prompt" },
          { t: "你好", id: 3189, cls: "is-prompt" }
        ],
        steps: [
          {
            pick: { t: "，世界", id: 3421, cls: "is-gen", show: "，世界" },
            cands: [
              { t: "，世界", p: 44, picked: true },
              { t: "吗？", p: 29 },
              { t: "，请问", p: 18 },
              { t: "！这是", p: 9 }
            ],
            note: "步骤 1：权重名含 pretrain，eval_llm.py:76-77 跳过对话模板，直接拼 <|im_start|> + 原文，模型当成文章接着往下续写。"
          },
          {
            pick: { t: "是一段", id: 2910, cls: "is-gen", show: "是一段" },
            cands: [
              { t: "是一段", p: 49, picked: true },
              { t: "是编程", p: 27 },
              { t: "常用于", p: 16 },
              { t: "。", p: 8 }
            ],
            note: "步骤 2：预训练模型没学过“一问一答”，只会按语料统计习惯继续续写句子。"
          },
          {
            pick: { t: "常见测试语。", id: 4820, cls: "is-gen", show: "常见测试语。" },
            cands: [
              { t: "常见测试语。", p: 52, picked: true },
              { t: "问候语。", p: 31 },
              { t: "经典代码。", p: 12 },
              { t: "文字。", p: 5 }
            ],
            note: "步骤 3：这就是为什么必须在预训练之后做 SFT（监督微调），模型才会听懂提问、按助理角色回答。"
          }
        ]
      }
    };

    function getScenario() {
      if (mode === "pretrain") return SCENARIOS.pretrain_0;
      return think === "1" ? SCENARIOS.full_sft_1 : SCENARIOS.full_sft_0;
    }

    function stopTimer() {
      if (timer) {
        clearInterval(timer);
        timer = null;
      }
      if (playBtn) playBtn.textContent = "▶ 自动逐步生成";
    }

    function escHtml(s) {
      return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }

    function render() {
      var sc = getScenario();
      var tokHtml = "";
      sc.promptTokens.forEach(function (tk) {
        tokHtml += '<span class="tok-chip ' + tk.cls + '"><span>' + escHtml(tk.t) + '</span><span class="tok-chip-id">id:' + escHtml(tk.id) + '</span></span>';
      });
      var outText = "";
      for (var i = 0; i < stepIdx; i++) {
        var pk = sc.steps[i].pick;
        tokHtml += '<span class="tok-chip ' + pk.cls + '"><span>' + escHtml(pk.t) + '</span><span class="tok-chip-id">id:' + escHtml(pk.id) + '</span></span>';
        outText += pk.show;
      }
      if (promptStream) promptStream.innerHTML = tokHtml;

      if (probList) {
        if (stepIdx === 0) {
          probList.innerHTML = '<div class="section-hint">点击「单步生成」或「自动逐步生成」，观察模型每一步如何从 6400 个候选词中选出下一个词元。</div>';
        } else {
          var curStep = sc.steps[stepIdx - 1];
          var rows = "";
          curStep.cands.forEach(function (c) {
            rows += '<div class="prob-row' + (c.picked ? ' is-picked' : '') + '">'
              + '<span>' + escHtml(c.t) + '</span>'
              + '<div class="prob-bar-bg"><div class="prob-bar-fill" style="width:' + c.p + '%"></div></div>'
              + '<span>' + c.p + '%</span>'
              + '</div>';
          });
          probList.innerHTML = rows;
        }
      }

      if (termEl) {
        termEl.textContent = "💬: 你好\n🧠: " + outText + (stepIdx < sc.steps.length ? "▌" : "");
      }
      if (metaEl) {
        metaEl.textContent = stepIdx >= sc.steps.length
          ? "[Speed]: 示意演示完成 · 共生成 " + sc.steps.length + " 个词元（真实速度以你 4060 Ti 实测为准）"
          : "当前进度：已生成 " + stepIdx + " / " + sc.steps.length + " 步";
      }
      if (stepHint) {
        stepHint.textContent = stepIdx === 0
          ? "当前模式：" + (mode === "pretrain" ? "pretrain 纯文本续写（eval_llm.py:76-77）" : "full_sft 对话模板，open_thinking=" + think + "（eval_llm.py:79）")
          : sc.steps[stepIdx - 1].note;
      }
      if (stepBtn) stepBtn.disabled = stepIdx >= sc.steps.length;
    }

    root.querySelectorAll("[data-sim-mode]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        stopTimer();
        mode = btn.getAttribute("data-sim-mode");
        stepIdx = 0;
        root.querySelectorAll("[data-sim-mode]").forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        root.querySelectorAll("[data-sim-think]").forEach(function (b) {
          b.disabled = mode === "pretrain";
        });
        render();
      });
    });

    root.querySelectorAll("[data-sim-think]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        stopTimer();
        think = btn.getAttribute("data-sim-think");
        stepIdx = 0;
        root.querySelectorAll("[data-sim-think]").forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        render();
      });
    });

    if (stepBtn) {
      stepBtn.addEventListener("click", function () {
        stopTimer();
        var sc = getScenario();
        if (stepIdx < sc.steps.length) {
          stepIdx += 1;
          render();
        }
      });
    }

    if (resetBtn) {
      resetBtn.addEventListener("click", function () {
        stopTimer();
        stepIdx = 0;
        render();
      });
    }

    if (playBtn) {
      playBtn.addEventListener("click", function () {
        var sc = getScenario();
        if (timer) {
          stopTimer();
          return;
        }
        if (stepIdx >= sc.steps.length) stepIdx = 0;
        playBtn.textContent = "⏸ 暂停生成";
        stepIdx += 1;
        render();
        timer = setInterval(function () {
          var curSc = getScenario();
          if (stepIdx >= curSc.steps.length) {
            stopTimer();
          } else {
            stepIdx += 1;
            render();
          }
        }, 1250);
      });
    }

    render();
  });

  /* 4. Interactive Visual Lab: init_model() Path & Branch Sandbox */
  document.querySelectorAll("[data-path-sandbox]").forEach(function (root) {
    var state = {
      load_from: "./model",
      save_dir: "out",
      weight: "full_sft",
      use_moe: "0",
      device: "cuda:0"
    };

    var boxEl = root.querySelector("[data-sb-box]");
    var branchEl = root.querySelector("[data-sb-branch]");
    var pathEl = root.querySelector("[data-sb-path]");
    var detailEl = root.querySelector("[data-sb-detail]");

    function update() {
      var isNative = state.load_from === "./model";
      var moeSuffix = state.use_moe === "1" ? "_moe" : "";
      var hasWinAbs = /^[A-Za-z]:\\/.test(state.save_dir);
      var danger = isNative && hasWinAbs;

      if (boxEl) boxEl.classList.toggle("is-danger", danger);

      if (!isNative) {
        if (branchEl) branchEl.textContent = "命中分支：HuggingFace 目录加载（eval_llm.py:28-29 else 分支）";
        if (pathEl) pathEl.textContent = "AutoModelForCausalLM.from_pretrained('" + state.load_from + "', trust_remote_code=True)";
        if (detailEl) detailEl.textContent = "目录末名不是 'model'，忽略 --save_dir / --weight / --use_moe，直接读取该目录下的 config.json 与权重文件；"
          + (state.device.indexOf("cuda") === 0 ? "移入显卡并调用 .half()（FP16）。" : "在 CPU 上以默认单精度运行，跳过 .half()。");
        return;
      }

      var ckp = "./" + state.save_dir + "/" + state.weight + "_768" + moeSuffix + ".pth";
      var paramsStr = state.use_moe === "1" ? "198.42M-A64M（MoE 4 专家选 1）" : "63.91M（Dense 稠密模型）";

      if (danger) {
        if (branchEl) branchEl.textContent = "⚠️ 踩坑预警：Windows 绝对路径被硬拼 ./ 导致非法路径（eval_llm.py:23）";
        if (pathEl) pathEl.textContent = "实际拼出：" + ckp + "  → 触发 OSError [Errno 22]";
        if (detailEl) detailEl.textContent = "源码第 23 行固定在 --save_dir 前加 './'。请改用仓库内的相对目录（如 --save_dir out）。";
      } else {
        if (branchEl) branchEl.textContent = "命中分支：原生 PyTorch 严格加载（eval_llm.py:15-24 if 分支）";
        if (pathEl) pathEl.textContent = "torch.load('" + ckp + "', map_location='" + state.device + "')  [strict=True]";
        if (detailEl) detailEl.textContent = "初始化架构：" + paramsStr + "；提示词模式："
          + (state.weight === "pretrain" ? "纯文本续写（eval_llm.py:76-77）" : "apply_chat_template 对话模板（eval_llm.py:79）")
          + "；设备处理："
          + (state.device.indexOf("cuda") === 0 ? "CUDA 显卡执行 .half() 转 FP16 + .eval()。" : "CPU 跳过 .half()，以 FP32 + .eval() 运行。");
      }
    }

    root.querySelectorAll("[data-sb-key]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var k = btn.getAttribute("data-sb-key");
        var v = btn.getAttribute("data-sb-val");
        state[k] = v;
        root.querySelectorAll('[data-sb-key="' + k + '"]').forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
          b.setAttribute("aria-pressed", b === btn ? "true" : "false");
        });
        update();
      });
    });

    update();
  });

  /* 5. Predict-First Cards (Clean Reset on Reselect + Explicit Text Tags) */
  document.querySelectorAll("[data-predict]").forEach(function (box) {
    var opts = Array.prototype.slice.call(box.querySelectorAll(".option-btn"));
    var revealBtn = box.querySelector("[data-predict-reveal]");
    var feedback = box.querySelector(".feedback-box");
    var chosen = null;

    opts.forEach(function (opt) {
      opt.addEventListener("click", function () {
        chosen = opt;
        opts.forEach(function (o) {
          o.classList.remove("is-selected", "is-correct", "is-wrong");
          o.setAttribute("aria-pressed", o === opt ? "true" : "false");
          setOptionTag(o, o === opt ? "当前选择" : "");
        });
        opt.classList.add("is-selected");
        if (feedback) {
          feedback.classList.remove("is-open", "is-ok", "is-err");
        }
        if (revealBtn) revealBtn.disabled = false;
      });
    });

    if (revealBtn) {
      revealBtn.addEventListener("click", function () {
        if (!chosen) return;
        var isRight = chosen.getAttribute("data-correct") === "true";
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

  /* 6. Code ↔ Plain-Chinese Highlighting (No Scroll on Init) */
  document.querySelectorAll("[data-code-pair]").forEach(function (pair) {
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
      if (shouldScroll && firstMatch) {
        firstMatch.scrollIntoView({ block: "nearest", inline: "nearest" });
      }
    }

    notes.forEach(function (card) {
      card.addEventListener("click", function () {
        var s = parseInt(card.getAttribute("data-start"), 10);
        var e = parseInt(card.getAttribute("data-end"), 10);
        highlightRange(s, e, card, true);
      });
    });

    if (notes.length > 0) {
      var s0 = parseInt(notes[0].getAttribute("data-start"), 10);
      var e0 = parseInt(notes[0].getAttribute("data-end"), 10);
      highlightRange(s0, e0, notes[0], false);
    }
  });

  /* 7. Interactive Quiz + Explicit Text Status + Plain-Text Summary */
  document.querySelectorAll("[data-quiz]").forEach(function (quizRoot) {
    var items = Array.prototype.slice.call(quizRoot.querySelectorAll(".quiz-item"));
    var summaryBtn = quizRoot.querySelector("[data-quiz-summary-btn]");
    var summaryArea = quizRoot.querySelector("[data-quiz-summary]");
    var scoreBadge = quizRoot.querySelector("[data-quiz-score]");
    var answers = {};

    function updateScore() {
      var answered = 0;
      var correct = 0;
      items.forEach(function (item, idx) {
        if (answers[idx]) {
          answered += 1;
          if (answers[idx].correct) correct += 1;
        }
      });
      if (scoreBadge) {
        scoreBadge.textContent = "自查记录：已答 " + answered + " / " + items.length + " 题，答对 " + correct + " 题";
      }
    }

    items.forEach(function (item, idx) {
      var opts = Array.prototype.slice.call(item.querySelectorAll(".option-btn"));
      var fb = item.querySelector(".feedback-box");

      opts.forEach(function (opt) {
        opt.addEventListener("click", function () {
          var isRight = opt.getAttribute("data-correct") === "true";
          var reason = opt.getAttribute("data-explain") || "";
          var label = opt.getAttribute("data-label") || "";
          answers[idx] = { correct: isRight, label: label, q: item.getAttribute("data-qtitle") || ("第" + (idx + 1) + "题") };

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
        var chap = quizRoot.getAttribute("data-chapter") || "章节小测";
        var lines = ["【" + chap + " 自测结果】"];
        var correct = 0;
        items.forEach(function (item, idx) {
          var rec = answers[idx];
          if (!rec) {
            lines.push("- 第" + (idx + 1) + "题：未作答");
          } else {
            if (rec.correct) correct += 1;
            lines.push("- 第" + (idx + 1) + "题（" + rec.q + "）：选 " + rec.label + " → " + (rec.correct ? "正确" : "有误"));
          }
        });
        lines.push("总计：" + correct + " / " + items.length + " 题答对（可直接贴回对话核对或记录到学习进度.md）");
        summaryArea.value = lines.join("\n");
        summaryArea.hidden = false;
        summaryArea.focus();
        summaryArea.select();
      });
    }

    updateScore();
  });
})();
