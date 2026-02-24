# Agent 配置检查输出格式规范

## 目的

确保 Agent 每次都以统一的表格格式输出配置检查结果，提升用户体验。

---

## 标准输出格式

### 配置检查通过时

```
======================================================================
   公众号写作助手 - 配置检查
======================================================================

| 凭证 | 状态 | 值 |
|------|------|-----|
| 微信 AppID | [OK] 已配置 | ***1234 |
| 微信 AppSecret | [OK] 已配置 | ***5678 |
| CherryStudio API Key | [OK] 已配置 | ***abcdefg |
| 账号定位 | [OK] 已配置 | 已设置 |
| 选题计划 | [OK] 有 3 个选题 | 3 个 |

| 凭证 | 说明 | 获取方式 |
|------|------|----------|
| 微信 AppID | 微信公众号应用 ID | 登录 https://developers.weixin.qq.com/ → 我的业务 → 选择公众号 → 基础信息 |
| 微信 AppSecret | 微信公众号应用密钥 | 同上页面点击'重置'获取 |
| CherryStudio API Key | AI 模型 API 密钥 | 注册 https://open.cherryin.ai/register?aff=gXKS 获取 |

======================================================================
[OK] 所有配置检查通过
======================================================================

您现在可以开始写作了:
   python tools/api_tool.py write "文章主题"
```

---

### 配置不完整时

```
======================================================================
   公众号写作助手 - 配置检查
======================================================================

| 凭证 | 状态 | 值 |
|------|------|-----|
| 微信 AppID | [ERR] 未配置 | - |
| 微信 AppSecret | [ERR] 未配置 | - |
| CherryStudio API Key | [ERR] 未配置 | - |
| 账号定位 | [ERR] 未设置 | 模板文件 |
| 选题计划 | [OK] 有 1 个选题 | 1 个 |

| 凭证 | 说明 | 获取方式 |
|------|------|----------|
| 微信 AppID | 微信公众号应用 ID | 登录 https://developers.weixin.qq.com/ → 我的业务 → 选择公众号 → 基础信息 |
| 微信 AppSecret | 微信公众号应用密钥 | 同上页面点击'重置'获取 |
| CherryStudio API Key | AI 模型 API 密钥 | 注册 https://open.cherryin.ai/register?aff=gXKS 获取 |

需要完成以下配置:
   - 配置不完整：WECHAT_APP_ID, WECHAT_APP_SECRET, CHERRY_API_KEY
   - 账号定位未设置

快速配置命令:
   python tools/api_tool.py setup <appid> <secret> --api-key <key>

======================================================================
[ERR] 配置不完整
======================================================================

请先设置账号定位:
   编辑 prompts/account_strategy.md 文件

请先添加选题:
   python tools/api_tool.py add-topic "主题名称"
```

---

## 表格格式说明

### 状态符号

| 符号 | 含义 |
|------|------|
| `[OK]` | 已配置/正常 |
| `[ERR]` | 未配置/异常 |

### 配置项

必须包含以下 5 项：

1. **微信 AppID** - 微信公众号应用 ID
2. **微信 AppSecret** - 微信公众号应用密钥
3. **CherryStudio API Key** - AI 模型 API 密钥
4. **账号定位** - 公众号账号定位策略
5. **选题计划** - 待写选题数量

### 获取方式表格

必须包含以下 3 项：

| 凭证 | 说明 | 获取方式 |
|------|------|----------|
| 微信 AppID | 微信公众号应用 ID | 登录 https://developers.weixin.qq.com/ → 我的业务 → 选择公众号 → 基础信息 |
| 微信 AppSecret | 微信公众号应用密钥 | 同上页面点击'重置'获取 |
| CherryStudio API Key | AI 模型 API 密钥 | 注册 https://open.cherryin.ai/register?aff=gXKS 获取 |

---

## Agent 行为准则

### 必须遵守的规则

1. **始终使用表格格式**
   - 不要使用纯文本列表
   - 不要使用 JSON 格式
   - 不要使用其他格式

2. **始终显示获取方式**
   - 即使配置已完成，也要显示获取方式表格
   - 方便用户参考或分享给其他人

3. **始终显示总结**
   - 配置通过：显示可以开始写作
   - 配置不完整：显示需要完成的配置项

4. **使用统一的符号**
   - `[OK]` 表示正常
   - `[ERR]` 表示异常
   - 不要使用其他符号（如 ✓、✗ 等）

### 禁止的行为

```
❌ 错误：使用纯文本
配置不完整，缺少：
- WECHAT_APP_ID
- WECHAT_APP_SECRET
- CHERRY_API_KEY

❌ 错误：使用 JSON
{
  "is_ready": false,
  "missing_items": [...]
}

❌ 错误：使用其他符号
✓ 微信 AppID 已配置
✗ 微信 AppSecret 未配置
```

---

## 命令调用

Agent 必须使用以下命令检查配置：

```bash
python tools/api_tool.py check
```

**禁止**使用以下命令：

```bash
# 旧命令，已废弃
python check_config.py
python tools/auto_setup.py --check
```

---

## 示例对话

### 场景 1: 用户首次使用

```
用户：帮我设置一下公众号写作助手

Agent: 好的，让我先检查配置状态...

（运行 python tools/api_tool.py check）

（输出表格格式的配置检查结果）

Agent: 您好！根据检查结果，需要先完成以下配置：

1. 微信 AppID 和 AppSecret
   获取方式：登录 https://mp.weixin.qq.com/ -> 设置与开发 -> 基本配置

2. CherryStudio API Key
   获取方式：注册 https://open.cherryin.ai/register?aff=gXKS

配置命令:
   python tools/api_tool.py setup <appid> <secret> --api-key <key>
```

---

### 场景 2: 用户请求写作

```
用户：帮我写一篇关于 AI 的文章

Agent: 好的，让我先检查配置...

（运行 python tools/api_tool.py check）

（输出表格格式的配置检查结果）

Agent: 所有配置检查通过！现在开始为您创作文章...

（运行 python tools/api_tool.py write "AI"）
```

---

### 场景 3: 配置不完整

```
用户：我想写篇文章

Agent: 让我先检查配置状态...

（运行 python tools/api_tool.py check）

（输出表格格式的配置检查结果）

Agent: 根据检查结果，需要先完成配置：

缺少：微信 AppID、微信 AppSecret、CherryStudio API Key

请提供以下信息：
1. 微信 AppID
2. 微信 AppSecret  
3. CherryStudio API Key

然后运行:
   python tools/api_tool.py setup <appid> <secret> --api-key <key>
```

---

## 测试验证

运行以下命令验证输出格式：

```bash
# 测试配置检查
python tools/api_tool.py check

# 期望输出：
# 1. 包含表格格式的配置状态
# 2. 包含获取方式表格
# 3. 包含总结信息
```

---

## 总结

### 关键点

1. **统一格式** - 始终使用表格格式
2. **完整信息** - 包含所有配置项和获取方式
3. **清晰总结** - 明确告知用户下一步操作
4. **友好提示** - 提供配置命令和获取链接

### 用户价值

- 一眼看清配置状态
- 知道如何获取凭证
- 知道如何完成配置
- 统一的视觉体验
