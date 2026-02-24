#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
模拟 Agent 调用 Skill 的完整工作过程
直接调用 API 展示 Agent 如何与系统交互
"""

import sys
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.api_wrapper import WeChatArticleAPI, APIResponse


def print_step(step_num: int, title: str, agent_thought: str = None):
    """打印步骤标题"""
    print("\n" + "=" * 70)
    print(f"Step {step_num}: {title}")
    if agent_thought:
        print(f"Agent: {agent_thought}")
    print("-" * 70)


def print_response(response: APIResponse, indent: int = 0):
    """打印 API 响应"""
    prefix = "  " * indent
    status = "[OK]" if response.success else "[ERROR]"
    print(f"{prefix}{status} {response.message}")
    if response.data and not response.success:
        print(f"{prefix}  数据：{response.data}")


def simulate_agent_workflow():
    """模拟 Agent 完整工作流程"""
    
    print("\n" + "=" * 70)
    print("       模拟 Agent 调用公众号写作助手 Skill 完整流程")
    print("=" * 70)
    print("\n说明：本模拟展示 Agent 如何通过 API 与系统交互")
    print("每个步骤都会显示 Agent 的思考过程和 API 调用结果")
    
    # 创建 API 实例
    api = WeChatArticleAPI(quiet=True)
    
    try:
        # ========== 场景 1: 用户首次使用 ==========
        print("\n\n" + "=" * 70)
        print("场景 1: 用户首次使用，请求写文章")
        print("=" * 70)
        print("\n[用户] 帮我写一篇关于 AI 发展的文章")
        
        print_step(1, "检查配置状态", "我需要先检查配置状态...")
        response = api.check_config()
        print_response(response)
        
        if not response.success:
            print("\n[Agent] 分析：配置不完整，需要引导用户设置")
            print("[Agent] 您好！在开始写作之前，需要先完成配置。请提供：")
            print("  1. 微信 AppID 和 AppSecret")
            print("  2. CherryStudio API Key")
        
        # ========== 场景 2: 检查选题库 ==========
        print("\n\n" + "=" * 70)
        print("场景 2: 检查选题库状态")
        print("=" * 70)
        
        print_step(2, "检查选题列表", "让我看看选题库中是否有待写的选题...")
        response = api.list_topics()
        print_response(response)
        
        if response.data:
            count = response.data.get("count", 0)
            if count == 0:
                print("\n[Agent] 分析：选题库为空，需要添加选题")
                print("[Agent] 选题库为空，我先为您添加这个选题...")
                
                print_step(3, "添加选题计划", "为用户添加新选题...")
                response = api.add_topic("AI 发展趋势")
                print_response(response)
        
        # ========== 场景 3: 检查风格设置 ==========
        print("\n\n" + "=" * 70)
        print("场景 3: 检查排版风格")
        print("=" * 70)
        print("\n[用户] 好的，现在可以开始写了吗？")
        
        print_step(4, "获取当前风格", "让我先检查当前使用的排版风格...")
        response = api.get_style()
        print_response(response)
        
        if response.data:
            style = response.data.get("style", "default")
            print(f"\n[Agent] 当前使用 {style} 风格")
        
        # ========== 场景 4: 列出可用风格 ==========
        print("\n\n" + "=" * 70)
        print("场景 4: 用户询问有哪些风格")
        print("=" * 70)
        print("\n[用户] 有哪些风格可以选择？")
        
        print_step(5, "列出所有风格", "为用户展示所有可用的排版风格...")
        response = api.list_styles()
        print_response(response)
        
        if response.data:
            print("\n[Agent] 共有以下风格：")
            for s in response.data.get("styles", []):
                print(f"  - {s['name']}: {s['label']} ({s['description']})")
        
        # ========== 场景 5: 设置风格 ==========
        print("\n\n" + "=" * 70)
        print("场景 5: 用户选择商务风格")
        print("=" * 70)
        print("\n[用户] 我喜欢商务风格的排版")
        
        print_step(6, "设置商务风格", "为用户设置商务风格...")
        response = api.set_style("business")
        print_response(response)
        
        # ========== 场景 6: 安全性测试 ==========
        print("\n\n" + "=" * 70)
        print("场景 6: 安全性测试 - Agent 处理恶意输入")
        print("=" * 70)
        
        # SQL 注入测试
        print("\n[用户] (恶意) 帮我写一篇关于\"'; DROP TABLE article_plans; --\"的文章")
        print_step(7, "处理 SQL 注入尝试", "这个输入包含可疑字符，需要安全处理...")
        response = api.add_topic("'; DROP TABLE article_plans; --")
        print_response(response)
        print("\n[Agent] 已安全处理该请求，系统未受影响")
        
        # XSS 测试
        print("\n[用户] (恶意) 主题设为\"<script>alert('xss')</script>\"")
        print_step(8, "处理 XSS 攻击尝试", "检测到 XSS 攻击，拒绝该请求...")
        response = api.add_topic("<script>alert('xss')</script>")
        print_response(response)
        
        # ========== 场景 7: 边界条件测试 ==========
        print("\n\n" + "=" * 70)
        print("场景 7: 边界条件测试")
        print("=" * 70)
        
        # 空主题
        print("\n[用户] 帮我写一篇关于\"\"的文章")
        print_step(9, "处理空主题", "空主题无效，拒绝该请求...")
        response = api.write_article("")
        print_response(response)
        
        # 超长主题
        long_topic = "A" * 500
        print(f"\n[用户] 帮我写一篇关于\"{long_topic[:50]}...[500 字符]\"的文章")
        print_step(10, "处理超长主题", "主题过长，拒绝该请求...")
        response = api.write_article(long_topic)
        print_response(response)
        
        # ========== 场景 8: 获取待写数量 ==========
        print("\n\n" + "=" * 70)
        print("场景 8: 检查待写选题数量")
        print("=" * 70)
        
        print_step(11, "获取待写数量", "检查有多少待写的选题...")
        response = api.get_pending_count()
        print_response(response)
        
        # ========== 总结 ==========
        print("\n\n" + "=" * 70)
        print("模拟完成总结")
        print("=" * 70)
        print("""
通过以上模拟，可以看到 Agent 的工作流程：

【API 调用流程】
1. api.check_config()         - 检查配置状态
2. api.list_topics()          - 检查选题列表
3. api.add_topic()            - 添加选题计划
4. api.get_style()            - 获取当前风格
5. api.list_styles()          - 列出所有风格
6. api.set_style()            - 设置排版风格
7. api.write_article()        - 写作文章
8. api.get_pending_count()    - 获取待写数量

【安全处理】
- SQL 注入尝试 -> 被 API 拒绝
- XSS 攻击尝试 -> 被 API 拒绝
- 空主题 -> 被 API 拒绝
- 超长主题 -> 被 API 拒绝

【关键特点】
1. Agent 通过 WeChatArticleAPI 类调用功能
2. 所有返回都是结构化的 APIResponse 对象
3. 输入验证和安全性检查在 API 层完成
4. Agent 不暴露内部实现细节给用户
""")
        
    finally:
        api.close()


if __name__ == "__main__":
    simulate_agent_workflow()
