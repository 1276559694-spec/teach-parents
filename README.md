# 👵 teach-parents（教爸妈）

> **把几张手机操作截图丢给 AI，一键生成爸妈一眼看懂的「聚光灯 + 红框箭头 + 超大字 + 隐私打码」分步教程长图。**

![效果对比](./assets/showcase.jpg)

每次爸妈问 **“手机怎么交电费？”、“医院公众号怎么挂号？”、“医保怎么异地备案？”**，我们在微信里发一堆截图加几条 60 秒语音，爸妈还是因为**字太小、页面太杂、找不到按钮**而放弃。

`teach-parents` 是一个兼容 **Antigravity / Claude Code / Cursor / Codex / OpenClaw** 的开源 Agent Skill：
- **真截图聚光灯标注**：背景自动压暗，只高亮当前要点的那一个按钮，配粗红框 + 白边箭头气泡（`点这里` / `在这里打字` / `往上滑`）。
- **网格定位与复查**：内置 `grid` 坐标网格工具，让多模态大模型先看网格读坐标、渲染后再看图自检，解决 AI 盲猜坐标画歪的通病。
- **适老化大字排版**：`56px` 粗体口语说明，`【关键按钮】` 自动标红，拒绝任何互联网黑话，底部自带防错黄底 `小提示`。
- **隐私自动打码**：按 Agent 标出的区域打马赛克（`mask`），分享前请复核。
- **双格式同时输出**：一次生成 **微信竖版长图（`tutorial_long.jpg`）** + **单步大图卡片（`step_01.jpg ~ step_0N.jpg`）**，渲染脚本在本地运行。使用云端 Agent 时，发给模型的截图可能上传，请先遮住敏感信息。

---

## 📸 生成效果预览

| 第 1 步（保留全局页面认位置） | 第 2 步（隐私账号自动打码） | 第 5 步（输入框提示 + 防错贴士） |
| :---: | :---: | :---: |
| <img src="./examples/pay-electricity/output/step_01.jpg" width="260" /> | <img src="./examples/pay-electricity/output/step_02.jpg" width="260" /> | <img src="./examples/pay-electricity/output/step_05.jpg" width="260" /> |

👉 完整竖版长图见：[`examples/pay-electricity/output/tutorial_long.jpg`](./examples/pay-electricity/output/tutorial_long.jpg)

---

## 🚀 快速安装

### 安装到 AI Agent

先安装 Node.js（含 npx）、Git 和 Python 3.10+。在 Agent 使用的 Python 环境中运行以下命令。macOS 或 Linux 可将 python 换成 python3。

```bash
python -m pip install "Pillow>=10"
npx skills add 1276559694-spec/teach-parents --skill teach-parents -g
```

按提示选择 Agent。省略 -g 可安装到当前项目。也可以直接指定客户端，例如同时安装到 Codex 和 Claude Code。

```bash
npx skills add 1276559694-spec/teach-parents --skill teach-parents -a codex claude-code -g -y
```

也可将 -a 后的名称换成 cursor、gemini-cli、github-copilot、antigravity、opencode、openclaw 或 windsurf。详见 [Skills CLI](https://github.com/vercel-labs/skills)。

### 手动安装和验证

下载本仓库并解压，把整个 [teach-parents 文件夹](skills/teach-parents) 复制到客户端的技能目录，保留 scripts 子目录。例如 Codex 使用 ~/.agents/skills/teach-parents，Claude Code 使用 ~/.claude/skills/teach-parents。

开启新会话，输入「用 teach-parents 给爸妈做一张纯文字大字卡片，内容是点右下角的【我】」。运行需要 Agent 能执行本地 Python，标注截图还需要读图能力。Linux 可安装 fonts-noto-cjk，或用 TEACH_FONT 环境变量指定中文字体文件。

---

## 💬 怎么用？（直接对 AI 说话）

把你在手机上操作那几步的截图放进一个文件夹，然后直接对 AI 说：

> **“把 `D:\截图\交电费` 里这几张图，做成教我妈在微信交电费的教程长图。”**

或者：

> **“用 teach-parents 帮我把这 4 张挂号截图标一下，给我爷爷看的，把图里的手机号和身份证号打个码。”**

AI 会自动执行：
1. 调用 `teach.py grid` 给截图打上比例坐标网格，看图精确定位按钮与隐私区域；
2. 把专业术语翻译成大白话，编写 `spec.json`；
3. 调用 `teach.py render` 生成单步卡片与微信竖版长图，并看图自检红框是否精准。

> 💡 **发微信小贴士**：把生成的 `tutorial_long.jpg` 发给爸妈时，记得勾选微信的 **【原图】**，点开上下滑动超级清晰！如果步骤超过 7 步，推荐直接按顺序发 `step_01.jpg ~ step_0N.jpg` 单步大图。

---

## 🛠️ 独立命令行用法（不依赖 AI 也能手动用）

你也可以直接用命令行驱动渲染器：

```bash
# 1. 跑一遍内置演示（生成仿真截图 + 渲染全套教程图）
cd examples/pay-electricity
python make_screens.py
python ../../skills/teach-parents/scripts/teach.py render spec.json

# 2. 给自己的截图叠加坐标网格，方便查看按钮 [x1, y1, x2, y2] 比例坐标
python skills/teach-parents/scripts/teach.py grid my1.jpg my2.jpg

# 3. 生成一份空白 spec.json 模板
python skills/teach-parents/scripts/teach.py sample --out spec.json
```

### `spec.json` 字段参考

```json
{
  "title": "在手机上交电费",
  "for": "爸妈",
  "intro": "不用跑营业厅啦！跟着图一步一步点，一共 6 步，慢慢来不着急。",
  "spotlight": true,
  "steps": [
    {
      "image": "2.png",
      "say": "点最上面绿色的【服务】",
      "target": [0.03, 0.235, 0.97, 0.30],
      "action": "tap",
      "crop": "auto",
      "mask": [[0.36, 0.15, 0.60, 0.176]],
      "tip": "有的手机上这里叫【支付】，点它也一样"
    }
  ],
  "ending": "学不会也没关系，随时给我打电话！"
}
```

| 字段 | 说明 |
| :--- | :--- |
| `say` | 本步大字说明，`【】` 内的文字会自动高亮成醒目红色且整体不拆行 |
| `target` | `[x1, y1, x2, y2]`，支持 `0~1` 比例坐标或像素坐标 |
| `action` | `tap`（点这里）/ `type`（在这里打字）/ `long_press`（按住不放）/ `swipe_up` 等滑动方向 / `look`（看这里） |
| `label` | 可选，自定义红色气泡文字（如 `"点这个绿钮"`） |
| `crop` | 可选，`"auto"` 自动聚焦裁剪目标附近窗口，或 `[0.0, 0.65]` 指定纵向区间 |
| `mask` | 可选，`[[x1, y1, x2, y2], ...]` 对隐私信息自动打马赛克 |
| `tip` | 可选，卡片底部的黄底防错小提示 |

---

## 📁 仓库结构

```text
teach-parents/
├── skills/
│   └── teach-parents/
│       ├── SKILL.md              # Agent 技能提示词与两段式定位自检工作流
│       └── scripts/
│           └── teach.py          # 纯本地 Pillow 渲染与坐标网格脚本（跨平台字体自适应）
├── examples/
│   └── pay-electricity/          # 开箱即用的「微信交电费」完整示例与输出样张
├── assets/
│   └── showcase.jpg              # 前后效果对比图
└── requirements.txt
```

## 📄 License

[MIT](./LICENSE) — 欢迎拿去给家里的长辈做教程，也欢迎提 PR 增加更多适老化细节！
