#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号写作助手 - API 命令行工具
为 Agent 提供简洁的命令行接口
"""

import sys
import argparse
import json
import os
from pathlib import Path

# Windows 控制台编码修复
if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')

# 添加项目路径
current_dir = Path(__file__).parent
sys.path.insert(0, str(current_dir.parent))

from src.api_wrapper import WeChatArticleAPI, APIResponse


def print_response(response: APIResponse, verbose: bool = False):
    """打印 API 响应"""
    # 使用 ASCII 兼容的符号，避免 Windows 编码问题
    if response.success:
        print(f"[OK] {response.message}")
    else:
        print(f"[ERROR] {response.message}")
        if response.error_code:
            print(f"  错误代码：{response.error_code}")

    if verbose and response.data:
        print(f"  数据：{json.dumps(response.data, ensure_ascii=False, indent=2)}")


def cmd_check(args):
    """检查配置"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.check_config()
        
        # 始终使用表格格式输出配置检查结果
        print("\n" + "=" * 70)
        print("   公众号写作助手 - 配置检查")
        print("=" * 70)
        
        data = response.data or {}
        config_details = data.get("config_details", {})
        
        if config_details:
            print("\n| 凭证 | 状态 | 值 |")
            print("|------|------|-----|")
            for name, info in config_details.items():
                status = info.get("status", "-")
                value = info.get("value", "-")
                print(f"| {name} | {status} | {value} |")
        
        # 获取方式提示
        how_to_get = data.get("how_to_get", {})
        if how_to_get:
            print("\n获取方式:")
            print("| 凭证 | 获取方式 |")
            print("|------|----------|")
            print("| 微信 AppID | 登录 [微信开发者平台](https://developers.weixin.qq.com/) → 我的业务 → 选择公众号 → 基础信息 → 开发者 ID |")
            print("| 微信 AppSecret | 同上页面，点击'重置'生成新的密钥（需管理员扫码） |")
            print("| CherryStudio API Key | 注册 [CherryStudio](https://open.cherryin.ai/register?aff=gXKS) → 登录后在设置中生成 API Key |")
        
        # 缺失项提示
        missing_items = data.get("missing_items", [])
        if missing_items:
            print("\n需要完成以下配置:")
            for item in missing_items:
                print(f"   - {item}")
        
        # 总结
        print("\n" + "=" * 70)
        if response.success:
            print("[OK] 所有配置检查通过")
            print("\n您现在可以开始写作了:")
            print("   python tools/api_tool.py write \"文章主题\"")
        else:
            print("[ERR] 配置不完整")
            print("\n我可以帮您完成配置，请告诉我：")
            if "WECHAT_APP_ID" in str(missing_items) or "WECHAT_APP_SECRET" in str(missing_items):
                print("   - 微信 AppID 和 AppSecret（获取方式见上方表格）")
            if "CHERRY_API_KEY" in str(missing_items):
                print("   - CherryStudio API Key（获取方式见上方表格）")
            if "账号定位" in str(missing_items):
                print("   - 账号定位信息（目标读者、核心价值等）")
            if "选题" in str(missing_items):
                print("   - 选题主题名称")
            print("\n请提供这些信息，我来帮您配置。")
        print("=" * 70 + "\n")
        
        return 0 if response.success else 1
    except UnicodeEncodeError as e:
        print(f"\n[ERR] 输出错误：{str(e)}")
        print("请尝试使用 --verbose 参数查看详细信息")
        return 1
    finally:
        api.close()


def cmd_check_strategy(args):
    """检查账号定位"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.check_strategy()
        
        print("\n" + "=" * 70)
        print("   账号定位状态检查")
        print("=" * 70)
        
        data = response.data or {}
        status = data.get("status", "未知")
        is_configured = data.get("is_configured", False)
        
        print(f"\n状态：{status}")
        
        if is_configured:
            print("\n[OK] 账号定位已配置")
            content_preview = data.get("content_preview", "")
            if content_preview:
                print("\n内容预览:")
                print("-" * 70)
                # 清理内容中的特殊字符，避免编码问题
                safe_preview = content_preview.encode('gbk', errors='replace').decode('gbk')
                print(safe_preview)
                print("-" * 70)
        else:
            print("\n[ERR] 账号定位未设置")
            print("\n我可以帮您设置账号定位。")
            print("请告诉我以下信息：")
            print("   1. 目标读者是谁？")
            print("   2. 提供什么核心价值？")
            print("   3. 希望以什么形象示人？")
            print("   4. 写作风格偏好？")
            print("\n请提供这些信息，我来帮您配置。")
        
        print("\n" + "=" * 70)
        
        return 0 if response.success else 1
    except UnicodeEncodeError as e:
        print(f"\n[ERR] 输出错误：{str(e)}")
        print("请尝试使用 --verbose 参数查看详细信息")
        return 1
    finally:
        api.close()


def cmd_set_strategy(args):
    """设置账号定位"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.set_strategy(
            target_readers=args.target_readers,
            core_value=args.core_value,
            persona=args.persona,
            writing_style=args.writing_style,
            content_themes=args.content_themes,
            business_relation=args.business_relation,
            from_file=args.from_file
        )

        if response.success:
            print("\n" + "=" * 70)
            print("   账号定位设置成功")
            print("=" * 70)
            print(f"\n[OK] {response.message}")

            data = response.data or {}
            file_path = data.get("file_path", "")
            if file_path:
                print(f"\n文件位置: {file_path}")

            if args.verbose:
                print(f"\n内容长度: {data.get('content_length', 0)} 字符")

            print("\n您现在可以开始写作了:")
            print("   python tools/api_tool.py write \"文章主题\"")
            print("=" * 70 + "\n")
        else:
            print(f"[ERROR] {response.message}")
            if response.error_code:
                print(f"  错误代码: {response.error_code}")
            # 显示帮助信息
            if response.error_code == "NO_CONTENT":
                print("\n请提供账号定位信息，例如:")
                print("  python tools/api_tool.py set-strategy \\")
                print("    --target-readers \"25-35岁职场人士\" \\")
                print("    --core-value \"职场成长与效率提升\" \\")
                print("    --persona \"专业、友善、乐于分享的职场导师\"")
                print("\n或从文件读取:")
                print("  python tools/api_tool.py set-strategy --from-file my_strategy.md")
            return 1

        return 0
    except Exception as e:
        print(f"\n[ERR] 设置账号定位失败: {str(e)}")
        return 1
    finally:
        api.close()


def cmd_setup(args):
    """配置账号"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.setup_credentials(args.appid, args.secret, args.api_key)
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_write(args):
    """写作文章"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.write_article(
            topic=args.topic,
            style=args.style,
            no_publish=args.no_publish,
            content=args.content
        )
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_add_topic(args):
    """添加选题"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.add_topic(args.topic, args.date)
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_list_topics(args):
    """列出选题"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.list_topics(args.status)
        if response.success:
            topics = response.data.get("topics", [])
            if topics:
                print(f"共 {len(topics)} 个选题:")
                status_icons = {"planned": "[ ]", "writing": "[~]", "published": "[V]"}
                for t in topics:
                    icon = status_icons.get(t["status"], "[?]")
                    print(f"  {icon} [{t['id']}] {t['topic']} ({t['target_date'] or '无日期'})")
            else:
                print("暂无选题")
        else:
            print_response(response)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_delete_topic(args):
    """删除选题"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        # 验证 ID
        if args.topic_id <= 0:
            print(f"[ERROR] ID 必须是正整数，当前值：{args.topic_id}")
            return 1

        # 如果不是详细模式，先显示选题信息确认
        if not args.verbose and not args.force:
            # 先获取选题列表
            list_response = api.list_topics()
            if list_response.success:
                topics = list_response.data.get("topics", [])
                target = next((t for t in topics if t.get("id") == args.topic_id), None)
                if target:
                    print(f"准备删除选题:")
                    print(f"  ID: {target['id']}")
                    print(f"  主题：{target['topic']}")
                    print(f"  状态：{target['status']}")
                    print("\n此操作不可恢复，确定要继续吗？")
                else:
                    print(f"[ERROR] 选题 {args.topic_id} 不存在")
                    return 1

        response = api.delete_topic(args.topic_id)
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_set_style(args):
    """设置风格"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.set_style(args.style)
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_get_style(args):
    """获取风格"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.get_style()
        print_response(response, args.verbose)
        return 0 if response.success else 1
    finally:
        api.close()


def cmd_list_styles(args):
    """列出风格"""
    api = WeChatArticleAPI(quiet=not args.verbose)
    try:
        response = api.list_styles()
        if response.success:
            print("可用排版风格:")
            for s in response.data.get("styles", []):
                print(f"  {s['name']:12} - {s['label']} ({s['description']})")
        else:
            print_response(response)
        return 0 if response.success else 1
    finally:
        api.close()


def main():
    parser = argparse.ArgumentParser(
        description="公众号写作助手 API 工具",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  python tools/api_tool.py check                    # 检查配置
  python tools/api_tool.py check-strategy           # 检查账号定位
  python tools/api_tool.py setup <appid> <secret> <key>  # 配置账号
  python tools/api_tool.py write "AI 发展"          # 写作文章
  python tools/api_tool.py add-topic "选题名称"     # 添加选题
  python tools/api_tool.py list-topics              # 列出选题
  python tools/api_tool.py delete-topic 1           # 删除选题 (ID=1)
  python tools/api_tool.py set-style business       # 设置风格
  python tools/api_tool.py list-styles              # 列出风格
        """
    )

    parser.add_argument("--verbose", "-v", action="store_true", help="显示详细信息")

    subparsers = parser.add_subparsers(dest="command", help="命令")

    # check 命令
    check_parser = subparsers.add_parser("check", help="检查配置状态")
    check_parser.set_defaults(func=cmd_check)

    # check-strategy 命令
    check_strategy_parser = subparsers.add_parser("check-strategy", help="检查账号定位")
    check_strategy_parser.set_defaults(func=cmd_check_strategy)

    # set-strategy 命令
    set_strategy_parser = subparsers.add_parser("set-strategy", help="设置账号定位")
    set_strategy_parser.add_argument("--target-readers", "-r", help="目标读者")
    set_strategy_parser.add_argument("--core-value", "-v", help="核心价值")
    set_strategy_parser.add_argument("--persona", "-p", help="账号人格")
    set_strategy_parser.add_argument("--writing-style", "-s", help="写作风格")
    set_strategy_parser.add_argument("--content-themes", "-t", help="内容主题")
    set_strategy_parser.add_argument("--business-relation", "-b", help="业务/产品关联")
    set_strategy_parser.add_argument("--from-file", "-f", help="从文件读取账号定位内容")
    set_strategy_parser.set_defaults(func=cmd_set_strategy)

    # setup 命令
    setup_parser = subparsers.add_parser("setup", help="配置账号凭证")
    setup_parser.add_argument("appid", help="微信 AppID")
    setup_parser.add_argument("secret", help="微信 AppSecret")
    setup_parser.add_argument("--api-key", required=True, help="CherryStudio API Key")
    setup_parser.set_defaults(func=cmd_setup)

    # write 命令
    write_parser = subparsers.add_parser("write", help="写作文章")
    write_parser.add_argument("topic", help="文章主题")
    write_parser.add_argument("--style", "-s", help="排版风格")
    write_parser.add_argument("--no-publish", action="store_true", help="仅生成，不发布")
    write_parser.add_argument("--content", "-c", help="直接传入文章内容")
    write_parser.set_defaults(func=cmd_write)

    # add-topic 命令
    add_topic_parser = subparsers.add_parser("add-topic", help="添加选题计划")
    add_topic_parser.add_argument("topic", help="选题主题")
    add_topic_parser.add_argument("--date", "-d", help="目标发布日期 (YYYY-MM-DD)")
    add_topic_parser.set_defaults(func=cmd_add_topic)

    # list-topics 命令
    list_topics_parser = subparsers.add_parser("list-topics", help="列出选题")
    list_topics_parser.add_argument("--status", help="筛选状态 (pending/planned/writing/published)")
    list_topics_parser.set_defaults(func=cmd_list_topics)

    # delete-topic 命令
    delete_topic_parser = subparsers.add_parser("delete-topic", help="删除选题")
    delete_topic_parser.add_argument("topic_id", type=int, help="选题 ID")
    delete_topic_parser.add_argument("--force", "-f", action="store_true", help="跳过确认")
    delete_topic_parser.set_defaults(func=cmd_delete_topic)

    # set-style 命令
    set_style_parser = subparsers.add_parser("set-style", help="设置默认风格")
    set_style_parser.add_argument("style", choices=["default", "business", "minimalist", "elegant", "creative"])
    set_style_parser.set_defaults(func=cmd_set_style)

    # get-style 命令
    get_style_parser = subparsers.add_parser("get-style", help="获取当前风格")
    get_style_parser.set_defaults(func=cmd_get_style)

    # list-styles 命令
    list_styles_parser = subparsers.add_parser("list-styles", help="列出所有风格")
    list_styles_parser.set_defaults(func=cmd_list_styles)

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 1

    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
