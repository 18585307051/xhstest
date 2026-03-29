"""
用户评论分析系统 - 保留原始字段版本
功能：
1. 读取爬虫数据文件（CSV或JSON格式）
2. 提取评论内容
3. 使用大模型进行情感分析（好评/差评）
4. 使用大模型进行分词，提取关键词
5. 输出结果保留所有原始字段，只新增分析字段
"""

import os
import json
import csv
import logging
from logging.handlers import TimedRotatingFileHandler
from typing import List, Dict, Any, Optional
from datetime import datetime
import argparse
import jieba
import jieba.analyse


def setup_logging(log_dir: str = "logs"):
    """配置日志系统，按天滚动"""
    # 创建日志目录
    os.makedirs(log_dir, exist_ok=True)

    # 日志文件名按日期
    log_file = os.path.join(log_dir, "comment_analyzer.log")

    # 创建 logger
    logger = logging.getLogger("comment_analyzer")
    logger.setLevel(logging.DEBUG)

    # 避免重复添加 handler
    if logger.handlers:
        return logger

    # 文件处理器 - 按天轮换，保留30天
    file_handler = TimedRotatingFileHandler(
        log_file,
        when='midnight',
        interval=1,
        backupCount=30,
        encoding='utf-8'
    )
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)

    # 控制台处理器
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s'
    )
    console_handler.setFormatter(console_formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


# 获取 logger 实例
logger = setup_logging()


# 停用词列表
STOPWORDS = {
    '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
    '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
    '自己', '���', '那', '有', '个', '里', '为', '什么', '他', '她', '它', '们',
    '这个', '那个', '这些', '那些', '这里', '那里', '怎么', '真的', '可以', '还是',
    '但是', '因为', '所以', '如果', '虽然', '而且', '或者', '然后', '已经', '一下',
    '一点', '比较', '非常', '特别', '真的', '觉得', '感觉', '知道', '一下', '一些',
    '的话', '这种', '那种', '这么', '那么', '多', '少', '大', '小', '高', '低', '混动',
    '电动', '油车', '充电', '电池'
}


class CommentAnalyzer:
    """评论分析器"""

    def __init__(self, base_url: str, api_key: str, model: str = "gemini-3-flash"):
        """
        初始化分析器

        Args:
            base_url: API基础URL
            api_key: API密钥
            model: 模型名称
        """
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self._init_client()

    def _init_client(self):
        """延迟导入openai库"""
        try:
            from openai import OpenAI
            self.client = OpenAI(
                base_url=self.base_url,
                api_key=self.api_key
            )
            self.use_openai = True
        except ImportError:
            print("警告: openai库未安装，请运行: pip install openai")
            self.use_openai = False
        except Exception as e:
            print(f"警告: 初始化OpenAI客户端失败: {e}")
            self.use_openai = False

    def _call_llm(self, prompt: str, temperature: float = 0.3, max_tokens: int = 200) -> tuple[str, bool]:
        """
        调用大模型
        Returns:
            (结果内容, 是否为认证错误)
        """
        logger.debug(f"调用大模型, model={self.model}, temperature={temperature}, max_tokens={max_tokens}")

        if not self.use_openai:
            logger.warning("OpenAI客户端未初始化")
            return "", True

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "user", "content": prompt}
                ],
                temperature=temperature,
                max_tokens=max_tokens
            )
            result = response.choices[0].message.content.strip()
            logger.debug(f"大模型返回: {result}")
            return result, False
        except Exception as e:
            error_str = str(e)
            # 检测是否是 403 认证错误
            if "403" in error_str or "PERMISSION_DENIED" in error_str or "VALIDATION_REQUIRED" in error_str:
                logger.warning(f"API认证失败 (403): {e}")
                return "", True
            logger.error(f"调用大模型出错: {e}")
            return "", False

    def analyze_sentiment(self, comment: str) -> tuple[str, float]:
        """
        分析评论情感
        Args:
            comment: 评论内容
        Returns:
            (情感标签, 置信度) - 情感标签为"好评"、"差评"、"中性"或空字符串
        """
        comment_preview = comment[:50] + "..." if len(comment) > 50 else comment
        logger.debug(f"开始分析情感, 评论内容: {comment_preview}")

        prompt = f"""你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论内容：{comment}

请只返回以下格式之一：
- 好评（明确表示满意、推荐、喜欢的评论）
- 差评（明确表示不满意、不推荐、批评的评论）
- 中性（客观描述、无明显情感倾向、或好坏参半的评论）

不要添加任何其他解释。"""

        result, is_auth_error = self._call_llm(prompt, temperature=0.1, max_tokens=50)

        # 如果是认证错误（403），返回空字符串表示 null
        if is_auth_error and not result:
            logger.warning("情感分析失败: API认证错误(403)")
            return "", 0.0

        # 如果没有结果但不是认证错误，返回中性
        if not result:
            logger.warning("情感分析失败: 无返回结果,默认为中性")
            return "中性", 0.5

        # 解析结果
        if "好评" in result or "positive" in result.lower():
            logger.info(f"情感分析结果: 好评 (原始返回: {result})")
            return "好评", 0.8
        elif "差评" in result or "negative" in result.lower():
            logger.info(f"情感分析结果: 差评 (原始返回: {result})")
            return "差评", 0.8
        elif "中性" in result or "neutral" in result.lower():
            logger.info(f"情感分析结果: 中性 (原始返回: {result})")
            return "中性", 0.6
        else:
            # 无法判断则返回中性
            logger.warning(f"情感分析无法判断,默认为中性 (原始返回: {result})")
            return "中性", 0.5

    def extract_keywords(self, comment: str, top_k: int = 5) -> str:
        """
        提取评论关键词（使用jieba分词）

        Args:
            comment: 评论内容
            top_k: 返回前k个关键词

        Returns:
            关键词字符串（逗号分隔）
        """
        comment_preview = comment[:50] + "..." if len(comment) > 50 else comment
        logger.debug(f"开始提取关键词, 评论内容: {comment_preview}, topK={top_k}")

        try:
            # 使用jieba进行分词，同时过滤停用词
            # 使用TF-IDF算法提取关键词
            # 注意: allowPOS参数在某些jieba版本中不支持，这里不使用
            keywords = jieba.analyse.extract_tags(
                comment,
                topK=top_k * 3,  # 提取更多候选词
                withWeight=False
            )

            # 过滤停用词和单字词
            filtered_keywords = []
            for word in keywords:
                word = word.strip()

                # 严格的过滤条件：
                # 1. 不在停用词列表
                # 2. 长度至少为2个字符（必须是词，不能是单字）
                # 3. 不是纯数字
                # 4. 过滤掉包含特殊符号的词（只保留中文、英文、数字）
                # 5. 必须包含至少一个汉字
                if (word not in STOPWORDS and
                    len(word) >= 2 and
                    not word.isdigit() and
                    word.isalpha() and  # 确保是纯字母（包括中文）
                    any('\u4e00' <= char <= '\u9fff' for char in word)):  # 至少包含一个汉字
                    filtered_keywords.append(word)

                # 达到所需数量后停止
                if len(filtered_keywords) >= top_k:
                    break

            # 如果TF-IDF没有提取到足够的词，使用简单的分词补充
            if len(filtered_keywords) < top_k:
                words = jieba.cut(comment)
                for word in words:
                    word = word.strip()

                    # 同样的严格过滤条件
                    if (word not in STOPWORDS and
                        word not in filtered_keywords and
                        len(word) >= 2 and
                        not word.isdigit() and
                        word.isalpha() and
                        any('\u4e00' <= char <= '\u9fff' for char in word)):
                        filtered_keywords.append(word)

                        if len(filtered_keywords) >= top_k:
                            break

            result = ",".join(filtered_keywords) if filtered_keywords else ""
            logger.debug(f"关键词���取结果: {result}")
            return result

        except Exception as e:
            logger.error(f"关键词提取出错: {e}")
            return ""


class DataLoader:
    """数据加载器 - 使用Python标准库"""

    @staticmethod
    def load_csv(file_path: str) -> List[Dict[str, Any]]:
        """加载CSV文件"""
        logger.info(f"开始加载CSV文件: {file_path}")
        try:
            with open(file_path, 'r', encoding='utf-8-sig') as f:
                reader = csv.DictReader(f)
                data = list(reader)
                logger.info(f"成功加载CSV文件，共 {len(data)} 条数据")
                return data
        except Exception as e:
            logger.error(f"加载CSV文件失败: {e}")
            return []

    @staticmethod
    def load_json(file_path: str) -> List[Dict[str, Any]]:
        """加载JSON文件"""
        logger.info(f"开始加载JSON文件: {file_path}")
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                # 如果是字典，检查是否有数据键
                if isinstance(data, dict):
                    if 'data' in data:
                        data = data['data']
                    else:
                        data = [data]
                logger.info(f"成功加载JSON文件，共 {len(data)} 条数据")
                return data
        except Exception as e:
            logger.error(f"加载JSON文件失败: {e}")
            return []

    @staticmethod
    def load_file(file_path: str) -> List[Dict[str, Any]]:
        """根据文件扩展名自动加载数据"""
        if not os.path.exists(file_path):
            logger.error(f"文件不存在: {file_path}")
            return []

        file_ext = os.path.splitext(file_path)[1].lower()

        if file_ext == '.csv':
            return DataLoader.load_csv(file_path)
        elif file_ext == '.json':
            return DataLoader.load_json(file_path)
        else:
            logger.error(f"不支持的文件格式: {file_ext}")
            return []


class ResultExporter:
    """结果导出器 - 保留原始字段并新增分析字段"""

    @staticmethod
    def export_to_csv(analyzed_data: List[Dict[str, Any]], output_path: str):
        """
        导出分析结果到CSV
        保留所有原始字段，新增sentiment和keywords字段
        """
        if not analyzed_data:
            logger.warning("没有数据可导出")
            return

        try:
            # 获取所有字段名（原始字段 + 新增字段）
            fieldnames = list(analyzed_data[0].keys())

            with open(output_path, 'w', encoding='utf-8-sig', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(analyzed_data)

            logger.info(f"分析结果已导出到: {output_path}")
            print(f"分析结果已导出到: {output_path}")
        except Exception as e:
            logger.error(f"导出CSV失败: {e}")
            print(f"导出CSV失败: {e}")

    @staticmethod
    def export_to_json(analyzed_data: List[Dict[str, Any]], output_path: str):
        """导出分析结果到JSON"""
        if not analyzed_data:
            logger.warning("没有数据可导出")
            return

        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(analyzed_data, f, ensure_ascii=False, indent=2)
            logger.info(f"分析结果已导出到: {output_path}")
            print(f"分析结果已导出到: {output_path}")
        except Exception as e:
            logger.error(f"导出JSON失败: {e}")
            print(f"导出JSON失败: {e}")

    @staticmethod
    def print_summary(analyzed_data: List[Dict[str, Any]], enable_sentiment: bool = True):
        """打印分析摘要"""
        if not analyzed_data:
            print("没有分析结果")
            return

        total = len(analyzed_data)
        has_keywords = sum(1 for item in analyzed_data if item.get('keywords'))

        print("\n" + "="*50)
        print("分析结果摘要")
        print("="*50)
        print(f"总数据数: {total}")

        if enable_sentiment:
            positive = sum(1 for item in analyzed_data if item.get('sentiment') == '好评')
            negative = sum(1 for item in analyzed_data if item.get('sentiment') == '差评')
            neutral = sum(1 for item in analyzed_data if item.get('sentiment') == '中性')
            null_sentiment = sum(1 for item in analyzed_data if item.get('sentiment') == '' or item.get('sentiment') is None)
            print(f"好评数: {positive} ({positive/total*100:.1f}%)")
            print(f"差评数: {negative} ({negative/total*100:.1f}%)")
            print(f"中性数: {neutral} ({neutral/total*100:.1f}%)")
            print(f"未分析(API错误): {null_sentiment} ({null_sentiment/total*100:.1f}%)")

        print(f"提取到关键词: {has_keywords} ({has_keywords/total*100:.1f}%)")
        print("="*50 + "\n")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='用户评论分析系统 - 保留原始字段版本')
    parser.add_argument('--input', '-i', type=str, help='输入文件路径（CSV或JSON）')
    parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    parser.add_argument('--format', '-f', type=str, choices=['csv', 'json'], default='csv',
                        help='输出格式（csv或json）')
    parser.add_argument('--limit', '-l', type=int, help='限制分析的评论数量')
    parser.add_argument('--sentiment', '-s', action='store_true', default=False,
                        help='是否进行��感分析（需要API）')

    args = parser.parse_args()

    # 大模型配置
    BASE_URL = "http://127.0.0.1:8045/v1"
    API_KEY = "sk-3408722146534b93a631e9512decd04d"
    MODEL = "gemini-3-flash"

    # 如果没有指定输入文件，使用data目录下的文件
    if not args.input:
        data_dir = "data"
        if not os.path.exists(data_dir):
            print("错误: data目录不存在")
            return

        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
        json_files = [f for f in os.listdir(data_dir) if f.endswith('.json')]

        if csv_files:
            args.input = os.path.join(data_dir, csv_files[0])
            print(f"使用输入文件: {args.input}")
        elif json_files:
            args.input = os.path.join(data_dir, json_files[0])
            print(f"使用输入文件: {args.input}")
        else:
            print("错误: data目录下没有找到CSV或JSON文件")
            return

    # 如果没有指定输出文件，自动生成
    if not args.output:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        ext = args.format
        # 在原文件名后添加 _analyzed
        base_name = os.path.splitext(os.path.basename(args.input))[0]
        args.output = f"output/{base_name}_analyzed.{ext}"

    # 确保输出目录存在
    os.makedirs(os.path.dirname(args.output), exist_ok=True)

    print("="*50)
    print("用户评论分析系统 - 保留原始字段版本")
    print("="*50)
    print(f"输入文件: {args.input}")
    print(f"输出文件: {args.output}")
    print(f"输出格式: {args.format}")
    print(f"情感分析: {'启用' if args.sentiment else '禁用'}")
    if args.sentiment:
        print(f"使用模型: {MODEL}")
    print("="*50 + "\n")

    # 加载数据
    print("正在加载数据...")
    data = DataLoader.load_file(args.input)

    if not data:
        print("错误: 无法加载数据或数据为空")
        return

    # 限制处理数量
    if args.limit:
        data = data[:args.limit]
        print(f"限制处理数量为: {args.limit}")

    # 初始化分析器
    analyzer = CommentAnalyzer(
        base_url=BASE_URL,
        api_key=API_KEY,
        model=MODEL
    )

    # 分析评论（保留原始数据，只新增字段）
    logger.info(f"开始分析 {len(data)} 条数据")
    print(f"\n开始分析 {len(data)} 条数据...\n")
    analyzed_data = []
    success_count = 0
    fail_count = 0
    skip_count = 0

    for i, original_data in enumerate(data, 1):
        # 复制原始数据
        result_data = original_data.copy()

        comment_id = result_data.get('comment_id', 'N/A')
        comment_content = str(result_data.get('comment_content', '')).strip()

        logger.info(f"[{i}/{len(data)}] 正在分析评论ID: {comment_id}")
        print(f"[{i}/{len(data)}] 正在分析评论ID: {comment_id}")

        # 跳过空评论
        if not comment_content or comment_content == 'nan' or comment_content == 'None':
            result_data['sentiment'] = '空评论'
            result_data['keywords'] = ''
            skip_count += 1
            logger.debug(f"跳过空评论: comment_id={comment_id}")
            print(f"  [-] 跳过（空评论）")
        else:
            try:
                # 情感分析（可选）
                if args.sentiment:
                    sentiment, confidence = analyzer.analyze_sentiment(comment_content)
                    result_data['sentiment'] = sentiment
                else:
                    result_data['sentiment'] = ''

                # 关键词提取
                keywords = analyzer.extract_keywords(comment_content)
                result_data['keywords'] = keywords

                success_count += 1
                if args.sentiment:
                    logger.debug(f"分析成功: comment_id={comment_id}, sentiment={sentiment}, keywords={keywords}")
                    sentiment_display = sentiment if sentiment else "未分析(API错误)"
                    print(f"  [OK] 情感: {sentiment_display}, 关键词: {keywords}")
                else:
                    logger.debug(f"分析成功: comment_id={comment_id}, keywords={keywords}")
                    print(f"  [OK] 关键词: {keywords}")
            except Exception as e:
                fail_count += 1
                result_data['sentiment'] = '分析失败'
                result_data['keywords'] = ''
                logger.error(f"分析失败: comment_id={comment_id}, error={e}")
                print(f"  [ERROR] 分析失败: {e}")

        analyzed_data.append(result_data)

    # 导出结果
    logger.info(f"处理完成: 成功 {success_count} 条, 失败 {fail_count} 条, 跳过 {skip_count} 条")
    print(f"\n处理完成: 成功 {success_count} 条, 失败 {fail_count} 条, 跳过 {skip_count} 条")
    print(f"输出数据: {len(analyzed_data)} 条（保留所有原始数据）")
    print("正在导出结果...")

    if args.format == 'csv':
        ResultExporter.export_to_csv(analyzed_data, args.output)
    else:
        ResultExporter.export_to_json(analyzed_data, args.output)

    # 打印摘要
    ResultExporter.print_summary(analyzed_data, enable_sentiment=args.sentiment)

    logger.info("分析完成！")
    print("分析完成！")


if __name__ == "__main__":
    main()
