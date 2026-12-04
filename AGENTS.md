# MiniMind-3 学习仓库 AI 协作规范与索引

本仓库是上游 `jingyaogong/minimind`（MiniMind-3 主线，63.91M Dense / 198.42M-A64M MoE）的个人学习 fork（`Marksooxx/minimind`）。任何新会话进入本仓开展学习辅导、代码讲解或讲义生成前，须先遵守本文件约束并按索引定位资料。

---

## 一、底层硬约束

### 1. 仓库修改边界
- **原仓库源码默认只读**：`model/`、`dataset/`、`trainer/`、`scripts/`、`eval_llm.py`、`README.md`、`requirements.txt` 作为学习对照样本，未经用户明确要求不得修改。
- **学习产出统一落在 `study/`**：讲义模板、章节数据、生成的离线 HTML、路径规划与进度记录全部放入 `study/` 目录。
- **不污染原仓库依赖环境**：本机禁止使用全局 `pip`；Python 环境一律使用 `uv` 在隔离虚拟环境（如 `.venv`）中按章节安装最小必需依赖，不要直接 `install -r requirements.txt`（详见第四节避坑清单）。

### 2. 教学与协作规则
- **两遍学习法**：第一遍（Ch00–Ch06）建立宏观认知、本地跑通全链路并完成云端断点恢复实战；第二遍（Ch07–Ch16）逐模块细啃源码细节与进阶算法。
- **术语不缩水 + 大白话讲透**：保留准确的专业术语（首次出现用「中文（英文）」对照），同时为关键机制配齐大白话解释、贴合源码事实的生活类比或具体小例子；代码标识符保持原文并附一句作用说明。
- **三类目标严格区分**：
  1. 用官方 64M 公开权重观察真实对话效果；
  2. 用本地微型模型（`128×2`）+ 自制 16–32 条短样本验收训练链路（不要求对话质量）；
  3. 在 Google Colab 云端学习成本控制、断点续训与更大规模训练。
- **源码先核后讲，严禁凭旧版记忆臆测**：所有文件名、符号名、默认参数、行号与行为说明必须基于当前工作区真实文件核对；未在本机/云端实际运行过的命令、显存与吞吐必须明确标注「未实测」。
- **证据驱动进度**：章节完成以可复现输出、复述或纠错证据为准，不空打勾；每章推进后同步更新 [学习进度](study/学习进度.md)。知识卡仅在用户明确发出导出指令时生成，优先沉淀“原误解 → 真实条件 → 最小反例 → 源码行号”。
- **离线 HTML 讲义制作**：所有章节讲义必须严格遵循 [HTML 讲义设计规范](study/HTML讲义设计规范.md)，通过共享模板构建为单个可双击离线打开（`file://`）且宽屏全宽自适应的 `.html` 文件；视觉互动案例按需配置，有需要再上，不为凑数硬加。
- **讲义随讨论持续演进（活讲义机制）**：讲义不是一次性静态产物。随着学习者对讲义内容、报错排障或知识点的追问与讨论，凡是澄清了易混点、补出更易懂的类比/例子或踩出新坑，AI 须主动（或随时响应）回写对应 `study/templates/chapters_data/<chXX>.py` 并重新运行 `build_chapter.py` 更新 `.html`（如细化正文、追加“讨论补充 / 复习要点”或扩充排障表），方便日后直接打开讲义复习。

---

## 二、学习者与算力基线

- **学习者起点**：熟悉 Python，PyTorch 与大语言模型零基础或入门。
- **本地环境**：Windows 11 / Intel i7-13700F / 64GB RAM / NVIDIA RTX 4060 Ti（8GB VRAM）/ Python 3.11.9 / `uv` 0.8.14。
- **云端环境**：Google Colab（持有 Colab Compute Units，有效期至 2027 年底；首选 L4 24GB，进阶按预算选 A100 40GB/80GB；持久存档走 Google Drive；GCP 赠金已到期，云端方案聚焦 Colab）。

---

## 三、学习文档与讲义工程索引

### 核心管理文档
- [学习路径.md](study/学习路径.md)：两遍 17 单元完整路线、本地与云端分工表、每章核心问题与验收标准。
- [学习进度.md](study/学习进度.md)：环境与额度基线、证据驱动进度表、Ch06 云端 4 项验收清单、学习日志与纠错/知识卡候选表。
- [HTML讲义设计规范.md](study/HTML讲义设计规范.md)：三种页面变体（第一遍主线 / 云端实战 / 第二遍深挖）、全宽自适应、按需视觉互动、实验 6 要素、小测标准与 `file://` 离线避坑规范。

### 讲义模板与构建系统
- [build_chapter.py](study/templates/build_chapter.py)：离线单文件 HTML 构建脚本（实时从本仓抽取真实源码行号、自动转义 `<think>` / `<tool_call>`、内联 CSS/JS）。
- [base.css](study/templates/base.css)：全宽流体浅色纸感样式与响应式布局。
- [base.js](study/templates/base.js)：步进器、互动模拟器、预测卡片、源码高亮联动、安全剪贴板与小测运行时（无外网请求、无 `fetch()`、无 `localStorage`）。
- 章节数据源目录：`study/templates/chapters_data/`（如 [ch00_overview.py](study/templates/chapters_data/ch00_overview.py)）。
- 讲义成品目录：`study/chapters/`（如 [ch00_overview.html](study/chapters/ch00_overview.html)）。
- 生成命令：
  ```powershell
  python study/templates/build_chapter.py study/templates/chapters_data/<chapter_file>.py
  ```

---

## 四、本仓核心源码索引

| 模块 | 文件路径 | 行数 | 职责说明 |
|---|---|---|---|
| 分词器 | `model/tokenizer.json`、`model/tokenizer_config.json` | — | 主线直接复用的 6400 词表（6108 条 BPE 合并规则）与对话模板 |
| 分词器训练 | `trainer/train_tokenizer.py` | 189 | 可选支线：重训词表输出到 `../model_learn_tokenizer/` |
| 数据集 | `dataset/lm_dataset.py` | 260 | `PretrainDataset`、`SFTDataset`、`DPODataset`、`RLAIFDataset`、`AgentRLDataset` |
| 模型本体 | `model/model_minimind.py` | 293 | `MiniMindConfig`、`RMSNorm`、RoPE/YaRN、`Attention`（GQA+QK-Norm）、`FeedForward`、`MOEFeedForward`、`MiniMindForCausalLM`（含原生 `generate`） |
| LoRA | `model/model_lora.py` | 70 | `LoRA` 模块、`apply_lora`、`load_lora`、`save_lora`、`merge_lora` |
| 主线训练 | `trainer/train_pretrain.py`、`trainer/train_full_sft.py` | 166 / 167 | 预训练与全参数监督微调主循环 |
| 进阶训练 | `trainer/train_lora.py`、`trainer/train_distillation.py`、`trainer/train_dpo.py` | 181 / 243 / 221 | LoRA 微调、白盒 KL 蒸馏、DPO 偏好对齐 |
| 在线 RL | `trainer/rollout_engine.py`、`trainer/train_grpo.py`、`trainer/train_ppo.py`、`trainer/train_agent.py` | 224 / 322 / 443 / 484 | 采样引擎解耦（`torch`/`sglang`）、GRPO/CISPO、PPO、多轮工具调用 Agentic RL |
| 训练公共工具 | `trainer/trainer_utils.py` | 244 | `get_model_params`、`resolve_dtype`、`get_lr`、`lm_checkpoint`、`SkipBatchSampler`、奖励模型打分 |
| 推理与服务 | `eval_llm.py`、`scripts/serve_openai_api.py`、`scripts/convert_model.py`、`scripts/web_demo.py`、`scripts/eval_toolcall.py` | 100 / 277 / 144 / 425 / 241 | CLI 推理、OpenAI 兼容 API 服务（8998）、格式转换、Streamlit 网页演示、工具调用演示 |

---

## 五、已核实源码真相与实操避坑备忘

新会话讲解代码或写实验命令时，须牢记以下已实读核验的事实（避免沿用旧版 MiniMind 记忆或踩 Windows 坑）：

1. **MoE 实现**：当前主线只有 `MOEFeedForward`（`model/model_minimind.py:148`），**不存在 `MoEGate` 和 `moe_infer`**；默认 4 专家选 1（无共享专家），`k=1` 通过 `top1 - top1.detach() + 1.0` 直通估计传梯度。
2. **Tokenizer 标记属性**：ID `0/1/2`（pad/bos/eos）为 `special: true`；`<tool_call>`/`</tool_call>`（21/22）和 `<think>`/`</think>`（25/26）在 `model/tokenizer_config.json:174-224` 中为 `special: false`，因此 `skip_special_tokens=True` 不会过滤新生成的这些标记。
3. **SFT 掩码边界**：`SFTDataset.generate_labels()`（`dataset/lm_dataset.py:91`）通过扫描助理起止序列赋值，若样本截断或缺失结束标记，末尾填充 `0` 会漏进损失计算。
4. **LoRA 命中范围**：`apply_lora()`（`model/model_lora.py:25`）仅挂载 `in_features == out_features` 的方阵线性层，默认 GQA 下只命中 `q_proj` 与 `o_proj`（`k_proj/v_proj` 为 `768→384` 不命中）。
5. **推理与服务入口差异**：
   - `eval_llm.py:15-24` 以 `--load_from` 末级目录名是否恰为 `model` 分流，原生分支对 `--save_dir` 硬拼 `./`（Windows 不可传 `D:\...` 绝对路径），且 `strict=True`。
   - `scripts/convert_model.py` **没有命令行参数**，默认硬编码转换 `../out/full_sft_768.pth` → `../minimind-3`。
   - `scripts/serve_openai_api.py` 监听 `0.0.0.0:8998`，而 `scripts/chat_api.py` 硬编码连接 `localhost:11434/v1`，二者默认对不上。
6. **断点续训与工作目录**：训练脚本按当前工作目录解析 `../model`、`../dataset`、`../out`、`../checkpoints`（默认从 `trainer/` 启动）；`--save_dir` 不改变固定 `../checkpoints` 路径；`--from_resume 1` 找不到检查点会静默从头初始化，SFT 续训前仍会先加载 `--from_weight` 基座权重。
7. **在线 RL 默认值**：`trainer/train_grpo.py:215` 默认 `--loss_type cispo`（非 `grpo`）；PPO/GRPO/Agent 三个入口无 `GradScaler`（优先原生 BF16 卡），且启动时默认均加载约 3.4 GB 的 `internlm2-1_8b-reward`。
8. **Windows 环境坑**：`requirements.txt` 中 `torch` 被注释、`ujson==5.1.0` 无 CPython 3.11 Windows 预编译轮子；Windows 训练需先 `import datasets` 再 `import torch`，保持 `num_workers=0`、`--use_compile 0` 与单进程运行。
