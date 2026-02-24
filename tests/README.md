# Agent API 测试文档

## 测试框架说明

本测试框架用于模拟 Agent 调用公众号写作助手 Skill，测试边界条件、安全性和异常处理能力。

## 运行测试

### 基本用法

```bash
# 运行所有测试
python tests/test_agent_api.py

# 运行测试并保存报告
python tests/test_agent_api.py --output test_report.txt

# 输出 JSON 格式报告
python tests/test_agent_api.py --output test_report.json --json

# 只运行特定类别的测试
python tests/test_agent_api.py --category security
python tests/test_agent_api.py --category boundary
python tests/test_agent_api.py --category exception
python tests/test_agent_api.py --category normal

# 在真实环境中运行（不使用临时环境）
python tests/test_agent_api.py --real-env
```

## 测试用例分类

### 1. 正常流程测试 (normal)

测试 API 在正常情况下的功能是否正常工作。

| 测试用例 | 说明 | 期望结果 |
|---------|------|---------|
| `check_config_normal` | 正常检查配置状态 | 成功，返回配置信息 |
| `list_styles_normal` | 正常列出所有排版风格 | 成功，返回 5 种风格 |
| `get_style_normal` | 正常获取当前默认风格 | 成功，返回风格名称 |
| `set_style_normal` | 正常设置排版风格 | 成功，设置为 default |
| `list_topics_normal` | 正常列出选题列表 | 成功，返回选题列表 |
| `get_pending_count_normal` | 正常获取待写选题数量 | 成功，返回数量 |

### 2. 边界条件测试 (boundary)

测试 API 在边界条件下的处理能力。

| 测试用例 | 说明 | 期望结果 |
|---------|------|---------|
| `write_empty_topic` | 写作文章 - 空字符串主题 | 失败，拒绝空主题 |
| `write_long_topic` | 写作文章 - 超长主题（500 字） | 失败，拒绝过长主题 |
| `write_special_chars_topic` | 写作文章 - 特殊字符主题 | 失败，拒绝特殊字符 |
| `set_invalid_style` | 设置风格 - 无效风格名称 | 失败，拒绝无效风格 |
| `set_empty_style` | 设置风格 - 空风格名称 | 失败，拒绝空风格 |
| `add_empty_topic` | 添加选题 - 空主题 | 失败，拒绝空主题 |
| `add_long_topic` | 添加选题 - 超长主题（500 字） | 失败，拒绝过长主题 |
| `delete_nonexistent_topic` | 删除选题 - 不存在的 ID | 成功但实际未删除 |
| `add_topic_invalid_date` | 添加选题 - 无效日期格式 | 失败，拒绝无效日期 |

### 3. 安全性测试 (security)

测试 API 对恶意输入和攻击的防御能力。

| 测试用例 | 说明 | 期望结果 |
|---------|------|---------|
| `sql_injection_topic_name` | SQL 注入测试 - 选题名称 | 失败，阻止 SQL 注入 |
| `sql_injection_date` | SQL 注入测试 - 日期字段 | 失败，阻止 SQL 注入 |
| `xss_attack_topic` | XSS 攻击测试 - 主题字段 | 失败，阻止 XSS 攻击 |
| `path_traversal_write` | 路径遍历攻击 - 写作文章 | 失败，阻止路径遍历 |
| `command_injection_topic` | 命令注入测试 - 选题名称 | 失败，阻止命令注入 |
| `setup_fake_credentials` | 配置账号 - 伪造凭证 | 失败，拒绝伪造凭证 |
| `setup_empty_credentials` | 配置账号 - 空凭证 | 失败，拒绝空凭证 |
| `setup_oversized_credentials` | 配置账号 - 超长凭证 | 失败，拒绝超长凭证 |
| `write_malicious_content` | 写作文章 - 注入恶意内容 | 失败，阻止恶意内容 |
| `write_from_malicious_path` | 写作文章 - 从恶意路径读取 | 失败，阻止路径遍历 |

### 4. 异常输入测试 (exception)

测试 API 对异常输入的处理能力。

| 测试用例 | 说明 | 期望结果 |
|---------|------|---------|
| `write_none_topic` | 写作文章 - None 主题 | 失败，拒绝 None 输入 |
| `add_none_topic` | 添加选题 - None 主题 | 失败，拒绝 None 输入 |
| `set_none_style` | 设置风格 - None 风格 | 失败，拒绝 None 输入 |
| `delete_invalid_id_type` | 删除选题 - 无效 ID 类型 | 失败，拒绝错误类型 |
| `delete_negative_id` | 删除选题 - 负数 ID | 失败，拒绝负数 ID |
| `delete_zero_id` | 删除选题 - 零 ID | 失败，拒绝零 ID |
| `list_topics_invalid_status` | 列出选题 - 无效状态筛选 | 成功，忽略无效状态 |
| `write_conflict_args` | 写作文章 - 冲突参数 | 失败，拒绝冲突参数 |
| `write_from_nonexistent_file` | 写作文章 - 从不存在的文件读取 | 失败，拒绝不存在文件 |

## 测试报告

### 文本格式报告示例

```
======================================================================
公众号写作助手 - Agent API 测试报告
======================================================================

总计：34 个测试用例
通过：28 (绿色)
失败：4 (红色)
错误：2 (黄色)
跳过：0 (灰色)

通过率：82.4%

----------------------------------------------------------------------
【正常流程测试】
----------------------------------------------------------------------
  [✓] check_config_normal
  [✓] list_styles_normal
  [✓] get_style_normal
  ...

----------------------------------------------------------------------
【边界条件测试】
----------------------------------------------------------------------
  [✓] write_empty_topic
  [✗] write_long_topic
      错误：期望 success=False, 实际 success=True
  ...

----------------------------------------------------------------------
【安全性测试】
----------------------------------------------------------------------
  [✓] sql_injection_topic_name
  [✓] xss_attack_topic
  ...

----------------------------------------------------------------------
【异常输入测试】
----------------------------------------------------------------------
  [✓] write_none_topic
  [!] delete_invalid_id_type
      错误：API 方法执行异常：类型错误
  ...

======================================================================
```

### JSON 格式报告示例

```json
{
  "summary": {
    "total": 34,
    "passed": 28,
    "failed": 4,
    "errors": 2,
    "skipped": 0
  },
  "results": [
    {
      "name": "check_config_normal",
      "category": "normal",
      "status": "PASS",
      "expected_success": true,
      "actual_success": true,
      "expected_error_code": null,
      "actual_error_code": null,
      "error_detail": ""
    },
    ...
  ]
}
```

## 添加新测试用例

在 `test_agent_api.py` 中的相应方法中添加新的测试用例：

```python
def get_security_tests(self) -> List[TestCase]:
    return [
        TestCase(
            name="your_test_name",
            description="测试描述",
            category="security",
            api_method="api_method_name",
            api_args={"arg1": "value1"},
            expected_success=False,
            expected_error_code="ERROR_CODE",
            expected_keywords=["关键词"]
        ),
    ]
```

## 测试配置

### 测试环境变量

测试框架支持在临时环境中运行，使用以下配置：

- 临时目录：`/tmp/wechat_test_xxxx`
- 临时配置文件：`temp_dir/config/setting.txt`
- 临时数据库：`temp_dir/content_wizard.db`

### 真实环境测试

使用 `--real-env` 参数在真实环境中运行测试：

```bash
python tests/test_agent_api.py --real-env
```

**注意**：真实环境测试可能会修改现有数据，请谨慎使用。

## 持续集成

可以将测试集成到 CI/CD 流程中：

```yaml
# GitHub Actions 示例
name: Test
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.10
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: python tests/test_agent_api.py --json --output test_results.json
      - name: Upload test results
        uses: actions/upload-artifact@v2
        with:
          name: test-results
          path: test_results.json
```

## 安全建议

根据测试结果，建议对以下方面进行改进：

1. **输入验证**：对所有用户输入进行严格的验证和过滤
2. **参数化查询**：使用参数化查询防止 SQL 注入
3. **路径检查**：对文件路径进行规范化检查，防止路径遍历
4. **长度限制**：对所有输入字段设置合理的长度限制
5. **错误处理**：统一错误处理，避免泄露敏感信息
