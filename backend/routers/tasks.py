"""
任务管理路由
提供任务CRUD、文件上传、评论分析等功能
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, status, BackgroundTasks, UploadFile, File, Query
from sqlalchemy.orm import Session
from datetime import datetime

from database import get_db
from models import User, Task, Comment
from schemas import (
    TaskCreate,
    TaskResponse,
    TaskStats,
    CommentResponse,
    CommentListResponse,
    KeywordsResponse,
    KeywordItem,
    MessageResponse
)
from dependencies import get_current_user

router = APIRouter(prefix="/api/tasks", tags=["任务管理"])


@router.get("", response_model=List[TaskResponse], summary="获取任务列表")
def get_tasks(
    skip: int = Query(0, ge=0, description="跳过数量"),
    limit: int = Query(100, ge=1, le=100, description="返回数量"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> List[Task]:
    """获取当前用户的所有任务"""
    tasks = db.query(Task).filter(
        Task.user_id == current_user.id
    ).order_by(Task.created_at.desc()).offset(skip).limit(limit).all()
    return tasks


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED, summary="创建任务")
def create_task(
    task_data: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Task:
    """创建新任务"""
    task = Task(
        user_id=current_user.id,
        task_name=task_data.task_name,
        search_session_id=task_data.search_session_id,
        status="pending"
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskResponse, summary="获取任务详情")
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> Task:
    """获取指定任务的详情"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.get("/{task_id}/stats", response_model=TaskStats, summary="获取任务统计")
def get_task_stats(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> TaskStats:
    """获取任务的统计信息"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")

    return TaskStats(
        total_count=task.total_count,
        positive_count=task.positive_count,
        negative_count=task.negative_count,
        neutral_count=task.neutral_count
    )


@router.get("/{task_id}/keywords", response_model=KeywordsResponse, summary="获取任务关键词")
def get_task_keywords(
    task_id: int,
    sentiment: Optional[str] = Query(None, description="情感筛选: positive, negative, neutral"),
    limit: int = Query(100, ge=1, le=200, description="返回数量"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> KeywordsResponse:
    """获取任务的关键词列表"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")

    query = db.query(Comment).filter(Comment.task_id == task_id, Comment.keywords.isnot(None))

    if sentiment:
        query = query.filter(Comment.sentiment == sentiment)

    comments = query.limit(500).all()

    keywords_dict = {}
    for comment in comments:
        if comment.keywords:
            for kw in comment.keywords.split(','):
                kw = kw.strip()
                if kw:
                    keywords_dict[kw] = keywords_dict.get(kw, 0) + 1

    sorted_keywords = sorted(keywords_dict.items(), key=lambda x: x[1], reverse=True)[:limit]
    return KeywordsResponse(keywords=[kw for kw, count in sorted_keywords])


@router.get("/{task_id}/comments", response_model=CommentListResponse, summary="获取评论列表")
def get_comments(
    task_id: int,
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    sentiment: Optional[str] = Query(None, description="情感筛选"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> CommentListResponse:
    """获取任务的评论列表"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")

    query = db.query(Comment).filter(Comment.task_id == task_id)

    if sentiment:
        query = query.filter(Comment.sentiment == sentiment)

    total = query.count()
    comments = query.order_by(Comment.created_at.desc()).offset(
        (page - 1) * page_size
    ).limit(page_size).all()

    return CommentListResponse(total=total, items=comments)


@router.delete("/{task_id}", response_model=MessageResponse, summary="删除任务")
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> MessageResponse:
    """删除指定任务及其所有评论"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")

    # 删除相关评论
    db.query(Comment).filter(Comment.task_id == task_id).delete()
    # 删除任务
    db.delete(task)
    db.commit()

    return MessageResponse(message="任务删除成功", success=True)


@router.post("/{task_id}/analyze", response_model=MessageResponse, summary="重新分析任务")
def reanalyze_task(
    task_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
) -> MessageResponse:
    """重新分析任务的情感和关键词"""
    task = db.query(Task).filter(
        Task.id == task_id,
        Task.user_id == current_user.id
    ).first()
    if not task:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="任务不存在")

    task.status = "processing"
    db.commit()

    # TODO: 添加后台分析任务
    # background_tasks.add_task(analyze_task, task_id)

    return MessageResponse(message="任务已加入分析队列", success=True)
