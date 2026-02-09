# -*- coding: utf-8 -*-
import redis
from redis import StrictRedis
from pymongo import MongoClient
from flask_jwt_extended import JWTManager
from urllib.parse import quote_plus


jwt = JWTManager()


# 超时设置（适合大表）
SOCKET_TIMEOUT_MS = 10 * 60 * 1000      # 10 分钟
CONNECT_TIMEOUT_MS = 60 * 1000
SERVER_SELECTION_TIMEOUT_MS = 60 * 1000


class MongoCLS(object):

    MONGODB_CONF_VARS = (
        "MONGODB_DB",
        "MONGODB_URI",
        "MONGODB_HOST",
        "MONGODB_PORT",
        "MONGODB_USERNAME",
        "MONGODB_PASSWORD",
        "MONGODB_CONNECT",
    )

    @classmethod
    def connect_database(cls, config):
        connect = MongoClient(
            connect=True,
        )
        return connect

    def init_app(self, project_config):
        try:
            self.connect = self.connect_database(project_config)
            self.database = getattr(self.connect, project_config.get('MONGODB_DB'))
        except Exception as e:
            raise SystemExit('MondoDB数据库链接失败: %s'%str(e))
        setattr(self, 'project_name', project_config.get('PROJECT_NAME'))
        self.project_name = project_config.get('PROJECT_NAME')
        self.main_domian = project_config.get('MAIN_DOMAIN')


db = MongoCLS()
mc = StrictRedis(host='127.0.0.1', port=6379)
REDIS_URL = 'redis://localhost:6379/0'
mcr = redis.Redis.from_url(REDIS_URL, decode_responses=True)

