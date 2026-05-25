import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional

from parser.video_parser import VideoParser, VideoInfo
import os

logger = logging.getLogger(__name__)
router = APIRouter()

DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "downloads")
parser = VideoParser(download_dir=DOWNLOAD_DIR)


class ParseRequest(BaseModel):
    url: str


class DownloadRequest(BaseModel):
    url: str
    title: str
    format_id: Optional[str] = None
    audio_only: bool = False


class BatchItem(BaseModel):
    url: str
    title: str = "未命名"
    format_id: Optional[str] = None
    audio_only: bool = False


class BatchDownloadRequest(BaseModel):
    items: List[BatchItem]


@router.post("/parse")
async def parse_video(request: ParseRequest):
    logger.info(f"收到解析请求: {request.url}")
    try:
        info: VideoInfo = await parser.extract_video_info_async(request.url)
        logger.info(f"解析成功: {info.title}")
        return {"success": True, "data": info.to_dict()}
    except Exception as e:
        logger.error(f"解析失败: {e}", exc_info=True)
        raise HTTPException(status_code=400, detail=f"解析失败: {str(e)}")


@router.post("/download")
async def download_video(request: DownloadRequest):
    logger.info(f"收到下载请求: {request.title}")
    try:
        task = await parser.download_video_async(
            url=request.url,
            title=request.title,
            format_id=request.format_id,
            audio_only=request.audio_only,
        )
        if task.status == "error":
            raise HTTPException(status_code=500, detail=task.error)

        filename = os.path.basename(task.file_path)
        task.download_url = f"/downloads/{filename}"
        return {"success": True, "data": task.to_dict()}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"下载失败: {str(e)}")


@router.post("/batch-download")
async def batch_download(request: BatchDownloadRequest):
    logger.info(f"收到批量下载请求: {len(request.items)} 个视频")
    try:
        import asyncio
        loop = asyncio.get_event_loop()
        items = [item.model_dump() for item in request.items]
        tasks = await loop.run_in_executor(None, parser.batch_download, items)

        results = []
        for task in tasks:
            filename = os.path.basename(task.file_path) if task.file_path else ""
            task.download_url = f"/downloads/{filename}" if filename else ""
            results.append(task.to_dict())

        return {"success": True, "data": results}
    except Exception as e:
        logger.error(f"批量下载失败: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"批量下载失败: {str(e)}")


@router.get("/task/{task_id}")
async def get_task_status(task_id: str):
    task = parser.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"success": True, "data": task.to_dict()}


@router.get("/platforms")
async def get_supported_platforms():
    platforms = {
        "douyin": "抖音",
        "bilibili": "B站",
        "youtube": "YouTube",
        "xigua": "西瓜视频",
        "weibo": "微博",
        "kuaishou": "快手",
        "xiaohongshu": "小红书",
        "zhihu": "知乎",
        "instagram": "Instagram",
        "twitter": "Twitter/X",
        "facebook": "Facebook",
    }
    return {"success": True, "data": platforms}
