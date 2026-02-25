#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
公众号写作助手 - 数据类型定义

定义文章写作流程中使用的数据类型，包括状态枚举和上下文容器。
"""

from dataclasses import dataclass, field
from typing import Optional, List
from enum import Enum


class ArticleStatus(Enum):
    """文章状态枚举"""
    DRAFT = "draft"          # 草稿
    WRITING = "writing"       # 写作中
    SUMMARY_DONE = "summary"   # 摘要完成
    IMAGES_DONE = "images"     # 图片生成完成
    LAYOUT_DONE = "layout"     # 排版完成
    PUBLISHED = "published"    # 已发布


@dataclass
class ArticleContext:
    """文章上下文 - 贯穿整个写作流程的状态容器"""

    topic: str                                    # 文章主题
    content: Optional[str] = None                # Markdown 文章内容
    digest: Optional[str] = None                 # 微信摘要
    html_content: Optional[str] = None          # HTML 排版后的内容
    thumb_media_id: Optional[str] = None         # 封面图微信 media_id
    image_urls: List[str] = field(default_factory=list)  # 图片 CDN URLs
    style: str = "default"                       # 排版风格
    status: ArticleStatus = ArticleStatus.DRAFT  # 当前状态
    draft_id: Optional[str] = None               # 微信草稿 ID
    resource_dir: Optional[str] = None           # 本地资源目录

    def update_status(self, new_status: ArticleStatus):
        """更新文章状态"""
        self.status = new_status

    def is_complete(self) -> bool:
        """检查文章是否完成（已发布）"""
        return self.status == ArticleStatus.PUBLISHED

    def to_dict(self) -> dict:
        """转换为字典"""
        return {
            "topic": self.topic,
            "content": self.content,
            "digest": self.digest,
            "html_content": self.html_content,
            "thumb_media_id": self.thumb_media_id,
            "image_urls": self.image_urls,
            "style": self.style,
            "status": self.status.value,
            "draft_id": self.draft_id,
            "resource_dir": self.resource_dir
        }


@dataclass
class PipelineConfig:
    """管道配置 - 传递给管道的配置参数"""

    # API 配置
    cherry_api_key: str = ""
    cherry_api_base_url: str = "https://open.cherryin.ai/v1"
    writer_model: str = ""
    layout_model: str = ""
    image_gen_model: str = ""

    # 微信配置
    wechat_app_id: str = ""
    wechat_app_secret: str = ""

    # 行为配置
    no_publish: bool = False
    style: str = "default"
    quiet: bool = True


@dataclass
class GenerationResult:
    """生成结果 - 各步骤返回的结果封装"""

    success: bool
    message: str
    data: any = None
    error: Optional[str] = None
