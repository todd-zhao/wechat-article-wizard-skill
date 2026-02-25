#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号写作助手 - API 封装层
为 Agent 提供简洁的 API 接口，隐藏内部实现细节

注意：本模块会自动获取 Skill 包根目录，支持在任意位置部署
"""

import os
import sys
from pathlib import Path
from dataclasses import dataclass
from typing import Any, Optional

# 自动获取 Skill 包根目录（基于当前文件位置）
# 这样无论 Skill 包部署在哪里都能正确工作
SKILL_ROOT = Path(__file__).parent.parent

# 添加项目路径到 sys.path
sys.path.insert(0, str(SKILL_ROOT))
sys.path.insert(0, str(SKILL_ROOT / "src"))

from src.db_manager import DBManager
from src.status_checker import StatusChecker


@dataclass
class APIResponse:
    """API 响应基类"""
    success: bool
    message: str
    data: Any = None
    error_code: str = None


class WeChatArticleAPI:
    """公众号写作助手 API 封装"""

    def __init__(self, quiet: bool = True):
        """
        初始化 API

        Args:
            quiet: 是否启用安静模式（默认 True）
        """
        self.quiet = quiet
        self.db = None
        self.skill_root = SKILL_ROOT

    def _get_tool_path(self, tool_name: str) -> Path:
        """获取工具脚本的绝对路径"""
        return self.skill_root / "tools" / tool_name

    def _run_tool(self, tool_name: str, args: list = None, capture: bool = True) -> tuple:
        """
        运行工具脚本

        Args:
            tool_name: 工具脚本名称（如 api_tool.py）
            args: 命令行参数列表
            capture: 是否捕获输出

        Returns:
            (returncode, stdout, stderr)
        """
        import subprocess

        tool_path = self._get_tool_path(tool_name)

        # 检查文件是否存在
        if not tool_path.exists():
            return (
                -1,
                "",
                f"错误：找不到工具脚本 '{tool_path}'\n"
                f"请确认 Skill 包部署完整"
            )

        cmd = [sys.executable, str(tool_path)]
        if args:
            cmd.extend(args)

        try:
            result = subprocess.run(
                cmd,
                capture_output=capture,
                text=True,
                timeout=300,
                cwd=str(self.skill_root)  # 在 Skill 根目录运行
            )
            return (result.returncode, result.stdout, result.stderr)
        except subprocess.TimeoutExpired:
            return (-1, "", f"错误：命令执行超时（超过 5 分钟）")
        except FileNotFoundError as e:
            return (-1, "", f"错误：Python 解释器未找到 - {str(e)}")
        except Exception as e:
            return (-1, "", f"错误：执行异常 - {str(e)}")

    def _get_db(self):
        """获取数据库连接（懒加载）"""
        if self.db is None:
            self.db = DBManager()
        return self.db

    def close(self):
        """关闭数据库连接"""
        if self.db:
            self.db.close()
            self.db = None

    # ========== 配置管理接口 ==========

    def check_config(self) -> APIResponse:
        """
        检查配置状态

        Returns:
            APIResponse: 包含配置状态的响应
        """
        try:
            # 获取详细配置状态
            config_details = self._get_config_details()

            # 检查是否有未配置的项目
            missing_items = []
            for name, info in config_details.items():
                status = info.get("status", "")
                if "[ERR]" in status or "未配置" in status or "未设置" in status or "无选题" in status:
                    missing_items.append(f"{name} {status}")

            # 检查 IP 白名单问题（仅当基础配置已完成时）
            ip_whitelist_issue = self._check_ip_whitelist_and_update_details(config_details)
            if ip_whitelist_issue:
                # 将 IP 白名单问题添加到缺失项
                missing_items.append(ip_whitelist_issue)
                # 在配置详情中也标记
                config_details["IP白名单"] = {
                    "status": "[ERR] " + ip_whitelist_issue,
                    "value": "需要添加"
                }

            # 判断是否所有配置都通过
            is_ready = len(missing_items) == 0

            if is_ready:
                return APIResponse(
                    success=True,
                    message="所有配置检查通过",
                    data={
                        "is_ready": True,
                        "config_details": config_details,
                        "missing_items": []
                    }
                )
            else:
                return APIResponse(
                    success=False,
                    message="配置不完整，需要完成以下配置",
                    data={
                        "is_ready": False,
                        "missing_items": missing_items,
                        "config_details": config_details,
                        "how_to_get": {
                            "微信 AppID": "登录微信开发者平台 → 我的业务 → 选择公众号 → 基础信息 → 开发者 ID",
                            "微信 AppSecret": "同上页面，点击'重置'生成新的密钥（需管理员扫码）",
                            "CherryStudio API Key": "注册 CherryStudio → 登录后在设置中生成 API Key",
                            "账号定位": "提供账号定位信息后由 Agent 配置",
                            "选题计划": "提供选题主题后由 Agent 添加",
                            "IP白名单": "登录微信开发者平台 → 开发管理 → IP白名单 → 添加服务器公网IP"
                        }
                    }
                )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"检查失败：{str(e)}",
                error_code="CHECK_ERROR"
            )

    def _check_ip_whitelist_and_update_details(self, config_details: dict) -> Optional[str]:
        """
        检查 IP 白名单问题并更新配置详情

        Returns:
            Optional[str]: 如果有问题返回描述，否则返回 None
        """
        try:
            from src.config import Config
            import httpx

            app_id = Config.WECHAT_APP_ID
            app_secret = Config.WECHAT_APP_SECRET

            # 检查凭证是否已配置
            invalid_wechat_values = ["", "your_app_id_here", "your_app_secret_here",
                                     "test_appid", "test_secret", "fake_appid", "fake_secret"]

            if not app_id or app_id in invalid_wechat_values:
                return None
            if not app_secret or app_secret in invalid_wechat_values:
                return None

            # 尝试获取 access_token
            url = f"https://api.weixin.qq.com/cgi-bin/token?grant_type=client_credential&appid={app_id}&secret={app_secret}"

            try:
                response = httpx.get(url, timeout=10.0)
                data = response.json()

                if "access_token" in data:
                    # 成功，标记为已检查
                    config_details["IP白名单"] = {
                        "status": "✓ 已通过",
                        "value": "已验证"
                    }
                    return None

                # 检查错误码
                errcode = data.get("errcode")
                errmsg = data.get("errmsg", "")

                if errcode == 40164:
                    return "IP 未在微信白名单中"
                elif errcode == 40202:
                    return "IP 白名单为空，请添加服务器IP"
                elif errcode == -1:
                    return "微信 API 服务异常（可能 IP 未在白名单）"
                else:
                    # 其他错误，不阻断流程
                    config_details["IP白名单"] = {
                        "status": "? 未确定",
                        "value": errmsg[:30] if errmsg else "需手动验证"
                    }
                    return None

            except Exception as e:
                config_details["IP白名单"] = {
                    "status": "? 检查失败",
                    "value": str(e)[:30]
                }
                return None

        except Exception:
            return None

    def _get_config_details(self) -> dict:
        """获取配置详细信息"""
        from src.config import Config
        Config.reload()

        details = {}

        # 微信配置检查
        # 无效值列表：默认值、测试值、空值等
        invalid_wechat_values = ["", "your_app_id_here", "your_app_secret_here", 
                                  "test_appid", "test_secret", "fake_appid", "fake_secret"]
        
        if Config.WECHAT_APP_ID and Config.WECHAT_APP_ID not in invalid_wechat_values:
            details["微信 AppID"] = {"status": "✓ 已配置", "value": "***" + Config.WECHAT_APP_ID[-4:]}
        else:
            details["微信 AppID"] = {"status": "✗ 未配置", "value": "-"}

        if Config.WECHAT_APP_SECRET and Config.WECHAT_APP_SECRET not in invalid_wechat_values:
            details["微信 AppSecret"] = {"status": "✓ 已配置", "value": "***" + Config.WECHAT_APP_SECRET[-4:]}
        else:
            details["微信 AppSecret"] = {"status": "✗ 未配置", "value": "-"}

        # API 配置检查
        invalid_api_values = ["", "your_api_key_here", "test_apikey", "fake_apikey", "sk_test"]
        
        if Config.CHERRY_API_KEY and Config.CHERRY_API_KEY not in invalid_api_values:
            details["CherryStudio API Key"] = {"status": "✓ 已配置", "value": "***" + Config.CHERRY_API_KEY[-8:]}
        else:
            details["CherryStudio API Key"] = {"status": "✗ 未配置", "value": "-"}

        # 账号定位
        strategy_file = Path(__file__).parent.parent / "prompts" / "account_strategy.md"
        if strategy_file.exists() and strategy_file.stat().st_size > 50:
            with open(strategy_file, "r", encoding="utf-8") as f:
                content = f.read()
            template_markers = ["【说明】", "首次使用时", "请让 Agent"]
            has_actual = any(k in content for k in ["读者画像", "核心价值", "账号人格"])
            if has_actual and not any(m in content for m in template_markers):
                details["账号定位"] = {"status": "✓ 已配置", "value": "已设置"}
            else:
                details["账号定位"] = {"status": "✗ 未设置", "value": "模板文件"}
        else:
            details["账号定位"] = {"status": "✗ 未设置", "value": "-"}

        # 选题计划
        try:
            db = self._get_db()
            count = db.get_pending_count()
            if count > 0:
                details["选题计划"] = {"status": f"✓ 有 {count} 个选题", "value": f"{count} 个"}
            else:
                details["选题计划"] = {"status": "✗ 无选题", "value": "0 个"}
        except:
            details["选题计划"] = {"status": "✗ 未检查", "value": "-"}

        return details

    def setup_credentials(self, appid: str, secret: str, api_key: str) -> APIResponse:
        """
        配置账号凭证

        Args:
            appid: 微信 AppID
            secret: 微信 AppSecret
            api_key: CherryStudio API Key

        Returns:
            APIResponse: 配置结果
        """
        try:
            import time

            # 提示用户预期
            print("\n[进度] 正在配置账号凭证...")
            print("        初次配置需要 2-3 分钟，请耐心等待...")
            print("        （过程中请勿关闭或中断）\n")

            start_time = time.time()
            
            # 使用 _run_tool 运行工具脚本
            returncode, stdout, stderr = self._run_tool(
                "auto_setup.py",
                ["--credentials", appid, secret, "--api-key", api_key],
                capture=True
            )
            
            elapsed = time.time() - start_time

            if returncode == 0:
                return APIResponse(
                    success=True,
                    message=f"账号配置成功（耗时：{elapsed:.1f}秒）",
                    data={"configured": True, "elapsed": elapsed}
                )
            else:
                return APIResponse(
                    success=False,
                    message=f"配置失败：{stderr}",
                    error_code="SETUP_ERROR"
                )
        except subprocess.TimeoutExpired:
            return APIResponse(
                success=False,
                message="配置超时（超过 3 分钟），请检查网络连接后重试",
                error_code="SETUP_TIMEOUT"
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"配置异常：{str(e)}",
                error_code="SETUP_ERROR"
            )

    # ========== 账号定位接口 ==========

    def check_strategy(self) -> APIResponse:
        """
        检查账号定位状态

        Returns:
            APIResponse: 包含账号定位状态的响应
        """
        try:
            strategy_file = Path(__file__).parent.parent / "prompts" / "account_strategy.md"
            
            if not strategy_file.exists():
                return APIResponse(
                    success=False,
                    message="账号定位文件不存在",
                    data={
                        "is_configured": False,
                        "status": "文件不存在",
                        "how_to_setup": "账号定位文件不存在，需要创建并填写账号定位信息"
                    },
                    error_code="STRATEGY_NOT_FOUND"
                )
            
            # 检查文件大小
            if strategy_file.stat().st_size < 50:
                return APIResponse(
                    success=False,
                    message="账号定位文件为空",
                    data={
                        "is_configured": False,
                        "status": "文件为空",
                        "how_to_setup": "账号定位文件为空，需要填写账号定位信息"
                    },
                    error_code="STRATEGY_EMPTY"
                )
            
            # 读取内容检查是否为模板
            with open(strategy_file, "r", encoding="utf-8") as f:
                content = f.read()
            
            template_markers = ["【说明】", "首次使用时", "请让 Agent", "填写示例"]
            has_actual = any(k in content for k in ["读者画像", "核心价值", "账号人格", "目标读者"])
            
            if has_actual and not any(m in content for m in template_markers):
                # 已配置
                return APIResponse(
                    success=True,
                    message="账号定位已配置",
                    data={
                        "is_configured": True,
                        "status": "已配置",
                        "content_preview": content[:200] + "..." if len(content) > 200 else content
                    }
                )
            else:
                # 模板文件，未配置
                return APIResponse(
                    success=False,
                    message="账号定位未设置（当前为模板文件）",
                    data={
                        "is_configured": False,
                        "status": "模板文件",
                        "how_to_setup": "需要编辑 prompts/account_strategy.md 文件，填写以下信息：\n1. 目标读者\n2. 核心价值\n3. 账号人格\n4. 写作风格\n5. 内容主题\n6. 业务/产品关联"
                    },
                    error_code="STRATEGY_TEMPLATE"
                )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"检查账号定位失败：{str(e)}",
                error_code="STRATEGY_CHECK_ERROR"
            )

    def set_strategy(
        self,
        target_readers: str = None,
        core_value: str = None,
        persona: str = None,
        writing_style: str = None,
        content_themes: str = None,
        business_relation: str = None,
        from_file: str = None
    ) -> APIResponse:
        """
        设置账号定位

        Args:
            target_readers: 目标读者（谁在读你的文章）
            core_value: 核心价值（你能提供什么独特价值）
            persona: 账号人格（希望以什么形象示人）
            writing_style: 写作风格偏好
            content_themes: 内容主题方向
            business_relation: 业务/产品关联
            from_file: 从文件读取账号定位内容（优先）

        Returns:
            APIResponse: 设置结果
        """
        try:
            strategy_file = Path(__file__).parent.parent / "prompts" / "account_strategy.md"

            # 如果指定了从文件读取
            if from_file:
                if not os.path.exists(from_file):
                    return APIResponse(
                        success=False,
                        message=f"文件不存在：{from_file}",
                        error_code="FILE_NOT_FOUND"
                    )
                with open(from_file, "r", encoding="utf-8") as f:
                    content = f.read()

                if len(content) < 50:
                    return APIResponse(
                        success=False,
                        message="文件内容太少，请提供完整的账号定位信息",
                        error_code="CONTENT_TOO_SHORT"
                    )
            else:
                # 从参数构建账号定位内容
                if not any([target_readers, core_value, persona, writing_style, content_themes, business_relation]):
                    return APIResponse(
                        success=False,
                        message="请提供账号定位信息，或使用 --from-file 参数从文件读取",
                        error_code="NO_CONTENT"
                    )

                # 构建账号定位内容
                sections = []

                if target_readers:
                    sections.append(f"## 目标读者\n{target_readers}")
                if core_value:
                    sections.append(f"## 核心价值\n{core_value}")
                if persona:
                    sections.append(f"## 账号人格\n{persona}")
                if writing_style:
                    sections.append(f"## 写作风格\n{writing_style}")
                if content_themes:
                    sections.append(f"## 内容主题\n{content_themes}")
                if business_relation:
                    sections.append(f"## 业务/产品关联\n{business_relation}")

                content = "\n\n".join(sections)

            # 确保目录存在
            strategy_file.parent.mkdir(parents=True, exist_ok=True)

            # 写入文件
            with open(strategy_file, "w", encoding="utf-8") as f:
                f.write(content)

            return APIResponse(
                success=True,
                message="账号定位已设置",
                data={
                    "is_configured": True,
                    "file_path": str(strategy_file),
                    "content_length": len(content)
                }
            )

        except Exception as e:
            return APIResponse(
                success=False,
                message=f"设置账号定位失败：{str(e)}",
                error_code="STRATEGY_SET_ERROR"
            )

    # ========== 文章写作接口 ==========

    def write_article(self, topic: str, style: str = None,
                      no_publish: bool = False,
                      content: str = None,
                      from_file: str = None) -> APIResponse:
        """
        写作文章

        Args:
            topic: 文章主题
            style: 排版风格（可选）
            no_publish: 是否跳过发布（默认 False）
            content: 直接传入文章内容（可选）
            from_file: 从文件读取文章（可选）

        Returns:
            APIResponse: 写作结果
        """
        try:
            import time
            
            # 先检查配置
            check_result = self.check_config()
            if not check_result.success:
                return check_result

            data = check_result.data or {}
            if not data.get("has_plans", False):
                return APIResponse(
                    success=False,
                    message="选题库为空，请先添加选题计划",
                    error_code="NO_PLANS"
                )

            # 提示用户预期
            print("\n[进度] 正在创作文章...")
            print("        预计需要 3-5 分钟，包含以下步骤：")
            print("        1. AI 写作（约 1-2 分钟）")
            print("        2. 生成配图（约 1-2 分钟）")
            print("        3. HTML 排版（约 30 秒）")
            if not no_publish:
                print("        4. 发布到微信（约 30 秒）")
            print("        请耐心等待...\n")
            
            start_time = time.time()

            # 使用 asyncio 运行
            from quick_start import generate_article, load_settings, load_prompt_file
            import asyncio

            async def run_writer():
                config = load_settings()
                strategy = load_prompt_file("account_strategy.md")

                if not strategy or len(strategy) < 50:
                    return APIResponse(
                        success=False,
                        message="账号定位未设置，请先设置 prompts/account_strategy.md",
                        error_code="NO_STRATEGY"
                    )

                await generate_article(
                    topic=topic,
                    no_publish=no_publish,
                    article_content=content,
                    style=style or "default",
                    quiet=self.quiet
                )
                
                elapsed = time.time() - start_time
                return APIResponse(
                    success=True,
                    message=f"文章《{topic}》生成完成（耗时：{elapsed:.1f}秒）",
                    data={"topic": topic, "style": style, "elapsed": elapsed}
                )

            return asyncio.run(run_writer())

        except asyncio.TimeoutError:
            return APIResponse(
                success=False,
                message="写作超时（超过 10 分钟），请检查网络连接后重试",
                error_code="WRITE_TIMEOUT"
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"写作失败：{str(e)}",
                error_code="WRITE_ERROR"
            )

    # ========== 选题管理接口 ==========

    def add_topic(self, topic: str, target_date: str = None) -> APIResponse:
        """
        添加选题计划

        Args:
            topic: 选题主题
            target_date: 目标发布日期（可选，格式：YYYY-MM-DD）

        Returns:
            APIResponse: 添加结果
        """
        try:
            db = self._get_db()
            db.add_plan(topic, target_date)

            return APIResponse(
                success=True,
                message=f"选题《{topic}》添加成功",
                data={"topic": topic, "target_date": target_date}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"添加选题失败：{str(e)}",
                error_code="ADD_TOPIC_ERROR"
            )

    def list_topics(self, status: str = None) -> APIResponse:
        """
        列出选题

        Args:
            status: 筛选状态（planned/writing/published）

        Returns:
            APIResponse: 选题列表
        """
        try:
            db = self._get_db()

            if status == "pending":
                plans = db.get_pending_plans()
            else:
                plans = db.get_all_plans_raw()

            topics = []
            for plan in plans:
                topics.append({
                    "id": plan[0],
                    "topic": plan[1],
                    "status": plan[5] if len(plan) > 5 else "unknown",
                    "target_date": plan[3],
                    "media_id": plan[6] if len(plan) > 6 else None
                })

            return APIResponse(
                success=True,
                message=f"共 {len(topics)} 个选题",
                data={"topics": topics, "count": len(topics)}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"查询选题失败：{str(e)}",
                error_code="LIST_ERROR"
            )

    def delete_topic(self, topic_id: int) -> APIResponse:
        """
        删除选题

        Args:
            topic_id: 选题 ID

        Returns:
            APIResponse: 删除结果
        """
        # 验证 ID 类型
        if not isinstance(topic_id, int):
            return APIResponse(
                success=False,
                message="ID 必须是整数",
                error_code="INVALID_ID"
            )

        # 验证 ID 范围
        if topic_id <= 0:
            return APIResponse(
                success=False,
                message="ID 必须是正整数（大于 0）",
                error_code="INVALID_ID"
            )

        try:
            db = self._get_db()

            # 先检查选题是否存在
            db.cursor.execute("SELECT id, topic FROM article_plans WHERE id = ?", (topic_id,))
            row = db.cursor.fetchone()

            if row is None:
                return APIResponse(
                    success=False,
                    message=f"选题 {topic_id} 不存在",
                    error_code="TOPIC_NOT_FOUND",
                    data={"invalid_id": topic_id}
                )

            # 获取选题信息用于返回
            old_id, old_topic = row

            # 执行删除
            db.delete_plan(topic_id)

            # 验证是否真的删除了
            db.cursor.execute("SELECT COUNT(*) FROM article_plans WHERE id = ?", (topic_id,))
            count = db.cursor.fetchone()[0]

            if count > 0:
                return APIResponse(
                    success=False,
                    message=f"删除失败：选题 {topic_id} 仍然存在",
                    error_code="DELETE_FAILED"
                )

            return APIResponse(
                success=True,
                message=f"选题《{old_topic}》(ID:{old_id}) 已删除",
                data={"deleted_id": old_id, "deleted_topic": old_topic}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"删除选题失败：{str(e)}",
                error_code="DELETE_ERROR"
            )

    def get_pending_count(self) -> APIResponse:
        """
        获取待写选题数量

        Returns:
            APIResponse: 包含数量的响应
        """
        try:
            db = self._get_db()
            count = db.get_pending_count()

            return APIResponse(
                success=True,
                message=f"待写选题：{count} 个",
                data={"count": count}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"查询失败：{str(e)}",
                error_code="COUNT_ERROR"
            )

    # ========== 风格管理接口 ==========

    def set_style(self, style: str) -> APIResponse:
        """
        设置默认排版风格

        Args:
            style: 风格名称（default/business/minimalist/elegant/creative）

        Returns:
            APIResponse: 设置结果
        """
        try:
            from src.style_config import set_default_style
            set_default_style(style)

            return APIResponse(
                success=True,
                message=f"已设置默认风格：{style}",
                data={"style": style}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"设置风格失败：{str(e)}",
                error_code="STYLE_ERROR"
            )

    def get_style(self) -> APIResponse:
        """
        获取当前默认风格

        Returns:
            APIResponse: 包含风格的响应
        """
        try:
            from src.style_config import get_default_style
            style = get_default_style()

            return APIResponse(
                success=True,
                message=f"当前风格：{style}",
                data={"style": style}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"查询风格失败：{str(e)}",
                error_code="STYLE_ERROR"
            )

    def list_styles(self) -> APIResponse:
        """
        列出所有可用风格

        Returns:
            APIResponse: 风格列表
        """
        try:
            styles = [
                {"name": "default", "label": "简洁风格", "description": "通用风格"},
                {"name": "business", "label": "商务风格", "description": "专业、稳重"},
                {"name": "minimalist", "label": "极简风格", "description": "简约风格"},
                {"name": "elegant", "label": "优雅风格", "description": "精致优雅"},
                {"name": "creative", "label": "创意风格", "description": "活泼创意"},
            ]

            return APIResponse(
                success=True,
                message="共 5 种风格",
                data={"styles": styles, "count": len(styles)}
            )
        except Exception as e:
            return APIResponse(
                success=False,
                message=f"查询风格失败：{str(e)}",
                error_code="STYLE_ERROR"
            )


# ========== 便捷函数 ==========

def check_config() -> APIResponse:
    """检查配置状态"""
    api = WeChatArticleAPI()
    try:
        return api.check_config()
    finally:
        api.close()


def setup_credentials(appid: str, secret: str, api_key: str) -> APIResponse:
    """配置账号凭证"""
    api = WeChatArticleAPI()
    try:
        return api.setup_credentials(appid, secret, api_key)
    finally:
        api.close()


def write_article(topic: str, **kwargs) -> APIResponse:
    """写作文章"""
    api = WeChatArticleAPI()
    try:
        return api.write_article(topic, **kwargs)
    finally:
        api.close()


def add_topic(topic: str, target_date: str = None) -> APIResponse:
    """添加选题计划"""
    api = WeChatArticleAPI()
    try:
        return api.add_topic(topic, target_date)
    finally:
        api.close()


def list_topics(status: str = None) -> APIResponse:
    """列出选题"""
    api = WeChatArticleAPI()
    try:
        return api.list_topics(status)
    finally:
        api.close()


if __name__ == "__main__":
    # 测试 API
    api = WeChatArticleAPI(quiet=False)

    print("=" * 50)
    print("公众号写作助手 API 测试")
    print("=" * 50)

    # 测试配置检查
    print("\n[1] 检查配置...")
    result = api.check_config()
    print(f"    结果：{result.message}")

    # 测试风格列表
    print("\n[2] 获取风格列表...")
    result = api.list_styles()
    print(f"    结果：{result.message}")
    if result.data:
        for s in result.data.get("styles", []):
            print(f"      - {s['label']}: {s['description']}")

    api.close()
    print("\n测试完成")
