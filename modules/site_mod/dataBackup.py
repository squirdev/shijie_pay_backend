import time
from pymongo import MongoClient
from urllib.parse import quote_plus

REMOTE_URI = 'mongodb://%s:%s@dds-gs55f65cec60e0842646-pub.mongodb.singapore.rds.aliyuncs.com:3717,dds-gs55f65cec60e0841357-pub.mongodb.singapore.rds.aliyuncs.com:3717/proj_pay4?replicaSet=mgset-311610225'
LOCAL_URI = "mongodb://localhost:27017"

REMOTE_DB_NAME = "proj_pay4"
LOCAL_DB_NAME = "proj_pay4"

BATCH_SIZE = 10000
MAX_COPY = 1_000_000    # 超过100W只复制100W条


def copy_indexes(remote_col, local_col):
    """ 同步索引 """
    print("  > 创建索引...")
    idx_list = remote_col.index_information()

    for name, idx in idx_list.items():
        if name == "_id_":
            continue

        keys = idx["key"]
        kwargs = {
            "unique": idx.get("unique", False),
            "sparse": idx.get("sparse", False),
            "expireAfterSeconds": idx.get("expireAfterSeconds"),
        }
        kwargs = {k: v for k, v in kwargs.items() if v is not None}

        try:
            local_col.create_index(keys, name=name, **kwargs)
            print(f"    ✓ 创建索引：{name}")
        except Exception as e:
            print(f"    ✗ 索引创建失败：{name}, 错误：{e}")


def backup_collection(remote_db, local_db, col_name):
    remote_col = remote_db[col_name]
    local_col = local_db[col_name]

    print(f"\n开始备份集合: {col_name}")

    total_docs = remote_col.estimated_document_count()
    print(f"  > 远程集合总条数: {total_docs}")

    # 如果总数 > 100W，只取最新100W条
    limit_docs = min(total_docs, MAX_COPY)

    print(f"  > 本次将复制: {limit_docs} 条")

    # 获取最新100W条的最旧 _id （作为起点）
    if total_docs > MAX_COPY:
        # 倒序取最新100W条
        cursor = remote_col.find().sort("_id", -1).limit(MAX_COPY)
        ids = [d["_id"] for d in cursor]
        min_recent_id = ids[-1]  # 最新100W条中最旧的 _id
        query = {"_id": {"$gte": min_recent_id}}
        print(f"  > 使用 _id >= {min_recent_id} 作为过滤条件")
    else:
        query = {}  # 全部复制

    # 先复制索引
    copy_indexes(remote_col, local_col)

    # 正序复制
    last_id = None
    count = 0
    while True:
        q = query.copy()
        if last_id:
            q["_id"] = {"$gt": last_id}

        batch = list(
            remote_col.find(q).sort("_id", 1).limit(BATCH_SIZE)
        )

        if not batch:
            break

        local_col.insert_many(batch, ordered=False)

        count += len(batch)
        last_id = batch[-1]["_id"]

        print(f"  > 已备份: {count} / {limit_docs}")
        time.sleep(0.02)

    print(f"集合 {col_name} 完成备份，总计备份 {count} 条")


def main():
    username = 'project_pay4'
    password = quote_plus('project_pay4@9889895646556')

    remote_client = MongoClient(
        REMOTE_URI % (username, password),
    )
    local_client = MongoClient(LOCAL_URI)

    remote_db = remote_client[REMOTE_DB_NAME]
    local_db = local_client[LOCAL_DB_NAME]

    print(f"将远程库 `{REMOTE_DB_NAME}` → 本地库 `{LOCAL_DB_NAME}`")

    collections = remote_db.list_collection_names()

    for col in collections:
        backup_collection(remote_db, local_db, col)

    print("\n🎉 指定库备份完成（大表只复制最新100W数据）！")


if __name__ == "__main__":
    main()


