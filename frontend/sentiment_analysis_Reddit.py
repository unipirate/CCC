import json
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from tqdm import tqdm
import os

# ========== 配置 ==========
INPUT_FILE = "../data/reddit_posts_full.json"
OUTPUT_FILE = "../data/reddit_sentiment.csv"  # 输出 CSV 保存路径

# ========== 初始化情绪分析器 ==========
analyzer = SentimentIntensityAnalyzer ()


def analyze_sentiment(text):
    """计算情绪得分并分类"""
    score = analyzer.polarity_scores (text)
    compound = score["compound"]
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return compound, label


# ========== 主处理函数 ==========
def main():
    print (f"🔍 正在读取 {INPUT_FILE}...")

    with open (INPUT_FILE, "r", encoding="utf-8") as f:
        data = json.load (f)

    results = []
    for item in tqdm (data, desc="情绪分析中"):
        content = item.get ("content", "")
        time = item.get ("time", "")
        score, label = analyze_sentiment (content)

        results.append ({
            "time": time,
            "content": content,
            "sentiment_score": score,
            "sentiment_label": label
        })

    df = pd.DataFrame (results)
    os.makedirs (os.path.dirname (OUTPUT_FILE), exist_ok=True)
    df.to_csv (OUTPUT_FILE, index=False)
    print (f"✅ 已保存情绪分析结果至: {OUTPUT_FILE}")


if __name__ == "__main__":
    main ()
