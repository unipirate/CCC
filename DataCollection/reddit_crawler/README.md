# Reddit COVID Data Crawler User Guide

## Quick Start

### Requirements
- Python 3.8 or higher
- Dependencies:
  ```bash
  pip install praw json-dateutils
  ```

### Commands
| Feature            | Command                     | Output File            |
|--------------------|-----------------------------|------------------------|
| Test Environment   | `python test_crawler.py`    | `test_output.json`     |
| Production Mode    | `python prod_crawler.py`    | `reddit_posts_full.json` |

---

## Usage

### Test Environment
```bash
# Navigate to project directory
cd cccGroup13/DataCollection/reddit_crawler

# Run test crawler (default limit: 20 posts)
python test_crawler.py

# View results
jq . test_output.json  # Requires jq
```

### Production Environment
```bash
# Start full data collection (2019-2023)
python prod_crawler.py

# Backup files generated automatically
ls backup.json  # Temporary backup every 500 posts
```

---

## Configuration

### Config File Location
`config.py`

### Key Settings
```python
from datetime import timedelta

class BaseConfig:
    # API credentials (must be updated)
    CLIENT_ID = "your_client_id"
    CLIENT_SECRET = "your_client_secret"

    # Search query (supports Reddit syntax)
    SEARCH_QUERY = "COVID19 OR Pandemic"

    # Time window for fetching (production default)
    TIME_WINDOW = timedelta(days=90)

class ProdConfig(BaseConfig):
    # Delay between requests to avoid bans
    SAFE_INTERVAL = 2.5  # seconds
    # List of subreddits
    SUBREDDITS = ['sydney', 'melbourne']

class TestConfig(BaseConfig):
    # Limit for test runs
    MAX_ITEMS = 20
    DEBUG = True
    TIME_WINDOW = timedelta(days=14)
```

### Common Adjustments

#### 1. Change Time Window
```python
# Production: yearly collection
class ProdConfig(BaseConfig):
    TIME_WINDOW = timedelta(days=365)

# Test: weekly window
class TestConfig(BaseConfig):
    TIME_WINDOW = timedelta(days=7)
```

#### 2. Add Subreddits
```python
class ProdConfig(BaseConfig):
    SUBREDDITS = ['sydney', 'newyork', 'london']
```

#### 3. Update Search Query
```python
class BaseConfig:
    SEARCH_QUERY = "(COVID OR Vaccine) AND (policy OR restriction)"
```

#### 4. Adjust Rate Limits
```python
class ProdConfig(BaseConfig):
    SAFE_INTERVAL = 5.0  # Increase delay to comply with API
    MAX_RETRIES = 10     # Increase retry attempts
```

---

## Data Validation

### Testing Data
```bash
# Check number of records
jq 'length' test_output.json

# Inspect timestamp distribution
jq '.[].time' test_output.json | sort | uniq -c
```

### Production Data
```bash
# Get the most recent timestamp
jq 'max_by(.time)' reddit_posts_full.json

# Filter out deleted posts
jq 'map(select(.content != null))' reddit_posts_full.json
```

---
