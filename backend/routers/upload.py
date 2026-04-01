"""
文件上传路由
支持CSV和JSON文件上传，自动提取关键词和会话ID并创建任务分析
"""
import os
import csv
import json
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from pathlib import Path

from database import get_db
from models import User, Task, Comment
from schemas import UploadResponse, TaskResponse, MessageResponse
from dependencies import get_current_user
from config import settings

router = APIRouter(prefix="/api/upload", tags=["文件上传"])


# 支持的日期时间格式
DATETIME_FORMATS = [
    '%Y-%m-%d %H:%M:%S',
    '%Y-%m-%dT%H:%M:%S',
    '%Y-%m-%d %H:%M:%S.%f',
    '%Y-%m-%dT%H:%M:%S.%f',
    '%Y-%m-%d',
    '%Y/%m/%d %H:%M:%S',
    '%Y/%m/%d',
]


def _safe_datetime(value: Any) -> Optional[datetime]:
    """安全转换为datetime对象"""
    if value is None or value == '':
        return None
    if isinstance(value, datetime):
        return value
    if isinstance(value, str):
        for fmt in DATETIME_FORMATS:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
    return None


def parse_csv_file(file_path: str) -> tuple:
    """
    解析CSV文件
    返回: (评论列表, 搜索关键词, 搜索会话ID)
    """
    comments = []
    source_keyword = None
    search_session_id = None

    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            # 提取搜索关键词和会话ID（从第一条记录获取）
            if source_keyword is None:
                source_keyword = row.get('note_source_keyword') or row.get('source_keyword') or ''
            if search_session_id is None:
                search_session_id = row.get('search_session_id') or ''

            comments.append({
                'note_id': row.get('note_id') or None,
                'note_type': row.get('note_type') or None,
                'note_title': row.get('note_title') or None,
                'note_desc': row.get('note_desc') or None,
                'note_video_url': row.get('note_video_url') or None,
                'note_time': _safe_datetime(row.get('note_time')),
                'note_user_id': row.get('note_user_id') or None,
                'note_nickname': row.get('note_nickname') or None,
                'note_liked_count': _safe_int(row.get('note_liked_count')),
                'note_collected_count': _safe_int(row.get('note_collected_count')),
                'note_comment_count': _safe_int(row.get('note_comment_count')),
                'note_share_count': _safe_int(row.get('note_share_count')),
                'note_ip_location': row.get('note_ip_location') or None,
                'note_image_list': row.get('note_image_list') or None,
                'note_tag_list': row.get('note_tag_list') or None,
                'note_url': row.get('note_url') or None,
                'note_source_keyword': row.get('note_source_keyword') or row.get('source_keyword') or None,
                'search_session_id': row.get('search_session_id') or None,
                'comment_id': row.get('comment_id') or None,
                'comment_create_time': _safe_datetime(row.get('comment_create_time')),
                'comment_ip_location': row.get('comment_ip_location') or None,
                'comment_content': row.get('comment_content') or '',
                'comment_user_id': row.get('comment_user_id') or None,
                'comment_nickname': row.get('comment_nickname') or None,
                'comment_avatar': row.get('comment_avatar') or None,
                'comment_sub_comment_count': _safe_int(row.get('comment_sub_comment_count')),
                'comment_pictures': row.get('comment_pictures') or None,
                'comment_parent_comment_id': row.get('comment_parent_comment_id') or None,
                'comment_like_count': _safe_int(row.get('comment_like_count')) or 0,
            })

    return comments, source_keyword, search_session_id


def parse_json_file(file_path: str) -> tuple:
    """
    解析JSON文件
    返回: (评论列表, 搜索关键词, 搜索会话ID)
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    comments = []
    source_keyword = None
    search_session_id = None

    if isinstance(data, list):
        for row in data:
            # 提取搜索关键词和会话ID
            if source_keyword is None:
                source_keyword = row.get('note_source_keyword') or ''
            if search_session_id is None:
                search_session_id = row.get('search_session_id') or ''

            comments.append({
                'note_id': row.get('note_id') or None,
                'note_type': row.get('note_type') or None,
                'note_title': row.get('note_title') or None,
                'note_desc': row.get('note_desc') or None,
                'note_video_url': row.get('note_video_url') or None,
                'note_time': _safe_datetime(row.get('note_time')),
                'note_user_id': row.get('note_user_id') or None,
                'note_nickname': row.get('note_nickname') or None,
                'note_liked_count': _safe_int(row.get('note_liked_count')),
                'note_collected_count': _safe_int(row.get('note_collected_count')),
                'note_comment_count': _safe_int(row.get('note_comment_count')),
                'note_share_count': _safe_int(row.get('note_share_count')),
                'note_ip_location': row.get('note_ip_location') or None,
                'note_image_list': row.get('note_image_list') or None,
                'note_tag_list': row.get('note_tag_list') or None,
                'note_url': row.get('note_url') or None,
                'note_source_keyword': row.get('note_source_keyword') or None,
                'search_session_id': row.get('search_session_id') or None,
                'comment_id': row.get('comment_id') or None,
                'comment_create_time': _safe_datetime(row.get('comment_create_time')),
                'comment_ip_location': row.get('comment_ip_location') or None,
                'comment_content': row.get('comment_content') or '',
                'comment_user_id': row.get('comment_user_id') or None,
                'comment_nickname': row.get('comment_nickname') or None,
                'comment_avatar': row.get('comment_avatar') or None,
                'comment_sub_comment_count': _safe_int(row.get('comment_sub_comment_count')),
                'comment_pictures': row.get('comment_pictures') or None,
                'comment_parent_comment_id': row.get('comment_parent_comment_id') or None,
                'comment_like_count': _safe_int(row.get('comment_like_count')) or 0,
            })

    return comments, source_keyword, search_session_id


def _safe_int(value: Any) -> Optional[int]:
    """安全转换为整数"""
    if value is None or value == '':
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def analyze_comments(task_id: int, db: Session):
    """分析评论（后台任务）"""
    import jieba
    jieba.setLogLevel(jieba.logging.INFO)

    # 停用词
    stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}

    comments = db.query(Comment).filter(Comment.task_id == task_id).all()

    positive_count = 0
    negative_count = 0
    neutral_count = 0

    for comment in comments:
        # 简单关键词提取
        if comment.comment_content:
            words = jieba.cut(comment.comment_content)
            keywords = [w for w in words if len(w) >= 2 and w not in stopwords]
            comment.keywords = ','.join(keywords[:10]) if keywords else None

        # 简单情感分析（基于关键词）
        positive_words = {'好', '棒', '喜欢', '爱', '推荐', '值得', '满意', '不错', '优秀', '赞'}
        negative_words = {'差', '不好', '失望', '不推荐', '后悔', '差劲', '糟糕', '垃圾', '坑', '骗'}

        if comment.comment_content:
            content = comment.comment_content
            pos_score = sum(1 for w in positive_words if w in content)
            neg_score = sum(1 for w in negative_words if w in content)

            if pos_score > neg_score:
                comment.sentiment = 'positive'
                positive_count += 1
            elif neg_score > pos_score:
                comment.sentiment = 'negative'
                negative_count += 1
            else:
                comment.sentiment = 'neutral'
                neutral_count += 1

    # 更新任务统计
    task = db.query(Task).filter(Task.id == task_id).first()
    if task:
        task.total_count = len(comments)
        task.positive_count = positive_count
        task.negative_count = negative_count
        task.neutral_count = neutral_count
        task.status = 'completed'

    db.commit()


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED, summary="上传文件创建任务")
async def upload_file(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    上传CSV或JSON文件创建任务

    自动从文件中提取：
    - note_source_keyword: 作为任务名称
    - search_session_id: 作为搜索会话ID

    支持的字段：
    - 笔记字段: note_id, note_title, note_desc, note_type, note_liked_count 等
    - 评论字段: comment_id, comment_content, comment_nickname, comment_like_count 等
    """
    # 检查文件类型
    if not file.filename.endswith(('.csv', '.json')):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="仅支持CSV和JSON格式文件")

    # 保存文件
    file_extension = os.path.splitext(file.filename)[1]
    safe_filename = f"{current_user.id}_{int(1000000)}_{file.filename}"
    file_path = settings.upload_dir / safe_filename

    content = await file.read()
    with open(file_path, 'wb') as f:
        f.write(content)

    # 解析文件
    if file_extension == '.csv':
        comments_data, source_keyword, search_session_id = parse_csv_file(str(file_path))
    else:
        comments_data, source_keyword, search_session_id = parse_json_file(str(file_path))

    if not comments_data:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="文件中没有有效的评论数据")

    # 使用提取的关键词作为任务名称，如果没有则用文件名
    task_name = source_keyword or file.filename.replace('.csv', '').replace('.json', '')
    # 使用提取的会话ID，如果没有则生成一个
    session_id = search_session_id or f"session_{current_user.id}_{int(1000000)}"

    # 检查是否已存在相同会话ID的任务（防止重复上传）
    print(f"[DEBUG] Checking duplicate: user_id={current_user.id}, session_id={session_id}")
    existing_task = db.query(Task).filter(
        Task.user_id == current_user.id,
        Task.search_session_id == session_id
    ).first()
    print(f"[DEBUG] Existing task found: {existing_task}")
    if existing_task:
        # 删除已保存的文件
        os.remove(file_path)
        from fastapi import HTTPException
        raise HTTPException(
            status_code=409,
            detail=f"已存在相同会话ID的任务: {existing_task.task_name} (创建于 {existing_task.created_at.strftime('%Y-%m-%d %H:%M:%S')})"
        )

    # 创建任务
    task = Task(
        user_id=current_user.id,
        task_name=task_name,
        search_session_id=session_id,
        file_name=file.filename,
        file_path=str(file_path),
        status='processing',
        total_count=len(comments_data)
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    # 创建评论记录
    for comment_data in comments_data:
        comment = Comment(
            task_id=task.id,
            note_id=comment_data.get('note_id'),
            note_type=comment_data.get('note_type'),
            note_title=comment_data.get('note_title'),
            note_desc=comment_data.get('note_desc'),
            note_video_url=comment_data.get('note_video_url'),
            note_time=comment_data.get('note_time'),
            note_user_id=comment_data.get('note_user_id'),
            note_nickname=comment_data.get('note_nickname'),
            note_avatar=comment_data.get('note_avatar'),
            note_liked_count=comment_data.get('note_liked_count'),
            note_collected_count=comment_data.get('note_collected_count'),
            note_comment_count=comment_data.get('note_comment_count'),
            note_share_count=comment_data.get('note_share_count'),
            note_ip_location=comment_data.get('note_ip_location'),
            note_image_list=comment_data.get('note_image_list'),
            note_tag_list=comment_data.get('note_tag_list'),
            note_url=comment_data.get('note_url'),
            note_source_keyword=comment_data.get('note_source_keyword'),
            search_session_id=comment_data.get('search_session_id'),
            comment_id=comment_data.get('comment_id'),
            comment_content=comment_data.get('comment_content'),
            comment_create_time=comment_data.get('comment_create_time'),
            comment_ip_location=comment_data.get('comment_ip_location'),
            comment_user_id=comment_data.get('comment_user_id'),
            comment_nickname=comment_data.get('comment_nickname'),
            comment_avatar=comment_data.get('comment_avatar'),
            comment_sub_comment_count=comment_data.get('comment_sub_comment_count'),
            comment_pictures=comment_data.get('comment_pictures'),
            comment_parent_comment_id=comment_data.get('comment_parent_comment_id'),
            comment_like_count=comment_data.get('comment_like_count') or 0
        )
        db.add(comment)

    db.commit()

    # 后台分析
    if background_tasks:
        background_tasks.add_task(analyze_comments, task.id, db)

    return task
