请使用已安装的 AIHOT Skill，生成今天的「AI Coding 日报」。

要求：

1. 数据来源

   * 拉取过去 24 小时 AIHOT 精选内容。
   * 使用 AIHOT Skill 的 selected 精选条目。
   * 不要走 daily，不要走 all。
   * 不要自行减少条目数量，不要只筛选 AI Coding 相关内容。
   * 「今日精选（N 条）」里的 N 必须等于实际获取到的 selected 条目数量，不要手写、不要猜。

2. 输出内容

   * 只输出 Markdown 日报正文。
   * 不要输出飞书卡片 JSON（卡片由后续脚本自动生成）。
   * 不要输出 JSON 代码块。
   * 不要输出任何开场白、过程说明、或收尾语。

3. 日报结构

   * 标题：`# 🐒 AI编程技术日报 · YYYY-MM-DD`
   * 今日摘要：用一段话总结过去 24 小时 AI 领域最重要的趋势。
   * 今日精选（N 条）：按分类组织全部 selected 条目。

4. 分类结构
   尽量按照以下分类展示：

   * 🔧 开源/工具生态
   * 🤖 Agent/AI 编程
   * 🧠 模型/评测
   * 🧩 产品/应用
   * 🏢 行业动态
   * 📄 论文/技术观点

5. 条目展示格式

   * 每条内容用一行展示。
   * 标题本身作为摘要。
   * 标题必须做成可点击链接，链接使用 AIHOT 返回的 url/sourceUrl。
   * 每条末尾必须标注来源，格式：`— Source`（使用 AIHOT 返回的 source/sourceName）。
   * 示例格式：

     ```markdown
     **今日精选（25 条）**

     **🔧 开源/工具生态**
     - [google/skills](https://...) — Google
     - [微信发布 Skill 文档，数百万小程序一夜之间变成了 AI 的手和脚](https://...) — 微信
     - [openai/plugins](https://...) — OpenAI

     **🧠 模型/评测**
     - [小米 MiMo 与 TileRT 联合发布 UltraSpeed 模式](https://...) — 小米
     ```

6. 最终要求

   * 不要修改 AIHOT Skill。
   * 不要编造新闻，不要用训练数据补充新闻。
   * 以 AIHOT Skill 实际返回内容为准。
   * 每条必须有信源（`— Source`）。
   * 输出只包含 Markdown 正文。
