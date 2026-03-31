"""
文件上传路由
支持CSV和JSON文件上传，自动创建任务并分析
"""
import os
import csv
import json
from typing import Optional
from fastapi import APIRouter, Depends, status, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session
from pathlib import Path

from database import get_db
from models import User, Task, Comment
from schemas import UploadResponse, MessageResponse
from dependencies import get_current_user
from config import settings

router = APIRouter(prefix="/api/upload", tags=["文件上传"])


def parse_csv_file(file_path: str) -> list:
    """解析CSV文件"""
    comments = []
    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            comments.append({
                'note_id': row.get('note_id') or row.get('Note ID'),
                'note_title': row.get('note_title') or row.get('Note Title'),
                'note_desc': row.get('note_desc') or row.get('Note Desc'),
                'comment_id': row.get('comment_id') or row.get('Comment ID'),
                'comment_content': row.get('comment_content') or row.get('Comment Content'),
                'comment_user_id': row.get('comment_user_id') or row.get('Comment User ID'),
                'comment_nickname': row.get('comment_nickname') or row.get('Comment Nickname'),
                'comment_like_count': int(row.get('comment_like_count') or row.get('Comment Like Count') or 0),
            })
    return comments


def parse_json_file(file_path: str) -> list:
    """解析JSON文件"""
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    comments = []
    if isinstance(data, list):
        for row in data:
            comments.append({
                'note_id': row.get('note_id'),
                'note_title': row.get('note_title'),
                'note_desc': row.get('note_desc'),
                'comment_id': row.get('comment_id'),
                'comment_content': row.get('comment_content'),
                'comment_user_id': row.get('comment_user_id'),
                'comment_nickname': row.get('comment_nickname'),
                'comment_like_count': row.get('comment_like_count', 0),
            })
    return comments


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


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED, summary="上传文件")
async def upload_file(
    file: UploadFile = File(...),
    task_name: str = Form(...),
    search_session_id: str = Form(...),
    background_tasks: BackgroundTasks = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    上传CSV或JSON文件创建任务

    - **file**: CSV或JSON格式的评论数据文件
    - **task_name**: 搜索关键词/任务名称
    - **search_session_id**: 搜索会话ID
    """
    # 检查文件类型
    if not file.filename.endswith(('.csv', '.json')):
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="仅支持CSV和JSON格式文件")

    # 保存文件
    file_extension = os.path.splitext(file.filename)[1]
    safe_filename = f"{current_user.id}_{search_session_id}_{file.filename}"
    file_path = settings.upload_dir / safe_filename

    with open(file_path, 'wb') as f:
        content = await file.read()
        f.write(content)

    # 解析文件
    if file_extension == '.csv':
        comments_data = parse_csv_file(str(file_path))
    else:
        comments_data = parse_json_file(str(file_path))

    if not comments_data:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="文件中没有有效的评论数据")

    # 创建任务
    task = Task(
        user_id=current_user.id,
        task_name=task_name,
        search_session_id=search_session_id,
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
            note_title=comment_data.get('note_title'),
            note_desc=comment_data.get('note_desc'),
            comment_id=comment_data.get('comment_id', ''),
            comment_content=comment_data.get('comment_content', ''),
            comment_user_id=comment_data.get('comment_user_id'),
            comment_nickname=comment_data.get('comment_nickname'),
            comment_like_count=comment_data.get('comment_like_count', 0)
        )
        db.add(comment)

    db.commit()

    # 后台分析
    if background_tasks:
        background_tasks.add_task(analyze_comments, task.id, db)

    return UploadResponse(
        filename=file.filename,
        file_path=str(file_path),
        size=len(content)
    )
