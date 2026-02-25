#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号写作助手 - 函数式管道模块

将文章生成流程分解为独立的纯函数，每个函数职责单一。
Agent 可以明确调用相关方法。
"""

import os
import re
import asyncio
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any

from .article_types import ArticleContext, PipelineConfig, GenerationResult, ArticleStatus


# ========== 路径和基础配置 ==========

def get_skill_root() -> Path:
    """获取技能包根目录"""
    return Path(__file__).parent.parent


def get_prompts_dir() -> Path:
    """获取提示词目录"""
    return get_skill_root() / "prompts"


# ========== 配置加载函数 ==========

def load_settings() -> Dict[str, Any]:
    """加载配置

    Returns:
        dict: 包含所有配置项的字典
    """
    from .config import Config
    Config.reload()
    return {
        "CHERRY_API_KEY": Config.CHERRY_API_KEY,
        "CHERRY_API_BASE_URL": Config.CHERRY_API_BASE_URL,
        "WRITER_MODEL": Config.WRITER_MODEL,
        "LAYOUT_MODEL": Config.LAYOUT_MODEL,
        "IMAGE_GEN_MODEL": Config.IMAGE_GEN_MODEL,
        "WECHAT_APP_ID": Config.WECHAT_APP_ID,
        "WECHAT_APP_SECRET": Config.WECHAT_APP_SECRET,
    }


def load_prompt_files(filenames: List[str]) -> Dict[str, str]:
    """加载多个提示词文件

    Args:
        filenames: 提示词文件名列表

    Returns:
        Dict[str, str]: 文件名到内容的映射
    """
    prompts_dir = get_prompts_dir()
    result = {}

    for filename in filenames:
        path = prompts_dir / filename
        if not path.exists():
            result[filename] = ""
            continue

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        # 检查文件大小
        if path.stat().st_size < 10:
            result[filename] = ""
            continue

        # 特殊处理账号定位文件：检测是否是模板文件
        if filename == "account_strategy.md":
            template_markers = ["【说明】", "首次使用时", "请让 Agent", "填写示例"]
            has_template_text = any(marker in content for marker in template_markers)
            has_actual_content = any(keyword in content for keyword in ["读者画像", "核心价值", "账号人格"])

            # 如果是模板文件，返回空字符串
            if has_template_text and not has_actual_content:
                result[filename] = ""
                continue

        result[filename] = content

    return result


def load_style_template(style: str = "default") -> str:
    """加载排版风格模板

    Args:
        style: 风格名称

    Returns:
        str: 风格模板内容
    """
    try:
        from .style_config import get_style_file_path
        style_path = get_style_file_path(style)
        if os.path.exists(style_path):
            with open(style_path, "r", encoding="utf-8") as f:
                return f.read()
    except Exception:
        pass

    style_map = {
        "default": "pattern_editor.md",
        "business": "pattern_business.md",
        "minimalist": "pattern_minimalist.md",
        "elegant": "pattern_elegant.md",
        "creative": "pattern_creative.md"
    }
    filename = style_map.get(style, "pattern_editor.md")
    prompts = load_prompt_files([filename])
    return prompts.get(filename, "")


# ========== 验证函数 ==========

def validate_account_strategy(prompts: Dict[str, str]) -> Tuple[bool, str]:
    """验证账号定位是否已设置

    Args:
        prompts: 提示词字典

    Returns:
        Tuple[bool, str]: (是否有效, 错误信息)
    """
    strategy = prompts.get("account_strategy.md", "")

    if not strategy or len(strategy) < 50:
        return False, "账号定位未设置！请先编辑 prompts/account_strategy.md 文件，填写目标读者、核心价值、账号人格等信息。"

    return True, ""


def validate_config(config: Dict[str, Any]) -> Tuple[bool, str]:
    """验证配置是否完整

    Args:
        config: 配置字典

    Returns:
        Tuple[bool, str]: (是否有效, 错误信息)
    """
    required_keys = ["CHERRY_API_KEY", "WRITER_MODEL"]

    for key in required_keys:
        if key not in config or not config.get(key):
            return False, f"缺少配置：{key}"

    return True, ""


# ========== LLM 调用函数 ==========

async def call_llm(
    base_url: str,
    api_key: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int = 4000
) -> str:
    """调用 LLM API

    Args:
        base_url: API 基础 URL
        api_key: API 密钥
        model: 模型名称
        system_prompt: 系统提示词
        user_prompt: 用户提示词
        max_tokens: 最大 token 数

    Returns:
        str: LLM 返回的内容
    """
    import httpx
    async with httpx.AsyncClient(timeout=600.0) as client:
        resp = await client.post(
            f"{base_url}/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                "temperature": 0.7,
                "max_tokens": max_tokens
            }
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"]


# ========== 核心步骤函数 ==========

async def write_article_content(
    topic: str,
    strategy: str,
    config: Dict[str, Any],
    prompts: Dict[str, str],
    existing_content: Optional[str] = None,
    quiet: bool = True
) -> GenerationResult:
    """AI 写作 - 生成文章内容

    Args:
        topic: 文章主题
        strategy: 账号定位
        config: 配置字典
        prompts: 提示词字典
        existing_content: 外部传入的文章内容（可选）
        quiet: 安静模式

    Returns:
        GenerationResult: 包含文章内容的生成结果
    """
    if existing_content:
        if not quiet:
            print("[1/4] 使用外部传入的文章内容...")
        return GenerationResult(
            success=True,
            message="文章内容已加载",
            data=existing_content
        )

    writer_prompt = prompts.get("writer_agent.md", "")

    system = f"""{writer_prompt}

【最高优先级 - 账号定位必须严格遵守】
{strategy}

【本次写作主题】：{topic}

你必须 100% 围绕主题「{topic}」写作，禁止偏离。字数 1500 字以上。
"""
    user = f"主题：{topic}\n\n请直接输出正文，不要有任何开场白。"

    if not quiet:
        print("[1/4] 正在写作...")

    try:
        article = await call_llm(
            config.get("CHERRY_API_BASE_URL", "https://open.cherryin.ai/v1"),
            config["CHERRY_API_KEY"],
            config["WRITER_MODEL"],
            system,
            user,
            max_tokens=8000
        )

        if not quiet:
            print(f"   完成！文章长度：{len(article)} 字")

        return GenerationResult(
            success=True,
            message="写作完成",
            data=article
        )
    except Exception as e:
        return GenerationResult(
            success=False,
            message=f"写作失败：{str(e)}",
            error=str(e)
        )


async def generate_article_summary(
    article_content: str,
    topic: str,
    config: Dict[str, Any],
    prompts: Dict[str, str],
    quiet: bool = True
) -> GenerationResult:
    """生成摘要

    Args:
        article_content: 文章内容
        topic: 文章主题
        config: 配置字典
        prompts: 提示词字典
        quiet: 安静模式

    Returns:
        GenerationResult: 包含摘要的生成结果
    """
    if not quiet:
        print("[2/4] 生成摘要...")

    summary_system = prompts.get("summary_agent.md", "")

    if not article_content or len(article_content) < 100:
        digest = f"深度解析：{topic}"
        return GenerationResult(
            success=True,
            message="文章内容过短，使用默认摘要",
            data=digest
        )

    # 清理文章内容中的图片占位符
    pure_content = re.sub(r'\[IMAGE_PLACEHOLDER_\d+\]', '', article_content)
    digest_prompt = f"请根据以下文章正文，生成 50-100 字的微信推送摘要。\n\n【文章标题】：{topic}\n【文章内容】：\n{pure_content}"

    try:
        digest = await call_llm(
            config.get("CHERRY_API_BASE_URL", "https://open.cherryin.ai/v1"),
            config["CHERRY_API_KEY"],
            config.get("LAYOUT_MODEL", "google/gemini-3-flash-preview"),
            summary_system if summary_system else "你是一个专业的微信编辑，擅长从长文中提取核心要点，生成 50-100 字的推送摘要。",
            digest_prompt,
            max_tokens=500
        )

        # 清理摘要格式
        digest = re.sub(r'[#*`>]|\[IMAGE_PLACEHOLDER_\d+\]', '', digest)
        digest = re.sub(r'\s+', ' ', digest).strip()
        if len(digest) > 120:
            digest = digest[:117] + "..."

        return GenerationResult(
            success=True,
            message="摘要生成完成",
            data=digest
        )
    except Exception as e:
        return GenerationResult(
            success=False,
            message=f"摘要生成失败：{str(e)}",
            data=f"深度解析：{topic}",
            error=str(e)
        )


async def generate_all_images(
    topic: str,
    config: Dict[str, Any],
    quiet: bool = True
) -> GenerationResult:
    """生成所有配图（封面 + 插图）

    Args:
        topic: 文章主题
        config: 配置字典
        quiet: 安静模式

    Returns:
        GenerationResult: 包含所有图片信息的结果
    """
    try:
        from .article_orchestrator import ArticleOrchestrator
        orchestrator = ArticleOrchestrator()

        cover_prompt = f"Cinematic wide shot, {topic}, photorealistic, dramatic lighting, 2.35:1, moody atmosphere, no text, --ar 2.35:1"
        illustration_prompts = [
            f"Cinematic scene, {topic}, photorealistic, dramatic light, 4:3, no text, --ar 4:3",
            f"Cinematic scene, business context, photorealistic, moody, 4:3, no text, --ar 4:3",
            f"Cinematic scene, future opportunity, photorealistic, hopeful, 4:3, no text, --ar 4:3"
        ]

        thumb_media_id, cdn_urls = await orchestrator.generate_and_upload_all_images(
            cover_prompt=cover_prompt,
            illustration_prompts=illustration_prompts
        )

        return GenerationResult(
            success=True,
            message="图片生成完成",
            data={
                "thumb_media_id": thumb_media_id,
                "cdn_urls": cdn_urls
            }
        )
    except Exception as e:
        return GenerationResult(
            success=False,
            message=f"图片生成失败：{str(e)}",
            data={
                "thumb_media_id": None,
                "cdn_urls": []
            },
            error=str(e)
        )


async def apply_html_layout(
    article_content: str,
    topic: str,
    style: str,
    config: Dict[str, Any],
    prompts: Dict[str, str],
    quiet: bool = True
) -> GenerationResult:
    """HTML 排版

    Args:
        article_content: 文章 Markdown 内容
        topic: 文章主题
        style: 排版风格
        config: 配置字典
        prompts: 提示词字典
        quiet: 安静模式

    Returns:
        GenerationResult: 包含 HTML 内容的结果
    """
    if not quiet:
        print("[4/4] HTML 排版...")

    layout_prompt = load_style_template(style)
    content_with_images = article_content

    layout_user = f"""请将以下 Markdown 文章转换为微信公众号 HTML 格式。

【关键要求】
1. 金句（> 引用格式）：必须添加装饰框
2. 段落：行高适中，字间距舒适
3. 图片：圆角阴影，居中显示
4. 禁止图片放在文章开头
5. 直接输出 HTML 代码块

文章内容：
{content_with_images}"""

    try:
        html_content = await call_llm(
            config.get("CHERRY_API_BASE_URL", "https://open.cherryin.ai/v1"),
            config["CHERRY_API_KEY"],
            config.get("LAYOUT_MODEL", "google/gemini-3-flash-preview"),
            layout_prompt,
            layout_user,
            max_tokens=8000
        )

        # 提取 HTML 内容
        if "```html" in html_content:
            html_content = html_content.split("```html")[1].split("```")[0].strip()

        # 移除标题
        html_content = re.sub(r'<h1[^>]*>.*?</h1>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        html_content = re.sub(r'<h2[^>]*>.*?</h2>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
        html_content = re.sub(r'<blockquote[^>]*>\s*</blockquote>', '', html_content, flags=re.IGNORECASE)

        return GenerationResult(
            success=True,
            message="排版完成",
            data=html_content
        )
    except Exception as e:
        return GenerationResult(
            success=False,
            message=f"排版失败：{str(e)}",
            data=f"<h1>{topic}</h1><p>{article_content}</p>",
            error=str(e)
        )


def save_article_to_local(
    topic: str,
    html_content: str,
    image_urls: List[str],
    quiet: bool = True
) -> GenerationResult:
    """保存文章到本地

    Args:
        topic: 文章主题
        html_content: HTML 内容
        image_urls: 图片 URLs
        quiet: 安静模式

    Returns:
        GenerationResult: 包含保存路径的结果
    """
    import shutil
    import httpx
    from urllib.parse import urlparse

    skill_root = get_skill_root()
    resources_dir = skill_root / "resources"
    resources_dir.mkdir(exist_ok=True)

    safe_topic = re.sub(r'[<>:"/\\|?*]', '_', topic)[:50]
    article_dir = resources_dir / safe_topic
    article_dir.mkdir(exist_ok=True)

    # 保存 HTML
    html_path = article_dir / "article.html"
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    if not quiet:
        print(f"   已保存文章：article.html")

    # 保存图片
    if image_urls:
        images_dir = article_dir / "images"
        images_dir.mkdir(exist_ok=True)

        try:
            with httpx.Client(timeout=30.0) as client:
                for idx, url in enumerate(image_urls):
                    try:
                        resp = client.get(url)
                        if resp.status_code == 200:
                            parsed = urlparse(url)
                            ext = os.path.splitext(parsed.path)[1].lstrip('.')[:4] or 'png'
                            img_path = images_dir / f"image_{idx}.{ext}"
                            with open(img_path, 'wb') as img_f:
                                img_f.write(resp.content)
                            if not quiet:
                                print(f"   已保存图片：images/image_{idx}.{ext}")
                    except Exception as e:
                        if not quiet:
                            print(f"   [WARN] 保存图片 {idx} 失败：{e}")
        except Exception as e:
            if not quiet:
                print(f"   [WARN] 下载图片失败：{e}")

    # 保存元信息
    meta_path = article_dir / "meta.txt"
    with open(meta_path, "w", encoding="utf-8") as f:
        f.write(f"主题：{topic}\n")
        from datetime import datetime
        f.write(f"生成时间：{datetime.now()}\n")
        f.write(f"图片数量：{len(image_urls) if image_urls else 0}\n")

    return GenerationResult(
        success=True,
        message=f"文章已保存到：{article_dir}",
        data=str(article_dir)
    )


async def publish_to_wechat_draft(
    title: str,
    content: str,
    digest: str,
    thumb_media_id: Optional[str] = None,
    quiet: bool = True
) -> GenerationResult:
    """发布微信草稿

    Args:
        title: 文章标题
        content: HTML 内容
        digest: 摘要
        thumb_media_id: 封面图 media_id
        quiet: 安静模式

    Returns:
        GenerationResult: 包含草稿 ID 的结果
    """
    try:
        from .wechat_publisher import WeChatPublisher
        publisher = WeChatPublisher()

        draft_id = await publisher.create_draft(
            title=title,
            content=content,
            digest=digest,
            thumb_media_id=thumb_media_id
        )

        return GenerationResult(
            success=True,
            message=f"发布成功，草稿 ID: {draft_id}",
            data=draft_id
        )
    except Exception as e:
        return GenerationResult(
            success=False,
            message=f"发布失败：{str(e)}",
            error=str(e)
        )


# ========== 完整管道 ==========

async def run_article_pipeline(
    topic: str,
    style: str = "default",
    no_publish: bool = False,
    content: Optional[str] = None,
    quiet: bool = True
) -> Dict[str, Any]:
    """运行完整的文章生成管道

    Args:
        topic: 文章主题
        style: 排版风格
        no_publish: 是否跳过发布
        content: 外部传入的文章内容
        quiet: 安静模式

    Returns:
        Dict[str, Any]: 包含所有生成结果的字典
    """
    if not quiet:
        print(f"\n开始生成文章：{topic}")
        print("-" * 50)

    # 加载配置
    config = load_settings()

    # 验证配置
    is_valid, error_msg = validate_config(config)
    if not is_valid:
        return {
            "success": False,
            "message": error_msg,
            "error": error_msg
        }

    # 加载提示词
    prompts = load_prompt_files([
        "writer_agent.md",
        "account_strategy.md",
        "summary_agent.md"
    ])

    # 验证账号定位
    is_valid, error_msg = validate_account_strategy(prompts)
    if not is_valid:
        return {
            "success": False,
            "message": error_msg,
            "error": error_msg
        }

    # 步骤 1: 写作
    write_result = await write_article_content(
        topic=topic,
        strategy=prompts.get("account_strategy.md", ""),
        config=config,
        prompts=prompts,
        existing_content=content,
        quiet=quiet
    )

    if not write_result.success:
        return {
            "success": False,
            "message": write_result.message,
            "error": write_result.error
        }

    article_content = write_result.data

    # 步骤 2: 生成摘要
    summary_result = await generate_article_summary(
        article_content=article_content,
        topic=topic,
        config=config,
        prompts=prompts,
        quiet=quiet
    )

    digest = summary_result.data if summary_result.success else f"深度解析：{topic}"

    # 保存摘要到调试文件
    skill_root = get_skill_root()
    debug_digest_path = skill_root / "debug_digest.txt"
    with open(debug_digest_path, "w", encoding="utf-8") as f:
        f.write(f"主题：{topic}\n摘要：{digest}")

    # 步骤 3: 生成配图
    image_result = await generate_all_images(
        topic=topic,
        config=config,
        quiet=quiet
    )

    thumb_media_id = None
    cdn_urls = []

    if image_result.success:
        thumb_media_id = image_result.data.get("thumb_media_id")
        cdn_urls = image_result.data.get("cdn_urls", [])

    # 将图片 URL 插入文章
    for i, url in enumerate(cdn_urls):
        article_content = article_content.replace(f"[IMAGE_PLACEHOLDER_{i}]", url)

    # 步骤 4: HTML 排版
    layout_result = await apply_html_layout(
        article_content=article_content,
        topic=topic,
        style=style,
        config=config,
        prompts=prompts,
        quiet=quiet
    )

    html_content = layout_result.data if layout_result.success else f"<h1>{topic}</h1><p>{article_content}</p>"

    # 保存到本地
    save_result = save_article_to_local(topic, html_content, cdn_urls, quiet=quiet)
    resource_dir = save_result.data if save_result.success else None

    # 记录风格使用
    try:
        from .style_config import record_style_usage
        record_style_usage(style)
    except Exception:
        pass

    # 发布到微信
    if no_publish:
        if not quiet:
            print("\n[INFO] 已跳过微信发布")

        return {
            "success": True,
            "message": "文章生成完成",
            "data": {
                "topic": topic,
                "content": article_content,
                "html_content": html_content,
                "digest": digest,
                "thumb_media_id": thumb_media_id,
                "image_urls": cdn_urls,
                "style": style,
                "resource_dir": resource_dir,
                "draft_id": None
            }
        }

    # 发布
    publish_result = await publish_to_wechat_draft(
        title=topic,
        content=html_content,
        digest=digest,
        thumb_media_id=thumb_media_id,
        quiet=quiet
    )

    if publish_result.success:
        return {
            "success": True,
            "message": "文章生成并发布完成",
            "data": {
                "topic": topic,
                "content": article_content,
                "html_content": html_content,
                "digest": digest,
                "thumb_media_id": thumb_media_id,
                "image_urls": cdn_urls,
                "style": style,
                "resource_dir": resource_dir,
                "draft_id": publish_result.data
            }
        }
    else:
        return {
            "success": False,
            "message": f"发布失败：{publish_result.message}",
            "error": publish_result.error,
            "data": {
                "topic": topic,
                "content": article_content,
                "html_content": html_content,
                "digest": digest,
                "thumb_media_id": thumb_media_id,
                "image_urls": cdn_urls,
                "style": style,
                "resource_dir": resource_dir,
                "draft_id": None
            }
        }
