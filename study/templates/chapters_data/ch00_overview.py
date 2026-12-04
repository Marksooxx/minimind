"""Ch00 chapter specification: Environment Setup & First Inference (Finalized Theme A)."""

CHAPTER = {
    "code": "Ch00",
    "title": "环境搭建与首次推理",
    "stage": "第一遍 · 全景鸟瞰与主线跑通",
    "env_badge": "环境：Windows 11 + RTX 4060 Ti 8GB",
    "output_filename": "ch00_overview.html",
    "quick_review": [
        {"label": "🧭 看分流条件", "target": "sandbox"},
        {"label": "🧪 重跑本章实验", "target": "experiment"},
        {"label": "💬 看讨论补充", "target": "review"},
    ],
    "core_question": (
        "这个仓库里几十个文件是怎么串成一条流水线的？"
        "怎样在你的 Windows 11 + RTX 4060 Ti（8GB）上，用干净的隔离环境加载官方 64M 权重完成首次短对话，并留存可复核的命令与输出？"
    ),
    "hero_boxes": [
        {
            "label": "📦 前置输入",
            "text": "已克隆本仓库到 `d:\\MarksFilesLocal\\learn\\minimind`，系统已安装 Python 3.11.9 与 `uv` 0.8.14。",
        },
        {
            "label": "🎯 里程碑 ① · 首次推理跑通（必填）",
            "text": "在隔离环境中加载官方 64M 权重 `out/full_sft_768.pth` 完成一次短对话，留存完整命令、参数量打印与终端回复，能指明词表、权重与入口路径。",
        },
        {
            "label": "⚡ 里程碑 ② · 设备对照完成（进阶对比）",
            "text": "同一句短提示分别用 `--device cpu` 和显式 `--device cuda:0` 各跑一次，留存各自的 `tokens/s` 速度对比记录。",
        },
    ],
    "sections": [
        {
            "id": "map",
            "nav": "1. 🗺️ 仓库全景",
            "title": "1. 🗺️ 仓库全景：一条文本怎样走完整个 MiniMind-3",
            "hint": "主线共 5 步，重训分词器已作为可选支线移出主序列",
            "intro": (
                "先把全仓几十个文件收拢成 **5 个主线环节**。"
                "第一遍先看清“每一步拿到什么、交出什么”，以及今天直接复用官方词表和权重时，哪些步骤根本不需要自己跑。"
            ),
            "kind": "stepper",
            "content": {
                "steps": [
                    {
                        "badge": "步骤 01 · 主线复用",
                        "title": "分词器（Tokenizer）",
                        "short": "文字 ↔ 数字编号（6400 词表）",
                        "files": [
                            {"label": "model/tokenizer.json", "copy": "model/tokenizer.json"},
                            {"label": "model/tokenizer_config.json", "copy": "model/tokenizer_config.json"},
                        ],
                        "detail": (
                            "神经网络只认数字，不认汉字和英文。分词器把句子切碎成词元（token，模型处理的最小文本片段）并编成整数编号，也能把编号解码回文字。"
                            "**主线训练与推理默认直接复用仓库自带的 6400 词表（6108 条字节对 BPE 合并规则）。**"
                        ),
                        "input": "原始字符串（如“你好”）或带角色的多轮对话列表 `messages`。",
                        "process": "按字节级 BPE 切分并查表编号；对话模式用 `chat_template` 拼入 `<|im_start|>` / `<|im_end|>` 等角色边界。",
                        "output": "整数序列 `input_ids`，以及用于解码还原的同一本词典。",
                        "analogy": "就像一本固定页码的「双向密码本」：查表把文字变成编号给模型看，等模型吐出新编号，再查同一本翻回文字；`chat_template` 就像聊天软件的气泡框，把“谁说的话”标清楚。",
                        "microscope_label": "真实标记样例",
                        "microscope": "开始标记 `<|im_start|>` = ID `1`  |  结束标记 `<|im_end|>` = ID `2`  |  `<think>` / `</think>` = ID `25 / 26`",
                    },
                    {
                        "badge": "步骤 02 · 数据打包",
                        "title": "数据集与标签掩码（Dataset）",
                        "short": "把 JSONL 变成输入与标准答案",
                        "files": [
                            {"label": "dataset/lm_dataset.py:40-122", "copy": "dataset/lm_dataset.py:40-122"},
                        ],
                        "detail": (
                            "训练数据以 JSONL（每行一个 JSON 对象）存放。`lm_dataset.py` 按行读取、分词、"
                            "截断或填充到统一长度，并把不需要计算损失的位置标成 `-100`。"
                        ),
                        "input": "本地 JSONL 文件（预训练文本或对话问答）+ 分词器。",
                        "process": "分词并补齐为固定长度张量；预训练屏蔽填充位（ID `0`），正常微调样本只监督助理回答与结束标记。",
                        "output": "成对样本 `(input_ids, labels)`，由 `DataLoader` 打包成一批一批送入模型。",
                        "analogy": "就像发带标准答案的练习卷：`input_ids` 是整张卷子（题目 + 回答 + 留白）；`labels` 里的 `-100` 就像贴在“题目”和“空白处”的免检贴纸，只给作答区算分。",
                        "microscope_label": "标签掩码逻辑",
                        "microscope": "提问与末尾填充位 → `label = -100`（忽略不算分）  |  正常助理回答 + 结束标记 → `label = 对应真实 ID`",
                    },
                    {
                        "badge": "步骤 03 · 模型本体",
                        "title": "神经网络架构（MiniMind）",
                        "short": "63.91M 稠密 / 198M-A64M 混合专家",
                        "files": [
                            {"label": "model/model_minimind.py:10-293", "copy": "model/model_minimind.py:10-293"},
                        ],
                        "detail": (
                            "全仓最核心的 293 行 PyTorch 实现（继承 Transformers 基类以兼容生态）。"
                            "它把整数序列转成向量，经过 8 层网络计算，最后给 6400 个候选词元各打一个原始分数（`logits`）。"
                            "也支持混合专家（MoE，每次只唤醒 4 个专家里的 1 个参与计算）架构。"
                        ),
                        "input": "一批整数编号 `input_ids`（形状 `[批大小 B, 序列长度 S]`）；训练时额外传入 `labels`。",
                        "process": "`MiniMindModel` 提取隐藏特征 → `lm_head` 输出词表原始分数 `logits` → 传入 `labels` 才错位一位算交叉熵损失。",
                        "output": "词表原始分数 `logits [B, S, 6400]`，以及可选的训练损失 `loss`（MoE 训练还带均衡辅助损失 `aux_loss`）。",
                        "analogy": "稠密模型（Dense）像做题时**全校老师一起上场**；MoE 像医院的**导诊台**，只派 4 位专科医生里最对口的 1 位出手，因此总参数更大（198M）但每次实际激活量仍接近 64M。",
                        "microscope_label": "形状流转",
                        "microscope": "`[B, S]`（整数编号） → `[B, S, 768]`（隐藏向量） → `[B, S, 6400]`（6400 个候选词原始分数）",
                    },
                    {
                        "badge": "步骤 04 · 参数学习",
                        "title": "分阶段训练脚本（Trainer）",
                        "short": "预训练 → 微调 → 偏好与强化学习",
                        "files": [
                            {"label": "trainer/train_pretrain.py:24-67", "copy": "trainer/train_pretrain.py:24-67"},
                            {"label": "trainer/train_full_sft.py:24-68", "copy": "trainer/train_full_sft.py:24-68"},
                            {"label": "trainer/trainer_utils.py:89-140", "copy": "trainer/trainer_utils.py:89-140"},
                        ],
                        "detail": (
                            "训练脚本把数据和模型接起来：一批批算损失、求梯度、改参数。"
                            "定期把推理权重写到 `out/*.pth`，同时通过 `lm_checkpoint()` 在 `checkpoints/` 写普通权重副本和可断点续训的 `_resume.pth` 状态包。"
                        ),
                        "input": "数据集 + 分词器 + 初始权重（从零随机初始化，或接上一阶段 `.pth`）。",
                        "process": "前向算 `loss` → `backward()` 算梯度 → 梯度累积与裁剪 → `optimizer.step()` 更新权重。",
                        "output": "推理/交接权重 `out/*.pth` 与断点续训状态包 `checkpoints/*_resume.pth`。",
                        "analogy": "`out/*.pth` 像学成出师后的「精简大脑快照」（约 138 MB，专门拿去推理）；`checkpoints/*_resume.pth` 像游戏的「完整存档」，还存着步数和优化器状态，断电重开能无缝续练。",
                        "microscope_label": "产出文件分工",
                        "microscope": "`out/full_sft_768.pth`（推理/下阶段基座）  |  `checkpoints/full_sft_768_resume.pth`（断点续训恢复包）",
                    },
                    {
                        "badge": "步骤 05 · 本章动手",
                        "title": "推理与对外服务（Eval & API）",
                        "short": "加载权重，逐词生成回答",
                        "files": [
                            {"label": "eval_llm.py:13-95", "copy": "eval_llm.py:13-95"},
                            {"label": "scripts/serve_openai_api.py:28-45", "copy": "scripts/serve_openai_api.py:28-45"},
                            {"label": "scripts/serve_openai_api.py:106-150", "copy": "scripts/serve_openai_api.py:106-150"},
                            {"label": "scripts/serve_openai_api.py:202-277", "copy": "scripts/serve_openai_api.py:202-277"},
                        ],
                        "detail": (
                            "**这就是 Ch00 今天要跑通的入口。**`eval_llm.py` 加载词表和 `.pth` 权重，"
                            "把你的提问变成输入序列送进 `model.generate()`，每次生成一个新词元并流式输出，直到生成结束符 `EOS (ID=2)` 或达到 `max_new_tokens` 上限。"
                        ),
                        "input": "你的提问 + 分词器目录 `./model` + 训练好的权重 `./out/full_sft_768.pth`。",
                        "process": "套用对话模板 → `model.generate()` 借助 KV Cache 复用前文计算结果、逐词采样 → `TextStreamer` 按可显示边界流式输出。",
                        "output": "终端里的流式中文回答与端到端生成速度（`tokens/s`）。",
                        "analogy": "就像「文字接龙」：每次只猜下一个词元并接回末尾，同时用 `KV Cache` 记住前面算过的上下文不用每步从头重算，直到吐出结束符 `EOS (ID=2)` 或撞到字数上限才收手。",
                        "microscope_label": "Ch00 目标闭环",
                        "microscope": "`💬: 你的提问` → `eval_llm.py` 加载 `out/full_sft_768.pth` → `🧠: 流式回答 + [Speed]: xx.xx tokens/s`",
                    },
                ],
                "side_branch": {
                    "summary": "🌿 可选支线（今天不用跑）：重训分词器 trainer/train_tokenizer.py",
                    "detail": (
                        "主线直接复用 `model/tokenizer.json`，**不要**在第一遍重训词表。"
                        "举个最小反例：如果旧词表里某个编号代表“猫”，重训后虽然总词数仍可能是 6400、参数形状还能通过加载，但同一个编号的含义已变成别的词，混用旧权重会导致编解码彻底错位。重训词表必须与新权重配套，留到第二遍 Ch07 再看。"
                    ),
                    "files": [
                        {"label": "trainer/train_tokenizer.py:1-189", "copy": "trainer/train_tokenizer.py:1-189"},
                    ],
                },
            },
        },
        {
            "id": "sandbox",
            "nav": "2. 🧭 分流沙盒",
            "title": "2. 🧭 先猜再验：eval_llm.py 的两道独立判断",
            "hint": "先做预测题，再切 4 组案例验证「加载分支」与「提示词分支」各自独立",
            "intro": (
                "新手读 `eval_llm.py` 最容易把两件事混为一谈：**① 模型权重怎么装进来（`init_model`）** 和 **② 用户的提问怎么拼成输入（`main` 对话循环）**。"
                "先猜一道启动报错题，再点下面的真实案例对照。"
            ),
            "kind": "case_sandbox",
            "content": {
                "lead_predict": {
                    "title": "动手前预测：没下载权重直接跑 eval_llm.py 会怎样？",
                    "question": "假设依赖已装好、在仓库根目录且分词器可读，但还没下载任何 `.pth` 权重，直接运行 `python eval_llm.py --load_from ./model --weight full_sft`，最先发生什么？",
                    "options": [
                        {"label": "A", "text": "A. 自动连上 HuggingFace 或 ModelScope 下载 64M 模型，下完直接对话", "correct": False},
                        {"label": "B", "text": "B. 报 `FileNotFoundError`，因为本地缺少 `./out/full_sft_768.pth`", "correct": True},
                        {"label": "C", "text": "C. 自动用随机初始化权重启动，能回复但内容全是乱码", "correct": False},
                        {"label": "D", "text": "D. 直接报 CUDA 显存不足（OOM）退出", "correct": False},
                    ],
                    "explanation": (
                        "当 `--load_from` 整理后的末级目录名恰为 `model` 时，`init_model()` 先加载分词器，"
                        "再按 `./{save_dir}/{weight}_{hidden_size}{moe_suffix}.pth` 调用 `torch.load()`，**不会自动联网下载**；"
                        "刚克隆的仓库默认缺少该权重文件，因此立刻报 `FileNotFoundError`。"
                    ),
                    "source_ref": "eval_llm.py:13-24",
                    "jump": "code-init:15",
                },
                "cases": [
                    {
                        "tab": "案例 1：./model/ + full_sft（Ch00 标准写法）",
                        "command": "--load_from ./model/ --save_dir out --weight full_sft",
                        "guess_prompt": "标准基线：两栏分别命中哪条规则？",
                        "outputs": [
                            {
                                "label": "① 权重怎么加载（init_model）",
                                "verdict": "原生 `.pth` 严格加载分支",
                                "expr": "basename(normpath('./model/')) == 'model' → True；读 ./out/full_sft_768.pth",
                                "explain": "先 `normpath` 去掉末尾斜杠再取末级目录名，恰为 `'model'`，进入 `if` 分支并 `strict=True` 加载。",
                                "ref": "eval_llm.py:15-24",
                                "jump": "code-init:15",
                            },
                            {
                                "label": "② 提示词怎么拼（main 循环）",
                                "verdict": "套用对话模板（apply_chat_template）",
                                "expr": "'pretrain' in 'full_sft' → False",
                                "explain": "权重名不含 `pretrain`，调用 `tokenizer.apply_chat_template()` 拼出用户与助理角色边界。",
                                "ref": "eval_llm.py:76-79",
                                "jump": "code-main:76",
                            },
                        ],
                    },
                    {
                        "tab": "案例 2：./backup/model + my_pretrain_smoke",
                        "command": "--load_from ./backup/model --save_dir out --weight my_pretrain_smoke",
                        "guess_prompt": "先猜：目录带了父路径 ./backup/，还走原生分支吗？权重名带前缀还算 pretrain 吗？",
                        "outputs": [
                            {
                                "label": "① 权重怎么加载（init_model）",
                                "verdict": "依然走原生 `.pth` 分支！",
                                "expr": "basename(normpath('./backup/model')) == 'model' → True；读 ./out/my_pretrain_smoke_768.pth",
                                "explain": "源码只检查**末级目录名**是不是 `'model'`，不要求整个字符串等于 `'./model'`！",
                                "ref": "eval_llm.py:15-24",
                                "jump": "code-init:15",
                            },
                            {
                                "label": "② 提示词怎么拼（main 循环）",
                                "verdict": "走纯文本续写（跳过对话模板）",
                                "expr": "'pretrain' in 'my_pretrain_smoke' → True",
                                "explain": "源码用的是子串判断 `'pretrain' in args.weight`（不是 `==`），只要名字里包含 `pretrain` 就拼 `bos_token + prompt`。",
                                "ref": "eval_llm.py:76-77",
                                "jump": "code-main:76",
                            },
                        ],
                    },
                    {
                        "tab": "案例 3：./minimind-3 + my_pretrain_smoke",
                        "command": "--load_from ./minimind-3 --weight my_pretrain_smoke",
                        "guess_prompt": "关键反直觉案例：走 HuggingFace 目录加载时，--weight 真的完全失效了吗？",
                        "outputs": [
                            {
                                "label": "① 权重怎么加载（init_model）",
                                "verdict": "HuggingFace 目录加载（else 分支）",
                                "expr": "AutoModelForCausalLM.from_pretrained('./minimind-3', trust_remote_code=True)",
                                "explain": "目录末名不是 `'model'`，**加载权重这一步**不读 `out/*.pth`，也不挂 LoRA。",
                                "ref": "eval_llm.py:28-29",
                                "jump": "code-init:28",
                            },
                            {
                                "label": "② 提示词怎么拼（main 循环）",
                                "verdict": "⚠️ 仍然生效！走纯文本续写",
                                "expr": "'pretrain' in 'my_pretrain_smoke' → True（与上面分支完全独立）",
                                "explain": "切记：`--weight` 只在加载权重时被 HF 分支忽略，进入 `main()` 第 76 行后它仍会控制提示词是否套对话模板！",
                                "ref": "eval_llm.py:76-79",
                                "jump": "code-main:76",
                                "danger": True,
                            },
                        ],
                    },
                    {
                        "tab": "案例 4：./model + --save_dir D:\\weights（Windows 踩坑）",
                        "command": "--load_from ./model --save_dir D:\\weights --weight full_sft",
                        "guess_prompt": "先猜：Windows 传盘符绝对路径给 --save_dir 会拼出什么？",
                        "outputs": [
                            {
                                "label": "① 权重怎么加载（init_model）",
                                "verdict": "❌ 拼出非法路径，打开文件报错",
                                "expr": "ckp = './D:\\weights/full_sft_768.pth' → OSError [Errno 22]",
                                "explain": "源码第 23 行无条件在 `--save_dir` 前面拼了 `'./'`，Windows 下必须传相对路径（如 `out`）。",
                                "ref": "eval_llm.py:23-24",
                                "jump": "code-init:15",
                                "danger": True,
                            },
                            {
                                "label": "② 提示词怎么拼（main 循环）",
                                "verdict": "尚未走到此步即已在启动阶段抛错退出",
                                "expr": "init_model(args) 在第 66 行失败，不会进入第 71 行对话循环",
                                "explain": "把权重放进仓库内的 `out/` 并传 `--save_dir out` 即可正常通过。",
                                "ref": "eval_llm.py:66",
                                "jump": "code-main:66",
                            },
                        ],
                    },
                ],
            },
        },
        {
            "id": "visual-sim",
            "nav": "3. 🎬 推理模拟器",
            "title": "3. 🎬 视觉互动：看清「输入提示 / 模型新生成 / 终端实际显示」三者的边界",
            "hint": "切换 3 种模式并单步推进；注意普通中文未标虚构 ID，仅真实特殊/模板标记标真实 ID",
            "intro": (
                "把**模型收到的完整输入、模型逐词追加的新内容、终端实际打印的字符**放在同一块画布里对照。"
                "特别观察两件事：① 真实采样（`do_sample=True`）按概率抽签，有时会抽中第二名而不是永远选最高分；② `--open_thinking 1` 时开头 `<think>` 在输入里，新生成的 `</think>` 在输出里。"
            ),
            "kind": "infer_sim",
            "content": {
                "legend": [
                    "灰顶条：输入提示（skip_prompt=True 不重复打印）",
                    "主色顶条：模型新生成的正文片段",
                    "琥珀顶条：新生成且 special=false（保留输出）",
                    "红顶条划线：结束符 EOS（ID=2，special=true 跳过）",
                ],
                "scenarios": {
                    "sft_no_think": {
                        "label": "full_sft · open_thinking=0",
                        "term_prefix": "💬: 你好\n🧠: ",
                        "initial_hint": "点击「单步生成 +1 词元」，观察模型如何逐词接龙并采样。",
                        "prompt_note": "输入末尾已由模板放好闭合空思考段（<think>\\n\\n</think>\\n\\n），整段灰底输入都会被 skip_prompt=True 跳过。",
                        "prompt_tokens": [
                            {"t": "<|im_start|>", "sub": "ID:1 special", "cls": "is-prompt"},
                            {"t": "user\\n你好", "sub": "输入文本", "cls": "is-prompt"},
                            {"t": "<|im_end|>", "sub": "ID:2 special", "cls": "is-prompt"},
                            {"t": "<|im_start|>", "sub": "ID:1 special", "cls": "is-prompt"},
                            {"t": "assistant\\n", "sub": "角色前缀", "cls": "is-prompt"},
                            {"t": "<think>\\n\\n</think>", "sub": "ID:25..26", "cls": "is-prompt"},
                        ],
                        "steps": [
                            {
                                "pick": {"t": "你好", "sub": "新生成", "cls": "is-gen", "show": "你好"},
                                "cands": [
                                    {"t": "你好", "p": 68, "picked": True},
                                    {"t": "哈喽", "p": 19},
                                    {"t": "很高兴", "p": 9},
                                    {"t": "请问", "p": 4},
                                ],
                                "note": "步骤 1：模型看完输入，给出 6400 个候选词分数，本步抽中概率最高的「你好」并追加到序列末尾。",
                            },
                            {
                                "pick": {"t": "，", "sub": "抽中第2名", "cls": "is-gen", "show": "，"},
                                "cands": [
                                    {"t": "！", "p": 54},
                                    {"t": "，", "p": 31, "picked": True},
                                    {"t": "呀", "p": 10},
                                    {"t": "。", "p": 5},
                                ],
                                "note": "步骤 2（关键）：因为 eval_llm.py 开启了 do_sample=True 概率采样，本步抽中了排第 2 名的「，」而非第 1 名的「！」——这就是为什么同样一句话问两次回答会略有变化。",
                            },
                            {
                                "pick": {"t": "我是 MiniMind。", "sub": "新生成片段", "cls": "is-gen", "show": "我是 MiniMind。"},
                                "cands": [
                                    {"t": "我是 MiniMind。", "p": 63, "picked": True},
                                    {"t": "有什么可以帮你？", "p": 24},
                                    {"t": "请问需要什么", "p": 9},
                                    {"t": "今天过得如何", "p": 4},
                                ],
                                "note": "步骤 3：实际生成会逐个词元推进并用 KV Cache 复用前文状态（此处为清晰演示合并展示一段正文）。",
                            },
                            {
                                "pick": {"t": "<|im_end|>", "sub": "ID:2 special", "cls": "is-eos", "show": ""},
                                "cands": [
                                    {"t": "<|im_end|>", "p": 89, "picked": True},
                                    {"t": "请问", "p": 6},
                                    {"t": "！", "p": 3},
                                    {"t": "很高兴", "p": 2},
                                ],
                                "note": "步骤 4：采到结束符 <|im_end|>（ID=2，special=true），generate() 终止循环，且 TextStreamer 因 skip_special_tokens=True 不会把它印到终端。",
                            },
                        ],
                    },
                    "sft_think": {
                        "label": "full_sft · open_thinking=1",
                        "term_prefix": "💬: 你好\n🧠: ",
                        "initial_hint": "先猜一猜：开头 <think> 和新生成的 </think>，哪一个会出现在下方黑色终端里？再单步核对。",
                        "prompt_note": "open_thinking=1 把开头 <think>（ID:25）拼进了输入提示末尾——因为它属于输入，会被 skip_prompt=True 跳过，不会出现在终端！",
                        "prompt_tokens": [
                            {"t": "<|im_start|>", "sub": "ID:1 special", "cls": "is-prompt"},
                            {"t": "user\\n你好", "sub": "输入文本", "cls": "is-prompt"},
                            {"t": "<|im_end|>", "sub": "ID:2 special", "cls": "is-prompt"},
                            {"t": "<|im_start|>", "sub": "ID:1 special", "cls": "is-prompt"},
                            {"t": "assistant\\n", "sub": "角色前缀", "cls": "is-prompt"},
                            {"t": "<think>\\n", "sub": "ID:25 在输入里", "cls": "is-prompt"},
                        ],
                        "steps": [
                            {
                                "pick": {"t": "先礼貌回应。", "sub": "思考内容", "cls": "is-gen", "show": "先礼貌回应。\n"},
                                "cands": [
                                    {"t": "先礼貌回应。", "p": 62, "picked": True},
                                    {"t": "用户在打招呼", "p": 26},
                                    {"t": "直接问好", "p": 8},
                                    {"t": "思考一下", "p": 4},
                                ],
                                "note": "步骤 1：模型紧接着输入里的 <think> 生成思考内容；终端从这一步开始显示（不包含输入里的开头 <think>）。",
                            },
                            {
                                "pick": {"t": "</think>", "sub": "ID:26 special=false", "cls": "is-tag-kept", "show": "</think>\n"},
                                "cands": [
                                    {"t": "</think>", "p": 84, "picked": True},
                                    {"t": "，", "p": 9},
                                    {"t": "。", "p": 5},
                                    {"t": "然后", "p": 2},
                                ],
                                "note": "步骤 2（重点）：模型新生成 </think>（ID=26）。因 tokenizer_config.json 里它标为 special: false，即使开了 skip_special_tokens=True 也会保留显示！",
                            },
                            {
                                "pick": {"t": "你好！", "sub": "正式回答", "cls": "is-gen", "show": "你好！"},
                                "cands": [
                                    {"t": "你好！", "p": 76, "picked": True},
                                    {"t": "你好，请问", "p": 15},
                                    {"t": "哈喽！", "p": 6},
                                    {"t": "很高兴见到你", "p": 3},
                                ],
                                "note": "步骤 3：思考结束，继续生成正式回复。",
                            },
                            {
                                "pick": {"t": "<|im_end|>", "sub": "ID:2 special", "cls": "is-eos", "show": ""},
                                "cands": [
                                    {"t": "<|im_end|>", "p": 91, "picked": True},
                                    {"t": "请问", "p": 5},
                                    {"t": "我是", "p": 3},
                                    {"t": "。", "p": 1},
                                ],
                                "note": "步骤 4：生成结束符 ID=2（special=true），终止并过滤。",
                            },
                        ],
                    },
                    "pretrain": {
                        "label": "pretrain 纯续写模式",
                        "term_prefix": "💬: 你好\n🧠: ",
                        "initial_hint": "观察 pretrain 模式下输入里没有任何 user/assistant 模板，模型会怎样续写。",
                        "prompt_note": "eval_llm.py:76-77 检测到权重名含 pretrain，跳过对话模板，直接拼 <|im_start|> + 原文。",
                        "prompt_tokens": [
                            {"t": "<|im_start|>", "sub": "ID:1 special", "cls": "is-prompt"},
                            {"t": "你好", "sub": "裸原文输入", "cls": "is-prompt"},
                        ],
                        "steps": [
                            {
                                "pick": {"t": "，世界", "sub": "文章续写", "cls": "is-gen", "show": "，世界"},
                                "cands": [
                                    {"t": "，世界", "p": 46, "picked": True},
                                    {"t": "吗？", "p": 28},
                                    {"t": "，请问", "p": 17},
                                    {"t": "！这是", "p": 9},
                                ],
                                "note": "步骤 1：预训练模型没学过“一问一答”，只会把“你好”当成文章开头接着往下写。",
                            },
                            {
                                "pick": {"t": "是一句常见的测试文本。", "sub": "继续续写", "cls": "is-gen", "show": "是一句常见的测试文本。"},
                                "cands": [
                                    {"t": "是一句常见的测试文本。", "p": 51, "picked": True},
                                    {"t": "经常出现在编程入门里。", "p": 32},
                                    {"t": "（Hello World）", "p": 12},
                                    {"t": "。", "p": 5},
                                ],
                                "note": "步骤 2：这就是为什么必须再做一轮 SFT（监督微调），模型才会学会按助理身份回答问题。",
                            },
                        ],
                    },
                },
            },
        },
        {
            "id": "code",
            "nav": "4. 🔍 源码对照",
            "title": "4. 🔍 源码 ↔ 大白话双向对照：eval_llm.py 关键两段",
            "hint": "点右栏卡片亮左栏，点左栏蓝色行号也能反向定位右栏（代码正文仍可正常拖选复制）",
            "intro": (
                "第一遍不必死抠全部 100 行，聚焦“装模型（`init_model`）”和“跑对话（`main`）”两段真实源码。"
                "为保持读代码节奏清爽，右栏只常显最关键的例子，辅助类比按需展开。"
            ),
            "kind": "code_pairs",
            "content": [
                {
                    "id": "code-init",
                    "title": "片段 A：init_model — 把词表与权重装进设备",
                    "symbol": "eval_llm.init_model",
                    "file": "eval_llm.py",
                    "start_line": 13,
                    "end_line": 32,
                    "anchors": [
                        (14, "AutoTokenizer.from_pretrained"),
                        (15, "os.path.basename"),
                        (23, "./{args.save_dir}"),
                        (29, "AutoModelForCausalLM.from_pretrained"),
                        (31, "model.half()"),
                    ],
                    "notes": [
                        {
                            "start": 14,
                            "end": 14,
                            "title": "先加载分词器",
                            "explain": "无论后面走哪条加载分支，都会先从 `--load_from`（默认 `model`）读取 `tokenizer.json` 和 `tokenizer_config.json`。",
                        },
                        {
                            "start": 15,
                            "end": 24,
                            "title": "原生 `.pth` 严格加载分支",
                            "explain": (
                                "判断归一化后的末级目录名是否恰为 `model`（区分大小写，所以 `./backup/model` 也会命中此分支）。"
                                "命中后按 `hidden_size` / `num_hidden_layers` 建空壳，再读 `./{save_dir}/{weight}_{hidden_size}{moe_suffix}.pth`。"
                                "`strict=True` 核对每个参数的键名与形状完全匹配；开头硬拼 `./` 导致 Windows 不可给 `--save_dir` 传 `D:\\...` 绝对路径。"
                            ),
                            "analogy": "先按图纸拼好空骨架，再把 6391 万个权重灌进去；`strict=True` 像卡尺安检，键名或形状有一处对不上就立刻拒收。",
                            "fold_analogy": True,
                        },
                        {
                            "start": 25,
                            "end": 29,
                            "title": "LoRA 外挂 & HuggingFace 目录分支",
                            "explain": (
                                "仅原生分支支持通过 `--lora_weight` 挂载 LoRA（低秩适配）增量。"
                                "若 `--load_from` 末名不是 `model`（如已备齐文件的 `./minimind-3`），改走 `AutoModelForCausalLM.from_pretrained()`。"
                            ),
                            "analogy": "LoRA 像贴在厚书上的便利贴补丁，不动正文只叠小增量；`from_pretrained` 则像直接拆封一整套标准成品。",
                            "fold_analogy": True,
                        },
                        {
                            "start": 30,
                            "end": 32,
                            "title": "打印参数量、半精度与评估模式",
                            "explain": (
                                "`get_model_params()` 打印 `Model Params: 63.91M`；仅 CUDA 设备调用 `.half()` 转 FP16（降低浮点参数存储，CPU 分支跳过）；"
                                "`.eval()` 切到评估行为（如关闭 Dropout），最后 `.to(args.device)` 移入目标设备。"
                            ),
                            "analogy": "`.eval()` 相当于从“练题模式”切进“考场模式”——关掉平时防死记硬背的随机遮挡（Dropout），让模型稳定输出。",
                            "fold_analogy": True,
                        },
                    ],
                },
                {
                    "id": "code-main",
                    "title": "片段 B：main 对话主循环 — 从你的提问到流式输出",
                    "symbol": "eval_llm.main",
                    "file": "eval_llm.py",
                    "start_line": 66,
                    "end_line": 94,
                    "anchors": [
                        (68, "TextStreamer"),
                        (76, "'pretrain' in args.weight"),
                        (79, "apply_chat_template"),
                        (85, "model.generate("),
                        (94, "tokens/s"),
                    ],
                    "notes": [
                        {
                            "start": 66,
                            "end": 70,
                            "title": "选模式 + 流式输出器",
                            "explain": (
                                "启动后输 `0` 跑内置 8 题，输 `1` 进入手动问答（空提示直接回车可干净退出）。"
                                "`TextStreamer(..., skip_prompt=True, skip_special_tokens=True)` 跳过输入提示，并按可显示文本边界把新生成的字词实时刷出。"
                            ),
                            "analogy": "关键对照：模板放进输入的 `<think>` 会被 `skip_prompt=True` 跳过；模型新生成的 `</think>` / `<tool_call>` 在 `tokenizer_config.json` 中标为 `special: false`，不会被 `skip_special_tokens=True` 过滤。",
                        },
                        {
                            "start": 74,
                            "end": 79,
                            "title": "独立判断提示词模式（含思考开关）",
                            "explain": (
                                "按 `--historys` 截取最近消息（`0` 表示单轮）。"
                                "第 76 行**独立检查** `'pretrain' in args.weight`（不管前面走了原生还是 HF 加载！）：命中就拼 `bos_token + prompt` 续写；否则调 `apply_chat_template()` 套对话格式，`open_thinking` 控制思考开关。"
                            ),
                            "analogy": "比如问“天空为什么是蓝色的”：`pretrain` 像刚读完百科的书呆子，可能顺手续写“，大海为什么是蓝色的……”；`full_sft` 看到 `assistant\\n` 就知道轮到自己正经回答。",
                        },
                        {
                            "start": 81,
                            "end": 90,
                            "title": "编码进设备 + 自回归生成",
                            "explain": (
                                "第 81 行把文本转成 PyTorch 张量并 `.to(args.device)`。"
                                "第 85–90 行调用 `model.generate()`（带 `@torch.inference_mode()`，不更新参数），开启 `do_sample=True` 概率抽样，原生实现默认带 `top_k=50`。"
                            ),
                        },
                        {
                            "start": 91,
                            "end": 94,
                            "title": "截取新回答并计算端到端速度",
                            "explain": (
                                "`generated_ids[0]` 包含“原输入 + 新回答”，用切片 `[len(inputs['input_ids'][0]):]` 只解码新生成部分并存入 `conversation`。"
                                "`tokens/s` 分母覆盖从 `generate()` 前到解码和记录更新完的整段耗时。"
                            ),
                        },
                    ],
                },
            ],
        },
        {
            "id": "experiment",
            "nav": "5. 🧪 动手实验",
            "title": "5. 🧪 Windows 11 + RTX 4060 Ti 动手实验与留证",
            "hint": "宽屏左命令右留证；跑完一步勾一步，最后一键导出 Markdown 贴进学习进度.md",
            "intro": (
                "严格使用 `uv` 隔离环境，**不碰全局 pip**，也**暂不直接 `install -r requirements.txt`**"
                "（`torch` 被注释且 `ujson==5.1.0` 无 Windows Python 3.11 预编译包）。"
                "步骤 1 支持逐条复制防批量失败难定位；步骤 3 保持完整顺序确保校验通过才落盘。"
            ),
            "kind": "experiment",
            "content": {
                "workdir": "`d:\\MarksFilesLocal\\learn\\minimind`（仓库根目录，PowerShell）",
                "dependencies": "`torch==2.6.0`（CUDA 12.6）、`transformers==4.57.6`、`jinja2==3.1.2`、`numpy==1.26.4`",
                "inputs": "官方 64M 原生权重 `full_sft_768.pth`（137,683,346 字节，SHA-256 校验后落盘 `./out/`）+ `./model/` 分词器",
                "outputs": "① 首次推理跑通（必填）② CPU 与 RTX 4060 Ti `tokens/s` 对照记录（进阶）",
                "verification": "① `cuda_build: 12.6` 且 `cuda_ok: True` ② 打印并核对实算 SHA-256 ③ 留存 CPU / GPU 各自命令与输出",
                "test_status": "未实测（跑完在右侧填入输出并导出留证）",
                "test_status_kind": "untested",
                "troubleshooting_title": "🛠️ 迷你排障表（报错先查这 4 处）",
                "commands": [
                    {
                        "title": "步骤 1｜建 uv 隔离环境并装最小推理依赖（建议逐条执行）",
                        "subcommands": [
                            "Set-Location \"d:\\MarksFilesLocal\\learn\\minimind\"",
                            "uv venv --python 3.11.9 .venv",
                            "uv pip install --python .venv\\Scripts\\python.exe torch==2.6.0 --index-url https://download.pytorch.org/whl/cu126",
                            "uv pip install --python .venv\\Scripts\\python.exe transformers==4.57.6 jinja2==3.1.2 numpy==1.26.4",
                        ],
                        "note": "直接调用 `.venv\\Scripts\\python.exe` 绕开 PowerShell 脚本执行策略限制；逐条跑确保每步返回成功再走下一条。",
                        "log_placeholder": "记录安装是否成功（如：.venv 已建，4 个核心包安装无报错）",
                    },
                    {
                        "title": "步骤 2｜验收 PyTorch、CUDA 发行版与 RTX 4060 Ti",
                        "code": (
                            ".venv\\Scripts\\python.exe -c \"import torch, transformers, numpy; "
                            "print('torch:', torch.__version__, 'cuda_build:', torch.version.cuda, "
                            "'cuda_ok:', torch.cuda.is_available(), "
                            "'gpu:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'CPU', "
                            "'transformers:', transformers.__version__)\""
                        ),
                        "note": "期望看到 `torch: 2.6.0+cu126`、`cuda_build: 12.6`、`cuda_ok: True`、`gpu: NVIDIA GeForce RTX 4060 Ti`、`transformers: 4.57.6`。",
                        "log_placeholder": "贴入终端输出的完整一行版本与 GPU 信息",
                    },
                    {
                        "title": "步骤 3｜安全下载官方 64M 原生权重并打印实算 SHA-256（保持整块执行）",
                        "code": (
                            "New-Item -ItemType Directory -Force -Path out | Out-Null\n"
                            "$expectedHash = \"5B8C49F6C9D965092E651CAFEEAEB8705558632B3FD4AC8AB319CBC5A3CBC4A0\"\n"
                            "# 主入口：Hugging Face 官方直链（137,683,346 字节）\n"
                            "$url = \"https://huggingface.co/jingyaogong/minimind-3-pytorch/resolve/main/full_sft_768.pth\"\n"
                            "# 备用国内镜像（如上面不通，先删旧 .part 再换此行，仍用同一 SHA-256 校验）：\n"
                            "# $url = \"https://www.modelscope.cn/models/gongjy/minimind-3-pytorch/resolve/master/full_sft_768.pth\"\n"
                            "curl.exe --fail -L -o out\\full_sft_768.pth.part $url\n"
                            "if ($LASTEXITCODE -ne 0) { throw \"下载失败，退出码: $LASTEXITCODE\" }\n"
                            "$actualHash = (Get-FileHash -Algorithm SHA256 out\\full_sft_768.pth.part).Hash\n"
                            "if ($actualHash -ne $expectedHash) { throw \"SHA-256 不匹配！实得: $actualHash\" }\n"
                            "Move-Item -Force out\\full_sft_768.pth.part out\\full_sft_768.pth\n"
                            "Write-Output \"校验通过！文件: out\\full_sft_768.pth | SHA256: $actualHash\""
                        ),
                        "note": "先写 `.part`、加 `--fail` 拦错误页、打印并核对实算 SHA-256 通过后再重命名为正式 `.pth`。",
                        "log_placeholder": "贴入“校验通过！文件: ... | SHA256: ...”这一行",
                    },
                    {
                        "title": "步骤 4A｜CPU 基线推理（里程碑 ② 对照项；输 1 进手动模式，空行回车退出）",
                        "code": (
                            ".venv\\Scripts\\python.exe -X utf8 eval_llm.py "
                            "--load_from ./model --save_dir out --weight full_sft "
                            "--hidden_size 768 --num_hidden_layers 8 --use_moe 0 "
                            "--max_new_tokens 64 --historys 0 --open_thinking 0 --device cpu"
                        ),
                        "note": "建议固定问同一句（如“你好，简单介绍一下你自己”）。看到 `Model Params: 63.91M`、回复与 `[Speed]` 后，在空提示直接回车退出。`64` 词元上限下回答截断属正常。",
                        "log_placeholder": "记录 CPU 实测输出摘要与 [Speed]: xx.xx tokens/s",
                    },
                    {
                        "title": "步骤 4B｜RTX 4060 Ti 显卡推理（里程碑 ① 必填；显式 --device cuda:0）",
                        "code": (
                            ".venv\\Scripts\\python.exe -X utf8 eval_llm.py "
                            "--load_from ./model --save_dir out --weight full_sft "
                            "--hidden_size 768 --num_hidden_layers 8 --use_moe 0 "
                            "--max_new_tokens 64 --historys 0 --open_thinking 0 --device cuda:0"
                        ),
                        "note": "显式传 `--device cuda:0` 防止 CUDA 异常时静默回退 CPU。因入口每轮重设随机种子并开启抽样，GPU 与 CPU 回复措辞略有不同属正常，重点对比速度。",
                        "log_placeholder": "记录 RTX 4060 Ti 实测回复摘要与 [Speed]: xx.xx tokens/s",
                    },
                ],
                "troubleshooting": [
                    {
                        "symptom": "`FileNotFoundError: './out/full_sft_768.pth'` 或 `OSError [Errno 22]` 拼出 `./D:\\...`",
                        "check": "核查当前目录是否为仓库根 `d:\\MarksFilesLocal\\learn\\minimind`；确认 `out\\full_sft_768.pth` 已落盘且 `--save_dir` 传相对路径（如 `out`）。",
                        "ref": "eval_llm.py:23-24",
                    },
                    {
                        "symptom": "`RuntimeError: Error(s) in loading state_dict`（或反序列化失败）",
                        "check": "先用 `Get-FileHash -Algorithm SHA256 out\\full_sft_768.pth` 核对完整性；再核参数匹配 `--hidden_size 768 --num_hidden_layers 8 --use_moe 0`。",
                        "ref": "eval_llm.py:16-24",
                    },
                    {
                        "symptom": "`cuda_ok: False` 或 `--device cuda:0` 报 CUDA 不可用",
                        "check": "看步骤 2 的 `cuda_build`：为 `None` 说明装了 CPU 版，带 `--index-url https://download.pytorch.org/whl/cu126` 重装；为 `12.6` 则跑 `nvidia-smi` 查驱动。",
                        "ref": "eval_llm.py:51",
                    },
                    {
                        "symptom": "终端中文或 Emoji 异常 / 编码报错",
                        "check": "命令带 `-X utf8` 固定 Python 默认 UTF-8 编码；若仍显示方块，换在 Windows Terminal 或 WezTerm 中运行并核查终端字体。",
                        "ref": "eval_llm.py:70-83",
                    },
                ],
            },
        },
        {
            "id": "quiz",
            "nav": "6. 📝 随堂小测",
            "title": "6. 📝 随堂小测（考迁移判断，保留首次误判轨迹）",
            "hint": "改选正确后，小结仍会保留你第一次的误判，方便沉淀高价值知识卡",
            "intro": (
                "三道题刻意避开死记按钮，直接考你能不能把规则迁移到没见过的新输入上。"
                "答完点“生成自测与纠错小结”，预测题的理由和首次误判都会一并汇总。"
            ),
            "kind": "quiz",
            "content": {
                "questions": [
                    {
                        "short_title": "末级目录名迁移判断",
                        "ref": "eval_llm.py:15-24",
                        "question": "假设你把分词器复制了一份到 `./backup/model` 目录，然后运行 `eval_llm.py --load_from ./backup/model --save_dir out --weight full_sft`，`init_model()` 会走哪条加载分支？",
                        "options": [
                            {
                                "label": "A",
                                "text": "走 `else` 分支，用 `AutoModelForCausalLM.from_pretrained('./backup/model')` 加载",
                                "correct": False,
                                "explain": "看 `eval_llm.py:15`：`os.path.basename(os.path.normpath('./backup/model'))` 结果仍是 `'model'`，并不会进入 `else` 分支。",
                            },
                            {
                                "label": "B",
                                "text": "依然走原生 `.pth` 分支，去读 `./out/full_sft_768.pth`",
                                "correct": True,
                                "explain": "迁移判断正确！`eval_llm.py:15` 只比对路径归一化后的**末级目录名**是否等于 `'model'`，与父目录 `./backup/` 无关。",
                            },
                            {
                                "label": "C",
                                "text": "直接报错，因为脚本只允许传 `./model` 这个固定字符串",
                                "correct": False,
                                "explain": "源码不是做整串相等判断，而是先 `normpath` 再 `basename`（`eval_llm.py:15`）。",
                            },
                        ],
                    },
                    {
                        "short_title": "HF 加载与 --weight 独立性",
                        "ref": "eval_llm.py:28-29, 76-79",
                        "question": "假设 `./minimind-3` 已备齐兼容的分词器和 Transformers 权重。如果你运行 `eval_llm.py --load_from ./minimind-3 --weight my_pretrain_test`，下面哪项描述符合源码？",
                        "options": [
                            {
                                "label": "A",
                                "text": "权重从 `./minimind-3` 加载，并且 `--weight` 在整个脚本里完全不起作用，提示词走对话模板",
                                "correct": False,
                                "explain": "常见误区！`init_model()` 里确实不读 `out/*.pth`，但进入 `main()` 第 76 行仍会检查 `'pretrain' in args.weight`。",
                            },
                            {
                                "label": "B",
                                "text": "权重改回从 `./out/my_pretrain_test_768.pth` 加载",
                                "correct": False,
                                "explain": "`eval_llm.py:15` 看的是 `--load_from` 末级目录名（`'minimind-3' != 'model'`），因此加载阶段走第 29 行的 HF 目录分支。",
                            },
                            {
                                "label": "C",
                                "text": "权重从 `./minimind-3` 加载，但因 `--weight` 含 `'pretrain'` 子串，第 76 行仍会把提示词拼成 `bos_token + prompt` 续写模式",
                                "correct": True,
                                "explain": "抓住了最容易忽略的隐藏联动！“怎么装权重（`eval_llm.py:15-29`）”和“怎么拼提示词（`eval_llm.py:76-79`）”是两道完全独立的判断。",
                            },
                        ],
                    },
                    {
                        "short_title": "open_thinking 与 skip_special_tokens",
                        "ref": "eval_llm.py:68, model/tokenizer_config.json:174-224",
                        "question": "`eval_llm.py:68` 的 `TextStreamer` 同时设置了 `skip_prompt=True` 和 `skip_special_tokens=True`。开启 `--open_thinking 1` 时，哪一种说法符合源码？",
                        "options": [
                            {
                                "label": "A",
                                "text": "模板拼在输入末尾的开头 `<think>` 会被 `skip_prompt=True` 跳过；模型随后新生成的 `</think>` 或 `<tool_call>` 因配置为 `special: false`，不会被 `skip_special_tokens=True` 过滤",
                                "correct": True,
                                "explain": "精准！`model/tokenizer_config.json:174-224` 与 `333` 确认：开头 `<think>` 属于输入提示（被 `skip_prompt=True` 跳过），而 `<think>`/`</think>`（ID 25/26）和 `<tool_call>`/`</tool_call>`（ID 21/22）都是 `special: false`，新生成部分会原样保留。",
                            },
                            {
                                "label": "B",
                                "text": "所有带尖括号的 `<think>` 和 `<tool_call>` 都是 special token，会被 `skip_special_tokens=True` 全部吞掉",
                                "correct": False,
                                "explain": "是否过滤取决于 `model/tokenizer_config.json:174-224` 的 `special` 布尔值，而不是尖括号外观。ID `0/1/2` 才是 `special: true`。",
                            },
                            {
                                "label": "C",
                                "text": "`TextStreamer` 会打印输入提示里的开头 `<think>`，但吞掉模型生成的 `</think>`",
                                "correct": False,
                                "explain": "刚好说反了：输入整段被 `skip_prompt=True` 跳过，而新生成的 `</think>` 因 `special: false` 会被保留输出。",
                            },
                        ],
                    },
                ],
                "oral_challenge": {
                    "prompt": (
                        "假设你问同一句话「天空为什么是蓝色的」，分别用 `--weight pretrain` 和 `--weight full_sft` 跑 `eval_llm.py`。"
                        "请说出两种模式下输入文本的开头大致长什么样，以及为什么预训练权重不能直接套对话模板。"
                    ),
                    "hint": (
                        "看 `eval_llm.py:76-79`：含 `pretrain` 时直接拼 `tokenizer.bos_token + prompt`（即 `<|im_start|>天空为什么是蓝色的`），走纯文本续写；"
                        "不含 `pretrain` 时调用 `apply_chat_template()` 套入 `<|im_start|>user\\n...<|im_end|>\\n<|im_start|>assistant\\n...` 对话模板。"
                        "因为预训练阶段模型只学过顺着语料往下续写，还没学过问答角色格式。"
                    ),
                    "ref": "eval_llm.py:76-79",
                    "jump": "code-main:76",
                },
            },
        },
        {
            "id": "review",
            "nav": "7. 💬 讨论补充",
            "title": "7. 💬 讨论补充与常见问题沉淀",
            "hint": "活讲义沉淀区：后续你在 Ch00 讨论里追问出的要点会持续回写于此",
            "kind": "discussion_notes",
            "content": [
                {
                    "q": "为什么同样一句话在 CPU 和 GPU 上各跑一次，模型回答的措辞可能不一样？",
                    "a": "看 `eval_llm.py:72` 和 `87`：每次循环都会调用 `setup_seed(random.randint(0, 31415926))` 重设随机种子，并且 `generate()` 开启了 `do_sample=True` 概率采样（可能抽中排第 2、第 3 的候选词），因此两次回答不同完全正常，验收设备对照时重点看是否流畅生成以及 `tokens/s` 差异。",
                    "ref": "eval_llm.py:72, 87",
                    "jump": "code-main:81",
                },
                {
                    "q": "为什么不直接 `pip install -r requirements.txt` 一把装完？",
                    "a": "实核 `requirements.txt` 发现两点坑：① `torch` 本身被注释在第 34 行，不会自动装 CUDA 版；② `ujson==5.1.0` 在 PyPI 没有 CPython 3.11 的 Windows 预编译轮子，容易触发本地 C 编译失败，而主线原生推理与训练根本没有导入它。按章节用 `uv` 装最小集合最干净。",
                    "ref": "requirements.txt:26, 34",
                },
            ],
        },
        {
            "id": "glossary",
            "nav": "8. 📚 术语与卡片",
            "title": "8. 📚 术语速查与知识卡候选（默认折叠）",
            "hint": "经实操或讨论确认后，随时喊我「导出知识卡」",
            "kind": "folds",
            "content": {
                "glossary": [
                    {
                        "term": "Tokenizer（分词器）",
                        "plain": "把自然语言切碎并映射成整数 ID（以及解码回文字）的双向词典；MiniMind 共 6400 项、6108 条 BPE 合并规则。",
                        "where": "model/tokenizer.json",
                    },
                    {
                        "term": "Token（词元）",
                        "plain": "分词器切出来的最小文本单位，可能是汉字、字节片段、英文词根或标点。",
                        "where": "eval_llm.py:81, 93",
                    },
                    {
                        "term": "Weight / Checkpoint（权重 `.pth`）",
                        "plain": "训练后保存的参数数字文件；`out/*.pth` 用于推理/交接，`checkpoints/*_resume.pth` 用于断点续训。",
                        "where": "eval_llm.py:23-24",
                    },
                    {
                        "term": "Inference（推理）与 `.eval()`",
                        "plain": "用已有权重生成回答的过程（`generate()` 带 `@torch.inference_mode()` 不更新参数）；`.eval()` 切换评估行为（关 Dropout）。",
                        "where": "eval_llm.py:32, model/model_minimind.py:261",
                    },
                    {
                        "term": "FP16 / `.half()`（半精度浮点）",
                        "plain": "用 16 位存小数参数以减少显存参数占用；`eval_llm.py:31` 仅在 CUDA 设备调用。",
                        "where": "eval_llm.py:31",
                    },
                    {
                        "term": "TextStreamer（流式输出器）",
                        "plain": "按换行、空格、中文字符等可显示边界逐步把生成结果刷到终端的工具。",
                        "where": "eval_llm.py:68, 87",
                    },
                ],
                "cards": [
                    {
                        "title": "eval_llm.py 加载分支与提示词分支相互独立",
                        "myth": "以为切到 HF 目录加载后 `--weight` 完全失效，或以为只有 `./model` 才会走原生分支",
                        "fact": "`init_model()` 仅看 `--load_from` 归一化后的末级目录名是否恰为 `model`；`main()` 独立检查 `'pretrain' in args.weight` 决定提示词模板。",
                        "counterexample": "`--load_from ./backup/model` 仍走原生分支；`--load_from ./minimind-3 --weight my_pretrain_smoke` 走 HF 加载但仍触发纯文本续写。",
                        "ref": "eval_llm.py:15, 28-29, 76-79",
                    },
                    {
                        "title": "输入里的 <think> vs 生成出的 </think> / <tool_call>",
                        "myth": "以为开启 `skip_special_tokens=True` 会把所有带尖括号的标记全部吞掉",
                        "fact": "模板拼在输入末尾的 `<think>` 属于提示，会被 `skip_prompt=True` 跳过；而新生成的 `</think>`/`<tool_call>` 在词表配置中是 `special: false`，不会被 `skip_special_tokens=True` 过滤。",
                        "counterexample": "`--open_thinking 1` 下终端看不到输入里的开头 `<think>`，但能看到模型新生成的 `</think>`，同时看不到真正的结束符 `<|im_end|>`（ID=2，`special: true`）。",
                        "ref": "eval_llm.py:68, model/tokenizer_config.json:174-224",
                    },
                ],
            },
        },
    ],
    "handoff": {
        "summary": (
            "完成 Ch00 后，你手里就有了一个**装好 CUDA PyTorch 的 `.venv` 隔离环境**，以及一份**跑通验证的 64M 推理基线**。"
            "在 `eval_llm.py:81` 你刚刚见到了 `return_tensors=\"pt\"` 和 `.to(args.device)` —— "
            "下一章我们将用 20–30 分钟把这套 PyTorch 张量、形状、设备和单步梯度更新机制彻底打通，再顺滑进入数据集与模型本体。"
        ),
        "next_label": "Ch01｜PyTorch 最小桥接（张量、形状、设备与单步梯度更新）",
    },
}
