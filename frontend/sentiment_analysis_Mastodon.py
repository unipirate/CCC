import json
import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from tqdm import tqdm

INPUT_FILE = "../data/mastodon_posts_full.json"
OUTPUT_FILE = "../data/mastodon_sentiment.csv"

analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(text):
    score = analyzer.polarity_scores(text)
    compound = score['compound']
    if compound >= 0.05:
        label = "positive"
    elif compound <= -0.05:
        label = "negative"
    else:
        label = "neutral"
    return compound, label

def main():
    results = []

    with open(INPUT_FILE, 'r', encoding='utf-8') as f:
        for line in tqdm(f, desc="Analyzing sentiment"):
            data = json.loads(line.strip())
            content = data.get("content", "")
            timestamp = data.get("time", "")
            compound, label = analyze_sentiment(content)

            results.append({
                "time": timestamp,
                "content": content,
                "sentiment_score": compound,
                "sentiment_label": label
            })

    df = pd.DataFrame(results)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"✅ Sentiment results saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    main()
