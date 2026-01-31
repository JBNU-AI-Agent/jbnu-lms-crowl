"""
MongoDB 연결 및 컬렉션 초기화
"""
import os
from datetime import datetime, timezone
from pymongo import MongoClient, ASCENDING
from pymongo.database import Database
from pymongo.collection import Collection

MONGO_URI = os.getenv("MONGO_URI", "")
MONGO_DB_NAME = os.getenv("MONGO_DB", "jbnu_lms")

_client: MongoClient | None = None
db: Database | None = None
items_col: Collection | None = None


def utc_now() -> datetime:
    """현재 UTC 시각 반환 (MongoDB ISODate용)"""
    return datetime.now(timezone.utc)


def init_mongo() -> Collection | None:
    """MongoDB 연결 및 컬렉션 반환. MONGO_URI가 없으면 None 반환."""
    global _client, db, items_col
    if not MONGO_URI:
        return None
    if _client is None:
        _client = MongoClient(MONGO_URI)
        db = _client[MONGO_DB_NAME]
        items_col = db["lms_items"]
    return items_col


def ensure_indexes() -> None:
    """고유 인덱스(dedup_key) 및 조회용 인덱스 생성"""
    col = init_mongo()
    if col is None:
        return
    col.create_index([("dedup_key", ASCENDING)], unique=True, name="uniq_dedup_key")
    col.create_index([("student_id", ASCENDING), ("due_at", ASCENDING)], name="idx_student_due_at")
    col.create_index(
        [("student_id", ASCENDING), ("item_type", ASCENDING), ("due_at", ASCENDING)],
        name="idx_student_type_due",
    )
    col.create_index([("student_id", ASCENDING), ("course_id", ASCENDING)], name="idx_student_course")
