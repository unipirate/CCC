# cccGroup13
# Mastodon COVID Data Fetching User Manual

## QuickStart

### Requirements
- Python 3.7+
- Dependencies: 'mastodon.py', 'tqdm', 'datetime'

```bash
pip install mastodon.py tqdm
```

### Basic Command
`python MastodonCollectionTest.py`
output file:
`covid_posts.json`

## Configuration
### 1. Instance Configuration(INSTANCES array)ß
```python
INSTANCES = [
    {
        "name": "instance_display_name",      # Custom instance name
        "api_base_url": "instance_api_url",   # e.g., https://mastodon.social
        "access_token": "your_access_token"   # Valid access token
    }
    # Add more instances...
]
```

### 2. Search Keywords(SEARCH_QUERY)
```python
SEARCH_QUERY = ["covid~", "coronavirus~"]
KEYWORDS = ["covid", "coronavirus"]
# Supports Mastodon advanced search syntax
```

### 3. Runtime Parameters
```python
SAVE_FILE: Output file path(default: covid_posts.json)
BATCH_SIZE: Batch saving size(default: 500)
SAFE_TIME: Save time to request API(default: 1.1, no more than 300times/5mins)
START_DATE: The earliest time that the program search for.
END_DATE: The last day that the program search for.
```

## Data Format
Collected data is saved in JSON format, each entry contains:
```json
{
    "content": "post_content_in_html",
    "time": "ISO_8601_timestamp"
}
```


## File Structure
```bash
.
├── mastodon_covid_collector.py  # Main script
├── covid_posts.json             # Output file (example)
└── README.md                    # Documentation
```
