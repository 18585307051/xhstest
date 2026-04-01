"""
文件上传路由
支持CSV和JSON文件上传，自动提取关键词和会话ID并创建任务分析
"""
import os
import csv
import json
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from fastapi import APIRouter, Depends, status, UploadFile, File, BackgroundTasks
from sqlalchemy.orm import Session
from pathlib import Path

from database import get_db
from models import User, Task, Comment, UserSettings
from schemas import UploadResponse, TaskResponse, MessageResponse
from dependencies import get_current_user
from config import settings

router = APIRouter(prefix="/api/upload", tags=["文件上传"])

# 配置日志 - 按天滚动
from logging.handlers import TimedRotatingFileHandler

# 日志文件绝对路径
LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "logs", "upload.log")

# 确保日志目录存在
os.makedirs(os.path.dirname(LOG_FILE), exist_ok=True)

def setup_upload_logger():
    """配置上传日志，按天滚动"""
    logger_instance = logging.getLogger("upload")

    # 强制重置：清除所有handlers
    for handler in logger_instance.handlers[:]:
        handler.close()
        logger_instance.removeHandler(handler)

    logger_instance.setLevel(logging.DEBUG)
    logger_instance.propagate = False
    logger_instance.disabled = False

    # 文件handler - 使用简单的FileHandler确保写入
    file_handler = logging.FileHandler(LOG_FILE, mode='a', encoding='utf-8')
    file_handler.setLevel(logging.INFO)
    file_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    logger_instance.addHandler(file_handler)

    # 控制台handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_handler.setFormatter(logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    ))
    logger_instance.addHandler(console_handler)

    logger_instance.info("[UPLOAD] Logger initialized")
    return logger_instance

logger = setup_upload_logger()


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
    logger.info(f"[文件解析] 开始解析CSV文件: {file_path}")
    comments = []
    source_keyword = None
    search_session_id = None
    row_count = 0

    with open(file_path, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            row_count += 1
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

    logger.info(f"[文件解析] CSV解析完成: 共{row_count}条记录, 提取关键词='{source_keyword}', 会话ID='{search_session_id}'")
    return comments, source_keyword, search_session_id


def parse_json_file(file_path: str) -> tuple:
    """
    解析JSON文件
    返回: (评论列表, 搜索关键词, 搜索会话ID)
    """
    logger.info(f"[文件解析] 开始解析JSON文件: {file_path}")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    comments = []
    source_keyword = None
    search_session_id = None
    row_count = 0

    if isinstance(data, list):
        for row in data:
            row_count += 1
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

    logger.info(f"[文件解析] JSON解析完成: 共{row_count}条记录, 提取关键词='{source_keyword}', 会话ID='{search_session_id}'")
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
    # 后台任务需要重新获取logger，确保handlers已设置
    task_logger = logging.getLogger("upload")
    if not task_logger.handlers:
        task_logger = setup_upload_logger()

    task_logger.info(f"[任务分析] 开始分析任务: task_id={task_id}")

    # 获取任务和用户设置
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        task_logger.error(f"[任务分析] 任务不存在: task_id={task_id}")
        return

    user_settings = db.query(UserSettings).filter(UserSettings.user_id == task.user_id).first()

    # 判断是否启用情感分析
    enable_sentiment = user_settings.enable_sentiment if user_settings else False
    task_logger.info(f"[任务分析] 情感分析开关: {'开启' if enable_sentiment else '关闭'}")

    # 如果启用情感分析，初始化LLM分析器
    analyzer = None
    if enable_sentiment and user_settings and user_settings.llm_api_key:
        try:
            # ���入CommentAnalyzer
            import sys
            sys.path.insert(0, str(Path(__file__).parent.parent.parent))
            from comment_analyzer_v2 import CommentAnalyzer

            # 确定使用的模型
            model = user_settings.llm_model
            if user_settings.llm_model == "custom" and user_settings.custom_model_name:
                model = user_settings.custom_model_name

            analyzer = CommentAnalyzer(
                base_url=user_settings.llm_base_url,
                api_key=user_settings.llm_api_key,
                model=model
            )
            task_logger.info(f"[任务分析] LLM分析器已初始化, 模型: {model}")
        except Exception as e:
            task_logger.error(f"[任务分析] LLM分析器初始化失败: {e}")
            enable_sentiment = False

    import jieba
    jieba.setLogLevel(jieba.logging.INFO)

    # 停用词
    stopwords = {'的', '了', '在', '是', '我', '有', '和', '就', '不', '人', '都', '一', '一个', '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好', '自己', '这'}

    comments = db.query(Comment).filter(Comment.task_id == task_id).all()
    task_logger.info(f"[任务分析] 从数据库加载了 {len(comments)} 条评论")

    positive_count = 0
    negative_count = 0
    neutral_count = 0
    unclassified_count = 0
    keywords_extracted = 0

    for idx, comment in enumerate(comments, 1):
        # 简单关键词提取
        if comment.comment_content:
            words = jieba.cut(comment.comment_content)
            keywords = [w for w in words if len(w) >= 2 and w not in stopwords]
            if keywords:
                comment.keywords = ','.join(keywords[:10])
                keywords_extracted += 1
            else:
                comment.keywords = None

        # 情感分析
        if enable_sentiment and analyzer and comment.comment_content:
            try:
                sentiment_result, _ = analyzer.analyze_sentiment(comment.comment_content)

                # 映射情感结果到数据库格式
                if '好评' in sentiment_result:
                    comment.sentiment = 'positive'
                    positive_count += 1
                elif '差评' in sentiment_result:
                    comment.sentiment = 'negative'
                    negative_count += 1
                elif '中性' in sentiment_result:
                    comment.sentiment = 'neutral'
                    neutral_count += 1
                else:
                    comment.sentiment = None
                    unclassified_count += 1
            except Exception as e:
                task_logger.error(f"[任务分析] 评论 {comment.id} 情感分析失败: {e}")
                comment.sentiment = None
                unclassified_count += 1
        else:
            # 未启用情感分析或分析器不可用，标记为未分类
            comment.sentiment = None
            unclassified_count += 1

        # 每处理100条日志记录一次进度
        if idx % 100 == 0:
            task_logger.info(f"[任务分析] 进度: {idx}/{len(comments)} ({idx*100//len(comments)}%)")

    # 记录100%完成
    task_logger.info(f"[任务分析] 进度: {len(comments)}/{len(comments)} (100%)")
    # 强制刷新日志
    for handler in task_logger.handlers:
        handler.flush()

    # 更新任务统计
    if task:
        task.total_count = len(comments)
        task.positive_count = positive_count
        task.negative_count = negative_count
        task.neutral_count = neutral_count
        task.status = 'completed'
        task_logger.info(f"[任务分析] 任务完成: 总数={len(comments)}, 好评={positive_count}, 差评={negative_count}, 中性={neutral_count}, 未分类={unclassified_count}, 提取关键词={keywords_extracted}")

    db.commit()
    task_logger.info(f"[任务分���] 任务 {task_id} 分析结果已保存到数据库")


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
    logger.info(f"[文件上传] 用户 {current_user.id} ({current_user.username}) 开始上传文件: {file.filename}")

    # 检查文件类型
    if not file.filename.endswith(('.csv', '.json')):
        logger.warning(f"[文件上传] 文件格式不支持: {file.filename}")
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="仅支持CSV和JSON格式文件")

    # 保存文件
    file_extension = os.path.splitext(file.filename)[1]
    safe_filename = f"{current_user.id}_{int(datetime.now().timestamp())}_{file.filename}"
    file_path = settings.upload_dir / safe_filename

    logger.info(f"[文件上传] 保存文件到: {file_path}")
    content = await file.read()
    file_size = len(content)
    logger.info(f"[文件上传] 文件大小: {file_size} bytes ({file_size/1024:.2f} KB)")
    with open(file_path, 'wb') as f:
        f.write(content)
    logger.info(f"[文件上传] 文件已保存")

    # 解析文件
    logger.info(f"[文件解析] 开始解析 {file_extension.upper()} 文件")
    if file_extension == '.csv':
        comments_data, source_keyword, search_session_id = parse_csv_file(str(file_path))
    else:
        comments_data, source_keyword, search_session_id = parse_json_file(str(file_path))

    if not comments_data:
        logger.error(f"[文件解析] 解析失败，没有有效数据")
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail="文件中没有有效的评论数据")

    # 使用提取的关键词作为任务名称，如果没有则用文件名
    task_name = source_keyword or file.filename.replace('.csv', '').replace('.json', '')
    # 使用提取的会话ID，如果没有则生成一个
    session_id = search_session_id or f"session_{current_user.id}_{int(datetime.now().timestamp())}"

    logger.info(f"[任务创建] 任务名称: {task_name}, 会话ID: {session_id}")

    # 检查是否已存在相同会话ID的任务（防止重复上传）
    logger.info(f"[重复检测] 检查是否存在重复任务: user_id={current_user.id}, session_id={session_id}")
    existing_task = db.query(Task).filter(
        Task.user_id == current_user.id,
        Task.search_session_id == session_id
    ).first()
    if existing_task:
        logger.warning(f"[重复检测] 发现已存在的任务: task_id={existing_task.id}, 创建时间={existing_task.created_at}")
        # 删除已保存的文件
        os.remove(file_path)
        from fastapi import HTTPException
        raise HTTPException(
            status_code=409,
            detail=f"已存在相同会话ID的任务: {existing_task.task_name} (创建于 {existing_task.created_at.strftime('%Y-%m-%d %H:%M:%S')})"
        )
    logger.info(f"[重复检测] 未发现重复任务，继续创建")

    # 创建任务
    logger.info(f"[任务创建] 创建任务记录")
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
    logger.info(f"[任务创建] 任务已创建: task_id={task.id}, 总评论数={len(comments_data)}")

    # 创建评论记录
    logger.info(f"[数据入库] 开始批量写入评论数据")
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
    logger.info(f"[数据入库] 已批量写入 {len(comments_data)} 条评论数据到数据库")

    # 后台分析
    if background_tasks:
        logger.info(f"[后台任务] 已将分析任务加入后台队列: task_id={task.id}")
        background_tasks.add_task(analyze_comments, task.id, db)
    else:
        logger.warning(f"[后台任务] 未启用后台任务，将同步执行分析")
        analyze_comments(task.id, db)

    logger.info(f"[文件上传] 上传流程完成，返回任务信息: task_id={task.id}, status={task.status}")
    return task
