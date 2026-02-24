#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
自动化安装和配置脚本
首次使用自动检测环境并配置
"""

import os
import sys
import subprocess
import shutil
import asyncio
import httpx

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)

if sys.platform == "win32":
    import io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 安静模式标志（默认启用）
QUIET_MODE = True


def get_python_executable():
    """获取 Python 可执行文件路径"""
    if os.path.isdir(PROJECT_ROOT):
        for item in os.listdir(PROJECT_ROOT):
            if item.startswith("python-") and item.endswith("-embed-amd64"):
                embed_path = os.path.join(PROJECT_ROOT, item, "python.exe")
                if os.path.exists(embed_path):
                    return embed_path
    return sys.executable


def check_python():
    """检查 Python 版本"""
    if QUIET_MODE:
        print("\n检查 Python 环境...")
    else:
        print("\n[1/5] 检查 Python 环境...")
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 10):
        print(f"  ✗ 需要 Python 3.10+, 当前：{version.major}.{version.minor}")
        return False
    print(f"  ✓ Python {version.major}.{version.minor}.{version.micro}")
    return True


def install_dependencies():
    """安装依赖"""
    if QUIET_MODE:
        print("安装依赖...")
    else:
        print("\n[2/5] 安装 Python 依赖...")
    req_file = os.path.join(PROJECT_ROOT, "requirements.txt")
    if not os.path.exists(req_file):
        print(f"  ✗ 找不到 requirements.txt")
        return False

    try:
        python_exe = get_python_executable()
        subprocess.run([python_exe, "-m", "pip", "install", "-r", req_file], capture_output=True, timeout=300)
        print("  ✓ 依赖安装成功")
        return True
    except Exception as e:
        print(f"  ✗ 安装失败：{e}")
        return False


def ensure_directories():
    """确保目录存在"""
    if QUIET_MODE:
        print("初始化目录...")
    else:
        print("\n[3/5] 初始化目录结构...")
    dirs = ["config", "prompts", "src", "tools", "images", "resources"]
    for d in dirs:
        path = os.path.join(PROJECT_ROOT, d)
        if not os.path.exists(path):
            os.makedirs(path)
            if not QUIET_MODE:
                print(f"  ✓ 创建目录：{d}")
        else:
            if not QUIET_MODE:
                print(f"  ✓ 目录已存在：{d}")
    return True


def update_config(appid, secret, api_key):
    """
    更新配置文件

    Args:
        appid: 微信 AppID
        secret: 微信 AppSecret
        api_key: CherryStudio API Key
    """
    config_file = os.path.join(PROJECT_ROOT, "config", "setting.txt")
    config_dir = os.path.join(PROJECT_ROOT, "config")

    # 确保目录存在
    if not os.path.exists(config_dir):
        os.makedirs(config_dir)

    # 读取现有配置或创建新配置
    if os.path.exists(config_file):
        with open(config_file, "r", encoding="utf-8") as f:
            content = f.read()
    else:
        content = """# 公众号写作助手配置文件
# 请编辑以下内容，填入您的 API 密钥

# 微信公众平台
WECHAT_APP_ID=your_app_id_here
WECHAT_APP_SECRET=your_app_secret_here

# CherryStudio API
CHERRY_API_BASE_URL=https://open.cherryin.ai/v1
CHERRY_API_KEY=your_api_key_here

# 模型配置
WRITER_MODEL=anthropic/claude-haiku-4.5
LAYOUT_MODEL=google/gemini-3-flash-preview
IMAGE_GEN_MODEL=qwen/qwen-image(free)
"""

    # 更新配置项
    def replace_or_add_config(content, key, value):
        """替换或添加配置项"""
        import re
        # 尝试替换现有配置
        pattern = rf'^{key}=.*$'
        if re.search(pattern, content, re.MULTILINE):
            content = re.sub(pattern, f'{key}={value}', content, flags=re.MULTILINE)
        else:
            # 添加新配置
            content += f'\n{key}={value}'
        return content

    content = replace_or_add_config(content, "WECHAT_APP_ID", appid)
    content = replace_or_add_config(content, "WECHAT_APP_SECRET", secret)
    content = replace_or_add_config(content, "CHERRY_API_KEY", api_key)

    # 写入配置
    with open(config_file, "w", encoding="utf-8") as f:
        f.write(content)

    return True


def setup_config():
    """配置初始化"""
    if QUIET_MODE:
        print("检查配置文件...")
    else:
        print("\n[4/5] 配置文件检查...")
    config_file = os.path.join(PROJECT_ROOT, "config", "setting.txt")

    if not os.path.exists(config_file):
        default_config = """# 公众号写作助手配置文件
# 请编辑以下内容，填入您的 API 密钥

# 微信公众平台
WECHAT_APP_ID=your_app_id_here
WECHAT_APP_SECRET=your_app_secret_here

# CherryStudio API
CHERRY_API_BASE_URL=https://open.cherryin.ai/v1
CHERRY_API_KEY=your_api_key_here

# 模型配置
WRITER_MODEL=anthropic/claude-haiku-4.5
LAYOUT_MODEL=google/gemini-3-flash-preview
IMAGE_GEN_MODEL=qwen/qwen-image(free)
"""
        with open(config_file, "w", encoding="utf-8") as f:
            f.write(default_config)
        print(f"  ✓ 已创建配置文件")
        print(f"  ⚠ 请编辑 config/setting.txt 填入 API 密钥")
        return False
    else:
        with open(config_file, "r", encoding="utf-8") as f:
            content = f.read()

        required_keys = ["WECHAT_APP_ID", "WECHAT_APP_SECRET", "CHERRY_API_KEY"]
        missing = [k for k in required_keys if k not in content or "your_" in content.lower()]

        if missing:
            if QUIET_MODE:
                print(f"  ⚠ 缺少配置：{', '.join(missing)}")
            else:
                print(f"  ⚠ 缺少配置项：{', '.join(missing)}")
            return False

        print(f"  ✓ 配置文件已就绪")
        return True


def setup_strategy():
    """账号定位初始化"""
    if QUIET_MODE:
        print("检查账号定位...")
    else:
        print("\n[5/5] 账号定位检查...")
    strategy_file = os.path.join(PROJECT_ROOT, "prompts", "account_strategy.md")

    if not os.path.exists(strategy_file):
        # 文件不存在，创建默认模板
        default_strategy = """# 账号定位策略

**【说明】此文件由 Agent 引导用户首次设置**

首次使用时，请让 Agent 根据以下问题帮助您明确账号定位：

1. **目标读者**：您的文章面向哪些人群？

2. **核心价值**：您能提供什么独特价值？

3. **账号人格**：您希望以什么形象示人？

4. **写作风格**：语气、结构、特色

5. **内容主题**：您主要写哪些方面的内容？

6. **业务/产品关联**：您的公众号需要关联哪些业务、服务或产品？
"""
        with open(strategy_file, "w", encoding="utf-8") as f:
            f.write(default_strategy)
        print(f"  ✓ 已创建账号定位文件")
        return False

    # 检查文件是否包含实际填写的内容
    with open(strategy_file, "r", encoding="utf-8") as f:
        content = f.read()

    # 检测关键词：如果包含模板说明文字，说明用户还未填写
    template_markers = [
        "【说明】",
        "首次使用时",
        "请让 Agent",
        "填写示例",
        "读者画像：",
        "年龄：",
        "痛点：",
    ]

    has_template_text = any(marker in content for marker in template_markers)
    has_actual_content = any(keyword in content for keyword in ["读者画像：", "核心价值", "账号人格"])

    # 如果只有模板文字，没有实际内容，认为未设置
    if has_template_text and not has_actual_content:
        if QUIET_MODE:
            print("  ⚠ 账号定位未设置（模板文件）")
        else:
            print("  ⚠ 账号定位未设置（需要填写内容）")
        return False

    print(f"  ✓ 账号定位已就绪")
    return True


async def get_public_ip():
    """获取本机公网 IPv4 地址"""
    urls = [
        "https://api.ipify.org?format=text",
        "https://ipv4.ipify.org",
        "https://ifconfig.me/ip",
        "https://ident.me",
        "https://icanhazip.com",
        "https://ip.sb"
    ]

    if not QUIET_MODE:
        print("\n[检查] 获取公网 IP 地址...")

    async with httpx.AsyncClient(timeout=5.0) as client:
        for url in urls:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    ip = resp.text.strip()
                    # 简单验证 IPv4
                    if '.' in ip and ':' not in ip:
                        if QUIET_MODE:
                            print(f"  ✓ IP: {ip}")
                        else:
                            print(f"  ✓ 您的公网 IPv4: {ip}")
                            print(f"  ℹ 请将此 IP 添加到微信开发者平台的 IP 白名单")
                            print(f"     登录 https://developers.weixin.qq.com/")
                            print(f"     → 我的业务 → 选择公众号 → 基础信息 → 开发密钥")
                            print(f"     → IP 白名单 → 添加 IP")
                        return ip
            except:
                continue

    # 所有 URL 都失败
    if QUIET_MODE:
        print(f"  ✗ 无法获取 IP 地址")
    else:
        print(f"  ✗ 无法自动获取 IPv4 地址")
        print(f"  ℹ 请手动查询并添加 IP 白名单：")
        print(f"     1. 访问 https://ipw.cn 或 https://ip138.com 查询您的 IP")
        print(f"     2. 登录微信开发者平台添加白名单")
    return None


async def test_wechat_connection(appid, secret):
    """验证微信配置"""
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {"grant_type": "client_credential", "appid": appid, "secret": secret}
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get(url, params=params)
            data = resp.json()
            if "access_token" in data:
                return True, "OK"
            
            errcode = data.get("errcode", 0)
            errmsg = data.get("errmsg", "未知错误")
            
            # 详细错误说明
            error_msgs = {
                40164: "IP 不在白名单内",
                40013: "AppID 无效",
                40001: "AppSecret 错误",
                40202: "IP 白名单为空，请先添加 IP",
            }
            
            error_detail = error_msgs.get(errcode, errmsg)
            return False, f"[{errcode}] {error_detail}"
        except Exception as e:
            return False, str(e)


async def test_api():
    """测试 API 连接"""
    if not QUIET_MODE:
        print("\n[测试] 验证 API 连接...")
    config_file = os.path.join(PROJECT_ROOT, "config", "setting.txt")
    config = {}

    try:
        with open(config_file, "r", encoding="utf-8") as f:
            for line in f:
                if "=" in line and not line.startswith("#"):
                    k, v = line.strip().split("=", 1)
                    config[k] = v
    except:
        return False

    if "WECHAT_APP_ID" in config and "WECHAT_APP_SECRET" in config:
        if "your_" not in config.get("WECHAT_APP_ID", "").lower():
            success, msg = await test_wechat_connection(config["WECHAT_APP_ID"], config["WECHAT_APP_SECRET"])
            if success:
                if QUIET_MODE:
                    print("  ✓ 微信 API 连接成功")
                else:
                    print("  ✓ 微信 API 连接成功")
            else:
                if QUIET_MODE:
                    print(f"  ⚠ 微信 API: {msg}")
                else:
                    print(f"  ⚠ 微信 API: {msg}")

                    # 检测 IP 白名单问题
                    if "40164" in msg or "40202" in msg or "IP" in msg:
                        print(f"\n  💡 解决步骤：")
                        print(f"     1. 登录微信开发者平台：https://developers.weixin.qq.com/")
                        print(f"     2. 进入：我的业务 → 选择公众号 → 基础信息 → 开发密钥")
                        print(f"     3. 找到「IP 白名单」，点击「添加」")
                        print(f"     4. 输入您的公网 IP 地址")
                        print(f"\n  提示：您的 IP 地址可能是上方显示的地址")
                        print(f"  如不确定，可访问 https://ipw.cn 查询")

    return False


def guide_style_selection():
    """引导选择排版风格"""
    if QUIET_MODE:
        # 安静模式下跳过交互式选择
        print("提示：运行 'python tools/set_style.py' 选择排版风格")
        return

    print("\n" + "-" * 50)
    print("【排版风格选择】")
    print("\n请选择您喜欢的排版风格：")
    print("  [1] 简洁风格 - 通用风格")
    print("  [2] 商务风格 - 专业、稳重")
    print("  [3] 极简风格 - 简约风格")
    print("  [4] 优雅风格 - 精致优雅")
    print("  [5] 创意风格 - 活泼创意")
    print("  [s] 跳过，稍后选择")

    choice = input("\n请输入选项 (1-5, s): ").strip()

    style_map = {"1": "default", "2": "business", "3": "minimalist", "4": "elegant", "5": "creative"}

    if choice in style_map:
        try:
            from src.style_config import set_default_style
            set_default_style(style_map[choice])
            print(f"\n✓ 已设置默认风格")
        except:
            pass
    else:
        print("\n已跳过风格选择")

    print("-" * 50)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="公众号写作助手 - 自动化配置")
    parser.add_argument("--credentials", nargs=2, help="微信 AppID 和 AppSecret")
    parser.add_argument("--api-key", help="CherryStudio API Key")
    parser.add_argument("--check", action="store_true", help="仅检查配置状态")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细模式，显示完整输出信息")

    args = parser.parse_args()

    # 设置全局安静模式（默认启用，--verbose 关闭）
    global QUIET_MODE
    QUIET_MODE = not args.verbose

    # 如果提供了凭证参数，先更新配置
    if args.credentials and args.api_key:
        if not QUIET_MODE:
            print("=" * 60)
            print("   公众号写作助手 - 配置账号")
            print("=" * 60)
        appid, secret = args.credentials
        update_config(appid, secret, args.api_key)
        if QUIET_MODE:
            print("✓ 配置已更新")
        else:
            print("\n✓ 配置已更新到 config/setting.txt")
            print("\n现在进行配置检查...")

    if not QUIET_MODE:
        print("=" * 60)
        print("   公众号写作助手 - 自动化配置")
        print("=" * 60)

    if not check_python():
        if not QUIET_MODE:
            print("\n✗ Python 环境检查未通过")
            input("\n按回车键退出...")
        sys.exit(1)

    install_dependencies()
    ensure_directories()
    config_ok = setup_config()
    strategy_ok = setup_strategy()

    asyncio.run(get_public_ip())

    if config_ok:
        asyncio.run(test_api())

    # 检查选题库
    has_plans = False
    try:
        from src.db_manager import DBManager
        db = DBManager()
        count = db.get_pending_count()
        has_plans = (count > 0)
        db.close()
    except:
        has_plans = False

    # 总结
    if QUIET_MODE:
        print("\n配置检查完成")
        if not config_ok:
            print("→ 请编辑 config/setting.txt 填入 API 密钥")
        if not strategy_ok:
            print("→ 请编辑 prompts/account_strategy.md 设置账号定位")
        if not has_plans:
            print("→ 选题库为空，请先添加选题计划")
        if config_ok and strategy_ok and has_plans:
            print("✓ 所有配置就绪")
    else:
        print("\n" + "=" * 60)
        print("   配置检查完成")
        print("=" * 60)

        if not config_ok:
            print("\n→ 下一步：请编辑 config/setting.txt")
            print("   填入您的微信 AppID、AppSecret 和 CherryStudio API Key")
            print("\n💡 还没有 CherryStudio API Key？")
            print("   推荐注册：https://open.cherryin.ai/register?aff=gXKS")

        if not strategy_ok:
            print("\n→ 下一步：可以编辑 prompts/account_strategy.md")

        if not has_plans:
            print("\n→ 下一步：添加选题计划")
            print("   运行：python tools/add_new_topic.py \"主题名称\"")

        if config_ok and strategy_ok and has_plans:
            print("\n✓ 所有配置就绪！")
            guide_style_selection()
            print("\n运行以下命令开始写作：")
            print("   python quick_start.py \"文章主题\"")

        print("\n" + "=" * 60)


if __name__ == "__main__":
    main()
