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
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import argparse
import jieba
import jieba.analyse


def setup_logging(log_dir: str = "logs") -> logging.Logger:
    """配置日志系统，按天滚动"""
    os.makedirs(log_dir, exist_ok=True)

    log_file = os.path.join(log_dir, "comment_analyzer.log")

    logger_obj = logging.getLogger("comment_analyzer")
    logger_obj.setLevel(logging.DEBUG)

    if logger_obj.handlers:
        return logger_obj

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

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)

    logger_obj.addHandler(file_handler)
    logger_obj.addHandler(console_handler)

    return logger_obj


logger = setup_logging()


STOPWORDS = {
    '的', '了', '是', '在', '我', '有', '和', '就', '不', '人', '都', '一', '一个',
    '上', '也', '很', '到', '说', '要', '去', '你', '会', '着', '没有', '看', '好',
    '自己', '那', '有', '个', '里', '为', '什么', '他', '她', '它', '们',
    '这个', '那个', '这些', '那些', '这里', '那里', '怎么', '真的', '可以', '还是',
    '但是', '因为', '所以', '如果', '虽然', '而且', '或者', '然后', '已经', '一下',
    '一点', '比较', '非常', '特别', '真的', '觉得', '感觉', '知道', '一下', '一些',
    '的话', '这种', '那种', '这么', '那么', '多', '少', '大', '小', '高', '低', '混动',
    '电动', '油车', '充电', '电池','最近'
}


class CommentAnalyzer:
    """评论分析器"""

    def __init__(self, base_url: str, api_key: str, model: str = "gemini-3-flash"):
        self.base_url = base_url
        self.api_key = api_key
        self.model = model
        self._init_client()

    @staticmethod
    def _get_comment_preview(comment: str, max_length: int = 50) -> str:
        """获取评论预览字符串"""
        return comment[:max_length] + "..." if len(comment) > max_length else comment

    def _init_client(self) -> None:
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

    def _call_llm(self, prompt: str, temperature: float = 0.3, max_tokens: int = 200) -> Tuple[str, bool]:
        """调用大模型"""
        logger.debug(f"调用大模型, model={self.model}, temperature={temperature}, max_tokens={max_tokens}")

        if not self.use_openai:
            logger.warning("OpenAI客户端未初始化")
            return "", True

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=max_tokens
            )
            result = response.choices[0].message.content.strip()
            logger.debug(f"大模型返回: {result}")
            return result, False
        except Exception as e:
            error_str = str(e)
            if "403" in error_str or "PERMISSION_DENIED" in error_str or "VALIDATION_REQUIRED" in error_str:
                logger.warning(f"API认证失败 (403): {e}")
                return "", True
            logger.error(f"调用大模型出错: {e}")
            return "", False

    @staticmethod
    def _parse_sentiment_result(result: str) -> Tuple[str, float]:
        """解析情感分析结果"""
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
            logger.warning(f"情感分析无法判断,默认为中性 (原始返回: {result})")
            return "中性", 0.5

    def analyze_sentiment(self, comment: str) -> Tuple[str, float]:
        """分析评论情感"""
        comment_preview = self._get_comment_preview(comment)
        logger.debug(f"开始分析情感, 评论内容: {comment_preview}")

        prompt = f"""你是一个评论情感分析专家。请判断以下评论的情感倾向。

评论内容：{comment}

请只返回以下格式之一：
- 好评（明确表示满意、推荐、喜欢的评论）
- 差评（明确表示不满意、不推荐、批评的评论）
- 中性（客观描述、无明显情感倾向、或好坏参半的评论）

不要添加任何其他解释。"""

        result, is_auth_error = self._call_llm(prompt, temperature=0.1, max_tokens=50)

        if is_auth_error and not result:
            logger.warning("情感分析失败: API认证错误(403)")
            return "", 0.0

        if not result:
            logger.warning("情感分析失败: 无返回结果,默认为中性")
            return "中性", 0.5

        return self._parse_sentiment_result(result)

    @staticmethod
    def _is_valid_word(word: str, stopwords: set, existing_words: Optional[list] = None) -> bool:
        """检查单词是否符合过滤条件"""
        existing_words = existing_words or []
        return (
            word not in stopwords and
            word not in existing_words and
            len(word) >= 2 and
            not word.isdigit() and
            word.isalpha() and
            any('\u4e00' <= char <= '\u9fff' for char in word)
        )

    def _extract_tfidf_keywords(self, comment: str, top_k: int) -> list[str]:
        """使用TF-IDF提取关键词"""
        keywords = jieba.analyse.extract_tags(
            comment,
            topK=top_k * 3,
            withWeight=False
        )

        filtered_keywords = []
        for word in keywords:
            word = word.strip()
            if self._is_valid_word(word, STOPWORDS, filtered_keywords):
                filtered_keywords.append(word)
                if len(filtered_keywords) >= top_k:
                    break
        return filtered_keywords

    def _supplement_with_cut_keywords(
        self, comment: str, top_k: int, filtered_keywords: list[str]
    ) -> list[str]:
        """使用jieba.cut补充关键词"""
        if len(filtered_keywords) >= top_k:
            return filtered_keywords

        words = jieba.cut(comment)
        for word in words:
            word = word.strip()
            if self._is_valid_word(word, STOPWORDS, filtered_keywords):
                filtered_keywords.append(word)
                if len(filtered_keywords) >= top_k:
                    break
        return filtered_keywords

    def extract_keywords(self, comment: str, top_k: int = 5) -> str:
        """提取评论关键词（使用jieba分词）"""
        comment_preview = self._get_comment_preview(comment)
        logger.debug(f"开始提取关键词, 评论内容: {comment_preview}, topK={top_k}")

        try:
            filtered_keywords = self._extract_tfidf_keywords(comment, top_k)
            filtered_keywords = self._supplement_with_cut_keywords(comment, top_k, filtered_keywords)

            result = ",".join(filtered_keywords) if filtered_keywords else ""
            logger.debug(f"关键词提取结果: {result}")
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
    def export_to_csv(analyzed_data: List[Dict[str, Any]], output_path: str) -> None:
        """导出分析结果到CSV"""
        if not analyzed_data:
            logger.warning("没有数据可导出")
            return

        try:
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
    def export_to_json(analyzed_data: List[Dict[str, Any]], output_path: str) -> None:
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
    def print_summary(analyzed_data: List[Dict[str, Any]], enable_sentiment: bool = True) -> None:
        """打印分析摘要"""
        if not analyzed_data:
            print("没有分析结果")
            return

        total = len(analyzed_data)
        has_keywords = sum(1 for item in analyzed_data if item.get('keywords'))

        print("\n" + "=" * 50)
        print("分析结果摘要")
        print("=" * 50)
        print(f"总数据数: {total}")

        if enable_sentiment:
            positive = sum(1 for item in analyzed_data if item.get('sentiment') == '好评')
            negative = sum(1 for item in analyzed_data if item.get('sentiment') == '差评')
            neutral = sum(1 for item in analyzed_data if item.get('sentiment') == '中性')
            null_sentiment = sum(1 for item in analyzed_data if item.get('sentiment') == '' or item.get('sentiment') is None)
            print(f"好评数: {positive} ({positive / total * 100:.1f}%)")
            print(f"差评数: {negative} ({negative / total * 100:.1f}%)")
            print(f"中性数: {neutral} ({neutral / total * 100:.1f}%)")
            print(f"未分析(API错误): {null_sentiment} ({null_sentiment / total * 100:.1f}%)")

        print(f"提取到关键词: {has_keywords} ({has_keywords / total * 100:.1f}%)")
        print("=" * 50 + "\n")


class AnalysisOrchestrator:
    """分析编排器 - 协调整个分析流程"""

    def __init__(self, analyzer: CommentAnalyzer):
        self.analyzer = analyzer
        self.success_count = 0
        self.fail_count = 0
        self.skip_count = 0

    @staticmethod
    def _is_empty_comment(comment_content: str) -> bool:
        """检查是否为空评论"""
        return not comment_content or comment_content == 'nan' or comment_content == 'None'

    @staticmethod
    def _resolve_input_file(args_input: Optional[str]) -> Optional[str]:
        """解析输入文件路径"""
        if args_input:
            return args_input

        data_dir = "data"
        if not os.path.exists(data_dir):
            print("错误: data目录不存在")
            return None

        csv_files = [f for f in os.listdir(data_dir) if f.endswith('.csv')]
        json_files = [f for f in os.listdir(data_dir) if f.endswith('.json')]

        if csv_files:
            input_path = os.path.join(data_dir, csv_files[0])
            print(f"使用输入文件: {input_path}")
            return input_path
        elif json_files:
            input_path = os.path.join(data_dir, json_files[0])
            print(f"使用输入文件: {input_path}")
            return input_path
        else:
            print("错误: data目录下没有找到CSV或JSON文件")
            return None

    @staticmethod
    def _resolve_output_path(args_output: Optional[str], input_path: str, output_format: str) -> str:
        """解析输出文件路径"""
        if args_output:
            return args_output

        base_name = os.path.splitext(os.path.basename(input_path))[0]
        return f"output/{base_name}_analyzed.{output_format}"

    @staticmethod
    def _print_config_info(input_path: str, output_path: str, output_format: str,
                          enable_sentiment: bool, model: str) -> None:
        """打印配置信息"""
        print("=" * 50)
        print("用户评论分析系统 - 保留原始字段版本")
        print("=" * 50)
        print(f"输入文件: {input_path}")
        print(f"输出文件: {output_path}")
        print(f"输出格式: {output_format}")
        print(f"情感分析: {'启用' if enable_sentiment else '禁用'}")
        if enable_sentiment:
            print(f"使用模型: {model}")
        print("=" * 50 + "\n")

    def _analyze_single_comment(
        self, original_data: Dict[str, Any], index: int, total: int, enable_sentiment: bool
    ) -> Dict[str, Any]:
        """分析单条评论"""
        result_data = original_data.copy()

        comment_id = result_data.get('comment_id', 'N/A')
        comment_content = str(result_data.get('comment_content', '')).strip()

        logger.info(f"[{index}/{total}] 正在分析评论ID: {comment_id}")
        print(f"[{index}/{total}] 正在分析评论ID: {comment_id}")

        if self._is_empty_comment(comment_content):
            result_data['sentiment'] = '空评论'
            result_data['keywords'] = ''
            self.skip_count += 1
            logger.debug(f"跳过空评论: comment_id={comment_id}")
            print(f"  [-] 跳过（空评论）")
        else:
            try:
                if enable_sentiment:
                    sentiment, _ = self.analyzer.analyze_sentiment(comment_content)
                    result_data['sentiment'] = sentiment
                else:
                    result_data['sentiment'] = ''

                keywords = self.analyzer.extract_keywords(comment_content)
                result_data['keywords'] = keywords

                self.success_count += 1
                if enable_sentiment:
                    sentiment_display = sentiment if sentiment else "未分析(API错误)"
                    print(f"  [OK] 情感: {sentiment_display}, 关键词: {keywords}")
                else:
                    print(f"  [OK] 关键词: {keywords}")
            except Exception as e:
                self.fail_count += 1
                result_data['sentiment'] = '分析失败'
                result_data['keywords'] = ''
                logger.error(f"分析失败: comment_id={comment_id}, error={e}")
                print(f"  [ERROR] 分析失败: {e}")

        return result_data

    def process_comments(
        self, data: List[Dict[str, Any]], enable_sentiment: bool
    ) -> List[Dict[str, Any]]:
        """处理所有评论"""
        analyzed_data = []

        for i, original_data in enumerate(data, 1):
            result_data = self._analyze_single_comment(
                original_data, i, len(data), enable_sentiment
            )
            analyzed_data.append(result_data)

        return analyzed_data

    def print_processing_summary(self, total_count: int) -> None:
        """打印处理完成摘要"""
        logger.info(f"处理完成: 成功 {self.success_count} 条, 失败 {self.fail_count} 条, 跳过 {self.skip_count} 条")
        print(f"\n处理完成: 成功 {self.success_count} 条, 失败 {self.fail_count} 条, 跳过 {self.skip_count} 条")


def main() -> None:
    """主函数"""
    parser = argparse.ArgumentParser(description='用户评论分析系统 - 保留原始字段版本')
    parser.add_argument('--input', '-i', type=str, help='输入文件路径（CSV或JSON）')
    parser.add_argument('--output', '-o', type=str, help='输出文件路径')
    parser.add_argument('--format', '-f', type=str, choices=['csv', 'json'], default='csv',
                        help='输出格式（csv或json）')
    parser.add_argument('--limit', '-l', type=int, help='限制分析的评论数量')
    parser.add_argument('--sentiment', '-s', action='store_true', default=False,
                        help='是否进行情感分析（需要API）')

    args = parser.parse_args()

    BASE_URL = "http://127.0.0.1:8045/v1"
    API_KEY = "sk-3408722146534b93a631e9512decd04d"
    MODEL = "gemini-3-flash"

    orchestrator = AnalysisOrchestrator(None)

    input_path = orchestrator._resolve_input_file(args.input)
    if not input_path:
        return

    output_path = orchestrator._resolve_output_path(args.output, input_path, args.format)
    os.makedirs(os.path.dirname(output_path), exist_ok=True)

    orchestrator._print_config_info(
        input_path, output_path, args.format, args.sentiment, MODEL
    )

    print("正在加载数据...")
    data = DataLoader.load_file(input_path)

    if not data:
        print("错误: 无法加载数据或数据为空")
        return

    if args.limit:
        data = data[:args.limit]
        print(f"限制处理数量为: {args.limit}")

    analyzer = CommentAnalyzer(base_url=BASE_URL, api_key=API_KEY, model=MODEL)
    orchestrator.analyzer = analyzer

    logger.info(f"开始分析 {len(data)} 条数据")
    print(f"\n开始分析 {len(data)} 条数据...\n")

    analyzed_data = orchestrator.process_comments(data, args.sentiment)

    orchestrator.print_processing_summary(len(analyzed_data))
    print(f"输出数据: {len(analyzed_data)} 条（保留所有原始数据）")
    print("正在导出结果...")

    if args.format == 'csv':
        ResultExporter.export_to_csv(analyzed_data, output_path)
    else:
        ResultExporter.export_to_json(analyzed_data, output_path)

    ResultExporter.print_summary(analyzed_data, enable_sentiment=args.sentiment)

    logger.info("分析完成！")
    print("分析完成！")


if __name__ == "__main__":
    main()
