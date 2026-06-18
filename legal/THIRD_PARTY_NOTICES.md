# 第三方开源声明

## zhangxuefeng-skill

本项目的 AI 分析框架借鉴了以下开源项目：

- **项目名称**：zhangxuefeng-skill
- **作者**：花叔（alchaincyf）
- **仓库地址**：https://github.com/alchaincyf/zhangxuefeng-skill
- **许可证**：MIT License

### 借鉴内容

本项目的 `prompts/advisor_system_prompt.md` 从 zhangxuefeng-skill 中提炼了以下分析框架元素，并进行了改写：

- 学历与就业市场分层分析（原"社会筛子论"）
- 方向选择与资源配置建议（原"选择 > 努力"）
- 就业数据反推专业选择方法论（原"就业倒推法"）
- 家庭预算与教育投资回报分析（原"阶层现实主义"）
- 中位数原则、不可替代性检验、招聘现场检验等决策启发式

### 改写说明

- 删除了所有真人姓名、口头禅、情绪化表达和争议性传播策略
- 将"张雪峰认知操作系统"框架改写为非人格化、中立的分析工具语言
- 增加了严格的数据边界声明、官方核验清单要求和风险提示机制
- 增加了多省份规则适配、选科约束等高考志愿场景专用功能

### 原始许可证文本

```
MIT License

Copyright (c) 2025 alchaincyf

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## 其他依赖

本项目的 Python 依赖及其许可证：

| 包名 | 许可证 | 用途 |
|------|--------|------|
| streamlit | Apache 2.0 | Web 界面框架 |
| openai | Apache 2.0 | DeepSeek / OpenAI API 客户端 |
| anthropic | MIT | Anthropic Claude API 客户端 |
| jsonschema | MIT | JSON Schema 校验 |
| python-dotenv | BSD-3-Clause | 环境变量管理 |
| pytest | MIT | 测试框架 |

---

*如您认为本项目遗漏了必要的第三方声明，请提交 Issue 或 PR。*
