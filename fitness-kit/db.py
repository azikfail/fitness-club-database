import os
import pymysql
def connect(**kw):
    config=dict(host=os.getenv('CLUB_HOST','127.0.0.1'),port=int(os.getenv('CLUB_PORT','3306')),
                user=os.getenv('CLUB_USER','root'),password=os.getenv('CLUB_PASSWORD',''),
                database='fitness',charset='utf8mb4',autocommit=True)
    return pymysql.connect(**(config|kw))
