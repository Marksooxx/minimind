"""Ch00 chapter specification: Environment Setup & First Inference."""

CHAPTER = {
    "code": "Ch00",
    "title": "环境搭建与首次推理",
    "stage": "第一遍 · 全景鸟瞰与主线跑通",
    "env_badge": "环境：Windows 11 + RTX 4060 Ti 8GB",
    "output_filename": "ch00_overview.html",
    "core_question": (
        "这个仓库里几十个文件是怎么串成一条流水线的？"
        "怎样在你的 Windows 11 + RTX 4060 Ti（8GB）上，用干净的隔离环境让 64M 模型第一次开口回答问题？"
    ),
    "observable_outcome": (
        "在本地终端跑通 `eval_llm.py`，加载官方 64M 原生权重 `full_sft_768.pth`（137,683,346 字节），"
        "亲眼看到参数量打印（`63.91M`）、流式中文回复以及生成速度（`tokens/s`）。"
    ),
    "prerequisite": (
        "已克隆本仓库到 `d:\\MarksFilesLocal\\learn\\minimind`，系统已安装 Python 3.11.9 与 `uv` 0.8.14。"
    ),
    "acceptance_evidence": (
        "保存一次成功运行的命令与终端输出（含 CPU 基线与 GPU 对比），并能准确指出分词器目录、权重文件路径和推理脚本入口。"
    ),
    "sections": [
        {
            "id": "map",
            "nav": "仓库全景",
            "title": "1. 仓库全景：一条文本怎样走完整个 MiniMind-3",
            "hint": "点击任意环节或按“下一步”步进",
            "intro": (
                "先把全仓几十个文件收拢成 **5 个主线环节 + 1 条可选支线**。"
                "第一遍先看清“每一步拿到什么、交出什么”，数学推导和分支细节留到后面逐章拆开。"
            ),
            "kind": "stepper",
            "content": {
                "steps": [
                    {
                        "badge": "环节 01 · 主线复用",
                        "title": "分词器（Tokenizer）",
                        "short": "文字 ↔ 数字编号（6400 词表）",
                        "files": [
                            {"label": "model/tokenizer.json", "copy": "model/tokenizer.json"},
                            {"label": "model/tokenizer_config.json", "copy": "model/tokenizer_config.json"},
                        ],
                        "detail": (
                            "神经网络只认数字，不认汉字和英文。分词器就像一本 6400 条的密码本，"
                            "把句子切碎成词元（token，模型处理的最小文本片段）并编成整数编号，也能把编号翻译回文字。"
                            "**主线训练与推理默认直接复用仓库自带的这份词表。**"
                        ),
                        "input": "原始字符串（如“你好”）或带角色的多轮对话列表 `messages`。",
                        "process": "按字节对编码（BPE，把高频字符片段合并成词条的切分法）切分并查表编号；对话模式用 `chat_template` 拼入角色边界。",
                        "output": "一串整数列表 `input_ids`，以及用于把数字解码回文字的同一本词典。",
                        "analogy": "就像一本固定页码的「双向密码本」（6400 条）：查表把“你好”翻成编号给模型看，等模型吐出新编号，再查同一本密码本翻回人类能读的汉字。`chat_template` 就像微信聊天的“气泡框”，负责把“用户说的”和“AI 说的”用边界标清楚。",
                        "microscope": "原文 `\"你好\"`  →  词元编号 `[3189, 1024]`（示意 ID，实际以 6400 词表编码为准）",
                    },
                    {
                        "badge": "支线 · 按需重训",
                        "title": "训练新分词器（默认跳过）",
                        "short": "换全新词表时才跑，词表与权重必须配套",
                        "optional": True,
                        "files": [
                            {"label": "trainer/train_tokenizer.py:1-189", "copy": "trainer/train_tokenizer.py:1-189"},
                        ],
                        "detail": (
                            "很多人误以为每次训练模型都要先跑 `train_tokenizer.py`。实际上它是**可选支线**："
                            "如果重训词表，即使词表大小还是 6400，同一个数字 ID 对应的词也全变了，**必须与重新训练的权重配套使用，不可和官方权重混用**。"
                            "第二遍 Ch07 再专门拆解它。"
                        ),
                        "input": "大规模文本或对话语料文件（路径按运行时的当前工作目录解析）。",
                        "process": "统计高频片段并生成 6400 词表项与 6108 条合并规则。",
                        "output": "新分词器目录 `../model_learn_tokenizer/`（与主线 `model/` 分开存放）。",
                        "analogy": "举个例子：旧密码本里 `88` 号代表“猫”；你重训了一本新密码本，新本子里 `88` 号变成了“冰箱”。官方权重脑子里背的还是旧本子，混用后你问它“猫吃什么”，它收到的却是“冰箱吃什么”，回答必然牛头不对马嘴。",
                        "microscope": "海量语料  →  生成全新 `tokenizer.json`（编号重排，旧权重不可直接复用）",
                    },
                    {
                        "badge": "环节 02 · 数据打包",
                        "title": "数据集与标签掩码（Dataset）",
                        "short": "把 JSONL 变成输入与标准答案",
                        "files": [
                            {"label": "dataset/lm_dataset.py:40-122", "copy": "dataset/lm_dataset.py:40-122"},
                        ],
                        "detail": (
                            "训练数据以 JSONL（每行一个 JSON 对象）存放。`lm_dataset.py` 负责按行读取、调用分词器、"
                            "截断或填充到统一长度，并把不需要计算损失的位置标成 `-100`。"
                        ),
                        "input": "本地 JSONL 文件（预训练文本或对话问答）+ 分词器。",
                        "process": "分词并补齐为固定长度的多维数字数组（张量）；预训练屏蔽填充位，正常微调样本只监督助理回答与结束标记。",
                        "output": "成对样本 `(input_ids, labels)`，由 `DataLoader` 打包成一批一批送入模型。",
                        "analogy": "就像老师给学生发带标准答案的练习卷：`input_ids` 是整张卷子（题目 + 回答 + 末尾留白）；`labels` 里的 `-100` 就像批改时贴在“题目”和“空白处”的免检贴纸——只给学生的作答区打分，不逼它背题目，也不逼它学空白。",
                        "microscope": "`input_ids=[1, ..., 3189, 2, 0, 0]`  |  `labels=[-100, ..., 3189, 2, -100, -100]`（`-100` 不算分）",
                    },
                    {
                        "badge": "环节 03 · 模型本体",
                        "title": "神经网络架构（MiniMind）",
                        "short": "63.91M 稠密 / 198M-A64M 混合专家",
                        "files": [
                            {"label": "model/model_minimind.py:10-293", "copy": "model/model_minimind.py:10-293"},
                        ],
                        "detail": (
                            "全仓最核心的 293 行 PyTorch 实现（继承 Transformers 基类以兼容生态）。"
                            "它把整数序列转成向量，经过 8 层网络计算，最后给 6400 个候选词元各打一个原始分数（`logits`）。"
                            "它也支持混合专家（MoE，每次只挑一小部分专家网络参与计算）架构。"
                        ),
                        "input": "一批整数编号 `input_ids`（形状为 `[批大小 B, 序列长度 S]`）；训练时额外传入 `labels`。",
                        "process": "`MiniMindModel` 计算隐藏特征 → `lm_head` 输出每个候选词元的原始分数 `logits` → 传入 `labels` 才错位一位算交叉熵损失。",
                        "output": "词表原始分数 `logits [B, S, 6400]`，以及可选的训练损失 `loss`（MoE 训练还带均衡辅助损失 `aux_loss`）。",
                        "analogy": "Dense（稠密模型）像做题时**全校老师一起上场讨论**；MoE（混合专家）像医院的**导诊台**——来一个词元，先看它属于哪科，只派 4 位专科医生里最对口的 1 位出手。所以 MoE 总知识量更大（198M），但每次干活的算力开销仍接近 64M。输出 `logits` 就像 6400 个候选词的“原始倾向分”，分越高越可能被选中。",
                        "microscope": "形状变换：`[1, 6]`（整数） → `[1, 6, 768]`（向量） → `[1, 6, 6400]`（6400 个候选词分数）",
                    },
                    {
                        "badge": "环节 04 · 参数学习",
                        "title": "分阶段训练脚本（Trainer）",
                        "short": "预训练 → 微调 → 偏好与强化学习",
                        "files": [
                            {"label": "trainer/train_pretrain.py:24-67", "copy": "trainer/train_pretrain.py:24-67"},
                            {"label": "trainer/train_full_sft.py:24-68", "copy": "trainer/train_full_sft.py:24-68"},
                            {"label": "trainer/trainer_utils.py:89-140", "copy": "trainer/trainer_utils.py:89-140"},
                        ],
                        "detail": (
                            "训练脚本把数据和模型接起来：一批批算损失、求梯度、改参数。"
                            "定期把推理权重写到 `out/*.pth`，同时通过 `lm_checkpoint()` 在 `checkpoints/` 写一份普通权重副本和一份可断点续训的 `_resume.pth` 状态包。"
                        ),
                        "input": "数据集 + 分词器 + 初始权重（从零随机初始化，或接上一阶段 `.pth`）。",
                        "process": "前向算 `loss` → `backward()` 算梯度 → 梯度累积与裁剪 → `optimizer.step()` 更新权重。",
                        "output": "推理/交接权重 `out/*.pth` 与断点续训状态包 `checkpoints/*_resume.pth`。",
                        "analogy": "`out/*.pth` 像学成出师后的「精简大脑快照」（138 MB，专门拿去聊天推理）；`checkpoints/*_resume.pth` 像游戏的「完整进度存档」（除了大脑快照，还记着练到第几轮第几步、优化器当时的惯性动量，断电重启能无缝接着练）。",
                        "microscope": "`loss: 6.82 → 2.41 → 1.35`  →  保存 `out/full_sft_768.pth`（138 MB）",
                    },
                    {
                        "badge": "环节 05 · 本章动手",
                        "title": "推理与对外服务（Eval & API）",
                        "short": "加载权重，逐字生成回答",
                        "files": [
                            {"label": "eval_llm.py:13-95", "copy": "eval_llm.py:13-95"},
                            {"label": "scripts/serve_openai_api.py:28-45", "copy": "scripts/serve_openai_api.py:28-45"},
                            {"label": "scripts/serve_openai_api.py:106-150", "copy": "scripts/serve_openai_api.py:106-150"},
                            {"label": "scripts/serve_openai_api.py:202-277", "copy": "scripts/serve_openai_api.py:202-277"},
                        ],
                        "detail": (
                            "**这就是 Ch00 今天马上要跑通的入口！**`eval_llm.py` 把词表和 `.pth` 权重装进内存/显存，"
                            "把你的问题编成数字喂给 `model.generate()`，循环猜下一个词元并流式打印到终端。"
                        ),
                        "input": "你的提问 + 分词器目录 `./model` + 训练好的权重 `./out/full_sft_768.pth`。",
                        "process": "套用对话模板 → `model.generate()` 取末位原始分数采样下一个词元 → `TextStreamer` 按可显示边界流式输出。",
                        "output": "终端里的流式中文回答与端到端生成速度（`tokens/s`）。",
                        "analogy": "大语言模型回答问题本质上是在玩「文字接龙」：你出开头“你好”，它猜出第一个词“你好”贴回末尾，再重读整句猜出“！”，一直接到自己吐出“句号/结束符”才收手。`TextStreamer` 就像同声传译，凑出能显示的字词就边译边显示，不用干等整段说完。",
                        "microscope": "`💬: 你好`  →  逐词循环采样  →  `🧠: 你 → 好 → ！ → 我是 → MiniMind`",
                    },
                ]
            },
        },
        {
            "id": "visual-sim",
            "nav": "推理动画",
            "title": "2. 视觉互动：亲眼看懂模型怎样“一个字一个字蹦出来”",
            "hint": "切换模式和思考开关，点“自动逐步生成”或“单步生成”观察",
            "intro": (
                "别先死背文字！直接点下面的**自回归推理模拟器**，看看你输入“你好”之后，"
                "`eval_llm.py` 怎样拼模板、怎样每一步从 6400 个候选词里选出 1 个词元拼回末尾，以及 `pretrain` / `full_sft` 和 `--open_thinking` 的真实差别。"
            ),
            "kind": "infer_sim",
            "content": {},
        },
        {
            "id": "predict",
            "nav": "先猜一步",
            "title": "3. 先猜一步：不下载权重直接跑 eval_llm.py 会怎样？",
            "hint": "先选出你的预测并想一句理由，再核对源码",
            "intro": (
                "动手前先建立直觉。假设你刚装好 Python 依赖、在仓库根目录且分词器可读，但还没下载任何 `.pth` 权重，"
                "直接运行 `python eval_llm.py --load_from ./model --weight full_sft`，你觉得最先会发生什么？"
            ),
            "kind": "predict",
            "content": {
                "title": "动手前预测（选一项，再点核对）",
                "question": "依赖已装好但还没下载权重，直接运行原生推理命令时程序第一反应是？",
                "options": [
                    {"text": "A. 自动连上 HuggingFace 或 ModelScope 下载 64M 模型，下完直接对话", "correct": False},
                    {"text": "B. 报 `FileNotFoundError`，因为本地缺少 `./out/full_sft_768.pth`", "correct": True},
                    {"text": "C. 自动用随机初始化权重启动，能回复但内容全是乱码", "correct": False},
                    {"text": "D. 直接报 CUDA 显存不足（OOM）退出", "correct": False},
                ],
                "explanation": (
                    "当 `--load_from` 末级目录名恰为 `model` 时，`init_model()` 先加载分词器，"
                    "再按 `./{save_dir}/{weight}_{hidden_size}{moe_suffix}.pth` 调用 `torch.load()`，**不会自动联网下载**；"
                    "刚克隆的仓库不含 `out/`（哪怕目录存在但缺该文件也一样），因此立刻在读取权重时报 `FileNotFoundError`。"
                ),
                "source_ref": "eval_llm.py:13-24",
            },
        },
        {
            "id": "sandbox",
            "nav": "路径沙盒",
            "title": "4. 视觉沙盒：点一点参数，看 init_model() 走哪条路",
            "hint": "点左侧任意参数按钮，右侧实时算出路径、架构与踩坑预警",
            "intro": (
                "新手最常踩的坑就是把 `--load_from`、`--save_dir`、`--weight` 和 `--device` 混在一起。"
                "在下面随便点点组合（特别试试把 `--save_dir` 切成 `D:\\weights`），直观感受 `eval_llm.py:13-32` 的真实分流逻辑。"
            ),
            "kind": "path_sandbox",
            "content": {},
        },
        {
            "id": "code",
            "nav": "源码对照",
            "title": "5. 源码 ↔ 大白话对照：读懂 eval_llm.py 关键两段",
            "hint": "点击右侧任意卡片，左侧高亮对应源码行",
            "intro": (
                "第一遍不必逐行死抠全部 100 行，只看决定“模型怎么装进来”和“回答怎么吐出来”的两段核心代码。"
                "左侧代码在生成讲义时直接从仓库文件提取，行号与你本地文件严格一致。"
            ),
            "kind": "code_pairs",
            "content": [
                {
                    "title": "片段 A：init_model — 把词表与权重装进设备",
                    "symbol": "eval_llm.init_model",
                    "file": "eval_llm.py",
                    "start_line": 13,
                    "end_line": 32,
                    "notes": [
                        {
                            "start": 14,
                            "end": 14,
                            "title": "先加载分词器",
                            "explain": "无论后面走哪条加载分支，都会先从 `--load_from`（默认 `model`）读取 `tokenizer.json` 和 `tokenizer_config.json`。",
                            "analogy": "开聊前先把“密码本”揣兜里——没有密码本，你打的汉字根本变不成模型认识的数字。",
                        },
                        {
                            "start": 15,
                            "end": 24,
                            "title": "原生 `.pth` 严格加载分支",
                            "explain": (
                                "判断归一化后的目录末名是否恰为 `model`（区分大小写）。是的话就按 `hidden_size=768, num_hidden_layers=8` 建空壳，"
                                "再去读 `./{save_dir}/{weight}_{hidden_size}{moe_suffix}.pth`。注意：① 开头硬拼了 `./`，Windows 不要给 `--save_dir` 传 `D:\\...` 绝对路径；"
                                "② `strict=True` 会核对每个参数的键名与形状完全匹配。"
                            ),
                            "analogy": "这一步分两拍：先按图纸把空乐高骨架（`MiniMindForCausalLM`）拼好，再把训练好的 6391 万个数字灌进去。`strict=True` 像安检卡尺——哪怕少一层或宽窄对不上，当场拒收，绝不凑合。",
                        },
                        {
                            "start": 25,
                            "end": 29,
                            "title": "LoRA 外挂 & Transformers 目录分支",
                            "explain": (
                                "只有在原生分支里，传了 `--lora_weight` 才会挂载 LoRA（低秩适配，外挂一小块增量参数）。"
                                "若 `--load_from` 末名不是 `model`（例如已备齐文件的 `./minimind-3`），则改走 `AutoModelForCausalLM.from_pretrained()`。"
                            ),
                            "analogy": "LoRA 就像给一本厚教材贴上的「便利贴补丁」：不动原书正文，只在上面叠一小层笔记就能学会新技能；而 `from_pretrained` 像直接拆封一整盒组装好的成品套装。",
                        },
                        {
                            "start": 30,
                            "end": 32,
                            "title": "打印参数量、半精度与评估模式",
                            "explain": (
                                "`get_model_params()` 打印 `Model Params: 63.91M`；仅当设备是 CUDA 显卡时才调 `.half()` 转成 FP16（降低浮点参数存储，CPU 分支跳过此步）；"
                                "`.eval()` 切到评估行为（关闭 Dropout 等训练态开关），最后 `.to(args.device)` 搬到目标设备。"
                            ),
                            "analogy": "`.half()` 相当于把精细的 32 位小数改成 16 位“四舍五入版”，参数占地立刻减半；`.eval()` 相当于从“练题模式”切进“正式考场模式”——关掉平时防死记硬背的随机遮挡（Dropout），让模型稳定发挥。",
                        },
                    ],
                },
                {
                    "title": "片段 B：main 对话主循环 — 从你的提问到流式输出",
                    "symbol": "eval_llm.main",
                    "file": "eval_llm.py",
                    "start_line": 66,
                    "end_line": 94,
                    "notes": [
                        {
                            "start": 66,
                            "end": 70,
                            "title": "选模式 + 准备流式输出器",
                            "explain": (
                                "启动后输入 `0` 跑内置 8 个测试题，或输入 `1` 进入手动问答（手动模式在空提示处直接回车即可正常退出）。"
                                "`TextStreamer(..., skip_prompt=True, skip_special_tokens=True)` 会跳过整段输入提示，并在生成过程中按换行/空格/中文边界把可显示文本流式刷到终端。"
                            ),
                            "analogy": "`skip_special_tokens=True` 像快递分拣机：不是所有尖括号 `<...>` 都会被拦下，只拦贴了 `special: true` 标签的（如 `<|im_end|>`）；`<think>` 和 `<tool_call>` 贴了 `false`，会顺顺利利放行。",
                        },
                        {
                            "start": 74,
                            "end": 79,
                            "title": "拼对话模板（含思考开关）",
                            "explain": (
                                "按 `--historys` 截取最近的历史消息（`0` 表示单轮不带历史）。"
                                "权重前缀含 `pretrain` 时只拼开头标记做文本续写；否则调 `apply_chat_template()` 套对话模板，"
                                "`--open_thinking 1` 会在**输入提示末尾**放开放的 `<think>`（它属于输入，会被 `skip_prompt=True` 跳过；模型后面新生成的 `</think>` 等标记因 `special=false` 会保留输出）。"
                            ),
                            "analogy": "举个例子：你问“天空为什么是蓝色的”——`pretrain` 像刚背完百科全书的书呆子，看到这句话可能顺手续写“，大海为什么是蓝色的，草地为什么是绿色的……”；`full_sft` 经过对话模板训练，看到 `assistant\\n` 就知道轮到自己正经作答了。",
                        },
                        {
                            "start": 81,
                            "end": 90,
                            "title": "编码进设备 + 自回归生成",
                            "explain": (
                                "第 81 行把文本变成 PyTorch 张量并 `.to(args.device)`。"
                                "第 85–90 行调用 `model.generate()`（其内部带 `@torch.inference_mode()`，只做生成不更新参数），循环采样下一个词元，原生实现默认带 `top_k=50`。"
                            ),
                            "analogy": "`temperature` 和 `top_p` 就像控制回答的“发散程度”：值越低越稳重保守（每次几乎只选最高分的词）；值越高越爱脑洞大开（也给排第 2、第 3 的词上场机会）。",
                        },
                        {
                            "start": 91,
                            "end": 94,
                            "title": "截取新回答并算速度",
                            "explain": (
                                "`generated_ids[0]` 包含“原输入 + 新回答”，用切片 `[len(inputs['input_ids'][0]):]` 只解码新生成部分并存入 `conversation`。"
                                "`tokens/s` 的分母覆盖从 `generate()` 前到解码和记录更新完的整段端到端耗时。"
                            ),
                            "analogy": "就像接龙写完一整张纸后，用剪刀把你原本写的题目那截剪掉，只把模型新续写的那段存进聊天记录，再按总字数除以总秒数算打字速度。",
                        },
                    ],
                },
            ],
        },
        {
            "id": "experiment",
            "nav": "动手实验",
            "title": "6. Windows 11 + RTX 4060 Ti 动手小实验",
            "hint": "逐块复制 PowerShell 命令，每步确认无报错再继续",
            "intro": (
                "本实验严格使用 `uv` 隔离环境，**不碰全局 pip**，也**暂不直接 `install -r requirements.txt`**"
                "（`requirements.txt` 里 `torch` 被注释掉了，且 `ujson==5.1.0` 在 Windows + Python 3.11 下没有预编译安装包，容易触发本地编译报错）。"
                "我们先只装 Ch00 原生推理真正导入的 4 个最小依赖。"
            ),
            "kind": "experiment",
            "content": {
                "workdir": "`d:\\MarksFilesLocal\\learn\\minimind`（仓库根目录，PowerShell）",
                "dependencies": "`torch==2.6.0`（CUDA 12.6 发行版）、`transformers==4.57.6`、`jinja2==3.1.2`、`numpy==1.26.4`",
                "inputs": "官方 64M 原生权重 `full_sft_768.pth`（137,683,346 字节，SHA-256 校验通过后落盘 `./out/`）；复用仓库自带 `./model/` 分词器",
                "outputs": "终端打印 `Model Params: 63.91M`、CPU 与 GPU 各自一条短提示回复及 `[Speed]: xx.xx tokens/s`",
                "verification": "① `torch.version.cuda` 与 `torch.cuda.is_available()` 为真且识别 RTX 4060 Ti ② 权重 SHA-256 核对一致 ③ 分别用 `--device cpu` 和显式 `--device cuda:0` 跑通短对话",
                "test_status": "未实测（等你本地跑通后将版本、SHA-256 与输出回填到学习进度.md）",
                "test_status_kind": "untested",
                "troubleshooting_title": "迷你排障表（先查这 4 处）",
                "commands": [
                    {
                        "title": "步骤 1｜用 uv 建隔离环境并安装 CUDA 12.6 版 PyTorch + 最小推理依赖",
                        "code": (
                            "Set-Location \"d:\\MarksFilesLocal\\learn\\minimind\"\n"
                            "uv venv --python 3.11.9 .venv\n"
                            "uv pip install --python .venv\\Scripts\\python.exe torch==2.6.0 --index-url https://download.pytorch.org/whl/cu126\n"
                            "uv pip install --python .venv\\Scripts\\python.exe transformers==4.57.6 jinja2==3.1.2 numpy==1.26.4"
                        ),
                        "note": "直接调用 `.venv\\Scripts\\python.exe` 绕开 PowerShell 激活脚本策略限制。粘贴多行时如任一行失败，请先停下排错再继续。",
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
                        "note": "期望看到 `torch: 2.6.0+cu126`、`cuda_build: 12.6`、`cuda_ok: True`、`gpu: NVIDIA GeForce RTX 4060 Ti`。多打 `cuda_build` 可一眼区分“装成 CPU 版”还是“驱动不可用”。",
                    },
                    {
                        "title": "步骤 3｜安全下载官方 64M 原生权重并做 SHA-256 校验（防坏文件混入 out/）",
                        "code": (
                            "New-Item -ItemType Directory -Force -Path out | Out-Null\n"
                            "$expectedHash = \"5B8C49F6C9D965092E651CAFEEAEB8705558632B3FD4AC8AB319CBC5A3CBC4A0\"\n"
                            "# 主入口：Hugging Face 官方直链（已核对发布方 SHA-256 与 137,683,346 字节）\n"
                            "$url = \"https://huggingface.co/jingyaogong/minimind-3-pytorch/resolve/main/full_sft_768.pth\"\n"
                            "# 备用国内镜像（如上面网络不通，先删掉旧 .part 再换用此行；下载后同样用同一 SHA-256 校验）：\n"
                            "# $url = \"https://www.modelscope.cn/models/gongjy/minimind-3-pytorch/resolve/master/full_sft_768.pth\"\n"
                            "curl.exe --fail -L -o out\\full_sft_768.pth.part $url\n"
                            "if ($LASTEXITCODE -ne 0) { throw \"下载失败，退出码: $LASTEXITCODE\" }\n"
                            "$actualHash = (Get-FileHash -Algorithm SHA256 out\\full_sft_768.pth.part).Hash\n"
                            "if ($actualHash -ne $expectedHash) { throw \"SHA-256 不匹配！实得: $actualHash\" }\n"
                            "Move-Item -Force out\\full_sft_768.pth.part out\\full_sft_768.pth\n"
                            "Write-Output \"校验通过，已落盘 out\\full_sft_768.pth\""
                        ),
                        "note": "先写 `.part`、加 `--fail` 拦截 HTTP 错误页、校验官方 SHA-256 通过后再重命名为正式 `.pth`，彻底避免把网页错误页或截断文件留在 `out/`。",
                    },
                    {
                        "title": "步骤 4A｜先跑 CPU 基线（启动后输 1 进手动模式，问一句后空行回车退出）",
                        "code": (
                            ".venv\\Scripts\\python.exe -X utf8 eval_llm.py "
                            "--load_from ./model --save_dir out --weight full_sft "
                            "--hidden_size 768 --num_hidden_layers 8 --use_moe 0 "
                            "--max_new_tokens 64 --historys 0 --open_thinking 0 --device cpu"
                        ),
                        "note": "问一句短提示（如“你好，简单介绍一下你自己”），记录输出与 `tokens/s`。`--max_new_tokens 64` 用于防止长等，回答较长时会被截断属正常现象；问完在空提示处直接回车即可干净退出。",
                    },
                    {
                        "title": "步骤 4B｜显式切到 RTX 4060 Ti 显卡跑同一句，对比生成速度",
                        "code": (
                            ".venv\\Scripts\\python.exe -X utf8 eval_llm.py "
                            "--load_from ./model --save_dir out --weight full_sft "
                            "--hidden_size 768 --num_hidden_layers 8 --use_moe 0 "
                            "--max_new_tokens 64 --historys 0 --open_thinking 0 --device cuda:0"
                        ),
                        "note": "显式传 `--device cuda:0` 防止 CUDA 不可用时静默回退到 CPU 造成误判验收。同样输入 `1` 并问同一句，对比 CPU 与 GPU 的 `tokens/s`。",
                    },
                ],
                "troubleshooting": [
                    {
                        "symptom": "`FileNotFoundError: './out/full_sft_768.pth'` 或 `OSError [Errno 22]` 拼出 `./D:\\...`",
                        "check": "先核当前工作目录是否在 `d:\\MarksFilesLocal\\learn\\minimind`；确认 `out\\full_sft_768.pth` 已落盘且 `--save_dir` 传的是**相对路径**（如 `out`）。",
                        "ref": "eval_llm.py:23-24",
                    },
                    {
                        "symptom": "`RuntimeError: Error(s) in loading state_dict`（或反序列化失败）",
                        "check": "先用 `Get-FileHash -Algorithm SHA256 out\\full_sft_768.pth` 核对文件完整；再核参数键名与形状匹配 `--hidden_size 768 --num_hidden_layers 8 --use_moe 0`。",
                        "ref": "eval_llm.py:16-24",
                    },
                    {
                        "symptom": "`cuda_ok: False` 或 `--device cuda:0` 报 CUDA 不可用",
                        "check": "先看步骤 2 的 `cuda_build`：若为 `None` 说明误装了 CPU 版，带 `--index-url https://download.pytorch.org/whl/cu126` 重装；若为 `12.6` 则运行 `nvidia-smi` 查本机驱动状态。",
                        "ref": "eval_llm.py:51",
                    },
                    {
                        "symptom": "终端中文或 Emoji 异常 / 编码报错",
                        "check": "启动命令带 `-X utf8` 固定 Python 默认 UTF-8 编码；若终端仍显示方块或异常，另查当前终端字体与控制台代码页（例如在 Windows Terminal / WezTerm 中运行）。",
                        "ref": "eval_llm.py:70-83",
                    },
                ],
            },
        },
        {
            "id": "quiz",
            "nav": "随堂小测",
            "title": "7. 随堂小测（场景排查 + 口述思考）",
            "hint": "点击选项立即查看源码定位解析",
            "intro": (
                "不考死记硬背，只考你有没有真正看懂今天这份入口脚本的行为。"
                "答完可点击“生成可复制自测小结”，贴回对话一起复盘或记进进度表。"
            ),
            "kind": "quiz",
            "content": {
                "questions": [
                    {
                        "short_title": "save_dir 路径拼接",
                        "question": "如果你把权重文件放进了 `D:\\weights\\full_sft_768.pth`，然后在仓库根目录运行 `eval_llm.py --save_dir D:\\weights`，会发生什么？",
                        "options": [
                            {
                                "label": "A",
                                "text": "正常加载 `D:\\weights\\full_sft_768.pth`",
                                "correct": False,
                                "explain": "看 `eval_llm.py:23`：`ckp = f'./{args.save_dir}/{args.weight}_{args.hidden_size}{moe_suffix}.pth'`，脚本无条件在前面拼了 `./`。下一步可在 Python 里打印拼接字符串验证。",
                            },
                            {
                                "label": "B",
                                "text": "拼出非法路径 `./D:\\weights/full_sft_768.pth`，在 Windows 上打开文件报错",
                                "correct": True,
                                "explain": "完全正确！`eval_llm.py:23` 硬拼了 `./`，Windows 下打开会触发 `OSError [Errno 22]`。修复方式：把原生 `.pth` 放在仓库内的相对目录（如 `out/`）并传相对路径 `--save_dir out`。",
                            },
                            {
                                "label": "C",
                                "text": "自动回退去读 `./out/full_sft_768.pth`",
                                "correct": False,
                                "explain": "`eval_llm.py:23-24` 没有任何回退逻辑，直接把 `ckp` 传给 `torch.load()`，失败立即抛异常。",
                            },
                        ],
                    },
                    {
                        "short_title": "load_from 分流条件",
                        "question": "假设 `./minimind-3` 目录下已备齐兼容的分词器和 Transformers 格式模型文件。当你把 `--load_from ./model` 改成 `--load_from ./minimind-3` 时，`init_model()` 会走哪条分支？",
                        "options": [
                            {
                                "label": "A",
                                "text": "依然去 `./out/` 找 `.pth` 文件加载",
                                "correct": False,
                                "explain": "看 `eval_llm.py:15`：只有归一化后的末级目录名恰为 `'model'` 才走原生 `.pth` 分支。",
                            },
                            {
                                "label": "B",
                                "text": "先加载 `./minimind-3`，再叠加加载 `./out/full_sft_768.pth` 和 LoRA",
                                "correct": False,
                                "explain": "两者是互斥的 `if / else` 分支（`eval_llm.py:15-29`），进入 `else` 分支后既不会读 `out/*.pth`，也不会执行 `apply_lora`。",
                            },
                            {
                                "label": "C",
                                "text": "走 `else` 分支，调用 `AutoModelForCausalLM.from_pretrained('./minimind-3', trust_remote_code=True)`",
                                "correct": True,
                                "explain": "准确！`eval_llm.py:15` 与 `28-29` 用目录末名是否等于 `'model'` 决定走原生 PyTorch 加载还是 HuggingFace 格式加载。",
                            },
                        ],
                    },
                    {
                        "short_title": "open_thinking 与 skip_special_tokens",
                        "question": "`eval_llm.py:68` 的 `TextStreamer` 同时设置了 `skip_prompt=True` 和 `skip_special_tokens=True`。开启 `--open_thinking 1` 时，哪一种说法符合源码？",
                        "options": [
                            {
                                "label": "A",
                                "text": "放进输入提示末尾的开头 `<think>` 会被 `skip_prompt=True` 跳过；模型随后新生成的 `</think>` 或 `<tool_call>` 因配置为 `special: false`，不会被 `skip_special_tokens=True` 吞掉",
                                "correct": True,
                                "explain": "非常扎实！看 `model/tokenizer_config.json:174-224` 与 `333`：模板把开头 `<think>` 拼在提示末尾（故被 `eval_llm.py:68` 的 `skip_prompt=True` 跳过），而 `<think>` / `</think>`（ID 25/26）和 `<tool_call>` / `</tool_call>`（ID 21/22）都是 `special: false`，新生成部分会原样保留输出。",
                            },
                            {
                                "label": "B",
                                "text": "所有带尖括号的 `<think>` 和 `<tool_call>` 都是 special token，会被 `skip_special_tokens=True` 全部吞掉",
                                "correct": False,
                                "explain": "是否过滤取决于 `model/tokenizer_config.json:174-224` 的 `special` 布尔值，而不是尖括号外观。只有 ID `0/1/2` 等标为 `special: true` 的标记会被跳过。",
                            },
                            {
                                "label": "C",
                                "text": "`TextStreamer` 会打印输入提示里的开头 `<think>`，但吞掉模型生成的 `</think>`",
                                "correct": False,
                                "explain": "刚好说反了：`eval_llm.py:68` 的 `skip_prompt=True` 会跳过整段输入提示，而模型新生成的 `</think>` 因为 `special: false` 会被保留。",
                            },
                        ],
                    },
                ],
                "oral_challenge": {
                    "prompt": (
                        "假设你问同一句话「天空为什么是蓝色的」，分别用 `--weight pretrain`（预训练权重）和 `--weight full_sft`（对话微调权重）跑 `eval_llm.py`。"
                        "请说出脚本在拼输入文本时有什么不同、为什么必须区分，并写出两种模式下输入文本开头大致长什么样。"
                    ),
                    "hint": (
                        "看 `eval_llm.py:76-79`：含 `pretrain` 时直接拼 `tokenizer.bos_token + prompt`（即 `<|im_start|>天空为什么是蓝色的`），走纯文本续写；"
                        "不含 `pretrain` 时调用 `apply_chat_template()` 套入 `<|im_start|>user\\n...<|im_end|>\\n<|im_start|>assistant\\n...` 的对话格式。"
                        "因为预训练模型只学过“接续上文”，还没学过“用户问、助理答”的问答模板。"
                    ),
                    "ref": "eval_llm.py:76-79",
                },
            },
        },
        {
            "id": "glossary",
            "nav": "术语与卡片",
            "title": "8. 术语速查与知识卡候选",
            "hint": "需要记进笔记时可随时喊我「导出知识卡」",
            "kind": "folds",
            "content": {
                "glossary": [
                    {
                        "term": "Tokenizer（分词器）",
                        "plain": "把自然语言切碎并映射成整数 ID（以及解码回文字）的词典工具；MiniMind 词表共 6400 项、6108 条合并规则。",
                        "where": "model/tokenizer.json",
                    },
                    {
                        "term": "Token（词元）",
                        "plain": "分词器切出来的最小文本单位，可能是一个汉字、半个英文词或一个标点。",
                        "where": "eval_llm.py:81, 93",
                    },
                    {
                        "term": "Weight / Checkpoint（权重 / 检查点 `.pth`）",
                        "plain": "模型训练后保存下来的参数数字文件；没有它，代码里的模型类只是空壳。",
                        "where": "eval_llm.py:23-24",
                    },
                    {
                        "term": "Inference（推理）与 `.eval()`",
                        "plain": "用已有权重根据输入生成回答的过程（`generate()` 内用 `@torch.inference_mode()` 不算梯度、不改参数）；`.eval()` 用于把模型切到评估行为（如关闭 Dropout）。",
                        "where": "eval_llm.py:32, model/model_minimind.py:261",
                    },
                    {
                        "term": "FP16 / `.half()`（半精度浮点）",
                        "plain": "用 16 位而不是 32 位存小数参数，可减少浮点参数存储（`eval_llm.py:31` 仅在 CUDA 设备调用；整次推理显存还受缓存与输入长度影响）。",
                        "where": "eval_llm.py:31",
                    },
                    {
                        "term": "TextStreamer（流式输出器）",
                        "plain": "生成过程中按可显示文本边界（换行、空格、中文字符等）逐步刷出到终端的工具，避免等整段生成完才看见文字。",
                        "where": "eval_llm.py:68, 87",
                    },
                ],
                "cards": [
                    {
                        "title": "eval_llm.py 的原生与 HuggingFace 双加载分流",
                        "myth": "以为传任意权重目录都能自动识别，或者缺本地 `.pth` 时会自动联网下载",
                        "fact": "仅当 `--load_from` 末级目录名恰为 `model` 时按 `./{save_dir}/{weight}_{hidden_size}{moe_suffix}.pth` 严格本地加载；其余路径走 `AutoModelForCausalLM` 且不挂载 LoRA。",
                        "ref": "eval_llm.py:15-29",
                    },
                    {
                        "title": "输入里的 <think> vs 生成出的 </think> / <tool_call>",
                        "myth": "以为开启 `skip_special_tokens=True` 会把所有带尖括号的标记一起吞掉",
                        "fact": "开头 `<think>` 若由模板拼在输入提示末尾，会被 `skip_prompt=True` 跳过；而模型新生成的 `</think>` / `<tool_call>` 在 `tokenizer_config.json` 中标为 `special: false`，不会被 `skip_special_tokens=True` 过滤。",
                        "ref": "model/tokenizer_config.json:174-224",
                    },
                ],
            },
        },
    ],
    "handoff": {
        "summary": (
            "完成 Ch00 后，你手头已经有了一个**装好 CUDA PyTorch 的 `.venv` 隔离环境**，以及一份**亲眼在 CPU 与 RTX 4060 Ti 上跑通的 64M 模型推理基线**。"
            "在 `eval_llm.py:81` 你刚刚见到了 `return_tensors=\"pt\"` 和 `.to(args.device)` —— "
            "下一章我们将用 20–30 分钟把这套 PyTorch 张量、形状、设备和单步梯度更新机制彻底打通，再顺滑进入数据集与模型本体。"
        ),
        "next_label": "Ch01｜PyTorch 最小桥接（张量、形状、设备与单步梯度更新）",
    },
}
