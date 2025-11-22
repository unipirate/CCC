## Abstract
This project builds a scalable, cloud-based social media sentiment analysis system, focusing on public discussions about the COVID-19 pandemic on Reddit and Mastodon. The system is deployed on the NeCTAR research cloud platform and combines container orchestration (Kubernetes), serverless computing (Fission), distributed data storage (Elasticsearch), and natural language sentiment analysis (Vader) to achieve real-time and historical insight analysis of user-generated content.

## Team Member
| Name           | UID     | Email                             |
| -------------- | ------- | --------------------------------- |
|  FuQuan Gao   | 1648979 |    fuquan.gao@student.unimelb.edu.au    |
|   Wenda Zhang   | 1556903 |  wendazhang@student.unimelb.edu.au  |
| Lina Zhu | 1171651 | lzhu11@student.unimelb.edu.au |
|  ZiXuan He     |  1700609  |  stevenhe@student.unimelb.edu.au  |
|  Jiankai Rong    | 1589133 | jiankair@student.unimelb.edu.au        |

## YouTube Link
YouTube link: https://youtu.be/BeYWeKP0nok

## File Structure
___CreateCrawler/___<br><br>
     --MastodonCrawler.py<br><br> 
     --RedditCrawler.py<br><br>
     --JobCreatorRole.yaml<br><br>
___DataCollection/___<br><br>
     --MastodonCollectionES.py<br><br>
     --reddit_crawler.py<br><br>
     --prod_crawler.py<br><br>
     --config.py<br><br>
     --utils.py<br><br>
___DockerImage/___<br><br>
     --MastodonCollectionES.py<br><br>
     --reddit_docker_image<br><br>
___mastodon-sentiment/___<br><br>
     --sentiment_analysis_es.py<br><br>
     --mastodon_sentiment_analysis.yaml<br><br>
___reddit-sentiment/___<br><br>
     --sentiment_analysis_Reddit.py<br><br>
     --reddit_sentiment_analysis.yaml<br><br>
___frontend/___<br><br>
     --mastodon_sentiment_analysis.ipynb<br><br>
     --reddit_sentiment_analysis.ipynb<br><br>
     --platform_sentiment_comparison.ipynb<br><br>
     --sentiment_analysis_Reddit.py<br><br>
     --sentiment_analysis_Mastodon.py<br><br>

## CreateCrawler
The CreateCrawler module is used to dynamically create Reddit or Mastodon crawler tasks through the Kubernetes API to achieve on-demand scheduling and distributed crawling.<br>
* MastodonCrawler.py - Use the Kubernetes Python client API to dynamically create a Deployment to run a Mastodon crawler container.
* RedditCrawler.py - Create a one-time Kubernetes Job to run the Reddit data scraping task.
* JobCreatorRole.yaml - Kubernetes Permission Profiles.<br>

Run via Fission. Register MastodonCrawler.py and RedditCrawler.py as Fission functions.<br>

```
fission fn create --name mastodon-fn \
  --env python-env \
  --code MastodonCrawler.py \
  --entrypoint handler
```

## DataCollection
This module is responsible for crawling social media data related to the epidemic from Reddit and Mastodon, and writing it into Elasticsearch after cleaning, as the raw data source for subsequent sentiment analysis and visualization.

## DockerImage
This module is used to package Mastodon and Reddit crawlers as Docker images for deployment to Kubernetes or running through Fission functions.<br>
* MastodonCollectionES.py - Mastodon scraping script
* Dockerfile - Mastodon crawler image build file
* Makefile - Mastodon push Quick Commands
* reddit_docker_image/Dockerfile - Reddit crawler image build files
* reddit_docker_image/Makefile - Reddit image building shortcut script
* reddit_docker_image/prod_crawler.py - Container startup entry
* reddit_docker_image/reddit_crawler.py - Capture logical core

## mastodon&reddit sentiment
This module encapsulates service programs for sentiment analysis of social media data, corresponding to Mastodon and Reddit platforms respectively.<br>
The module is deployed as a Fission cloud function, which reads raw posts from Elasticsearch, uses the VADER tool to perform sentiment scoring, and writes the analysis results to a new index for front-end visualization and API query.<br>
```
fission fn create --name sentiment-analysis-mastodon \
  --env pyenv \
  --image group13/mastodon-sentiment \
  --executortype poolmgr
```

## API
This module builds a set of lightweight RESTful interfaces through Flask, which uniformly encapsulates the query capabilities of raw data and sentiment analysis results in Elasticsearch.

## How To Use
This project deploys and runs all core functions, including data crawling, sentiment analysis, and task scheduling, through the Fission serverless framework. All codes are uploaded to Fission in the form of .zip packages and registered as functions, and combined with Elasticsearch to implement a complete data analysis process.<br><br>
Each functional module needs to be packaged into a zip file separately and include the necessary dependencies.
```
zip -r mastodon.zip MastodonCollectionES.py requirements.txt
zip -r reddit_sentiment.zip sentiment_analysis_Reddit.py requirements.txt
```
Next upload the ZIP package and create the environment and package first.
```
fission env create --name pyenv --image fission/python-env
```
```
fission package create --name mastodon-pkg --env pyenv --sourcearchive mastodon.zip
```
Registering functions and binding to packages.
```
fission fn create --name mastodon-fn \
  --env pyenv \
  --pkg mastodon-pkg \
  --entrypoint MastodonCollectionES.handler
```
Setting triggers (HTTP call method).
```
fission httptrigger create --name mastodon-trigger \
  --function mastodon-fn \
  --url /mastodon-fn \
  --method POST
```
Triggering crawler tasks.
```
fission fn test --name mastodon-fn \
  --method POST \
  --body '{"name": "mastodon-task", "image": "group13/mastodon-crawler", "replicas": 2}'
```
```
fission fn test --name reddit-fn \
  --method POST \
  --body '{"suffix": "week1"}'
```
View function status.
```
fission fn list
fission package list
fission httptrigger list
```
The analysis files sentiment_analysis_es.py and sentiment_analysis_Reddit.py for mastodon and reddit are also deployed in a similar way.
```
zip mastodon_sent.zip sentiment_analysis_es.py requirements.txt
```
```
fission package create --name mastodonsent-pkg \
  --env pyenv \
  --sourcearchive mastodon_sent.zip
```
```
fission fn create --name mastodonsent-fn \
  --env pyenv \
  --pkg mastodonsent-pkg \
  --entrypoint sentiment_analysis_es.main
```
Finally, perform the analysis task.
```
fission fn test --name mastodonsent-fn
```
