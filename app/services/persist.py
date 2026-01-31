"""
크롤링 결과를 MongoDB Cloud에 저장 (upsert by dedup_key)
"""
from app.core.db import init_mongo, utc_now, ensure_indexes
from app.core.db_utils import to_utc, make_dedup_key


def save_crawled_items(student_id: str, courses: list[dict]) -> int:
    """
    크롤링한 강의·항목을 MongoDB에 저장.
    dedup_key 기준 upsert → 중복 없이 최신 데이터 유지.
    반환: 저장(upsert)한 문서 개수.
    """
    items_col = init_mongo()
    if items_col is None:
        print("⚠️ MONGO_URI가 설정되지 않아 DB에 저장하지 않습니다. (.env에 MONGO_URI 추가 후 서버 재시작)")
        return 0

    try:
        ensure_indexes()
    except Exception as e:
        print(f"⚠️ MongoDB 연결/인덱스 실패: {e}")
        print("   → .env의 MONGO_URI, Atlas Network Access(IP 허용), DB 사용자 비밀번호를 확인하세요.")
        return 0

    now = utc_now()
    count = 0

    for course in courses:
        course_id = course.get("id") or course.get("course_id") or ""
        course_name = course.get("name") or course.get("course_name") or ""
        instructor = course.get("professor") or course.get("instructor") or ""
        items = course.get("items", [])
        # API에서 id가 "course_001" 형태일 수 있음 → items의 course_id 사용
        if not course_id and items:
            course_id = items[0].get("course_id", "")

        for item in items:
            dedup_key = make_dedup_key(student_id, course_id, item)

            doc = {
                "dedup_key": dedup_key,
                "student_id": student_id,
                "course_id": course_id,
                "course_name": course_name,
                "instructor": instructor,
                "item_type": item.get("item_type"),
                "title": item.get("title"),
                "url": item.get("url"),
                "start_at": to_utc(item.get("start_at")),
                "due_at": to_utc(item.get("due_at")),
                "created_at": to_utc(item.get("created_at")),
                "fetched_at": now,
            }

            if item.get("item_type") == "report":
                doc["submission_status"] = item.get("submission_status", "unknown")
                doc["progress_status"] = item.get("progress_status")

            if item.get("item_type") == "notice":
                body = item.get("body")
                # 파일명만 있는 값은 본문으로 저장하지 않음
                if body and len(body.strip()) < 80 and body.strip().endswith((".pdf", ".hwp", ".doc", ".docx", ".xlsx", ".zip")):
                    body = None
                doc["body"] = body
                doc["is_important"] = item.get("is_important", False)

            if item.get("item_type") == "quiz":
                doc["exam_type"] = item.get("exam_type")

            try:
                items_col.update_one(
                    {"dedup_key": dedup_key},
                    {"$set": doc},
                    upsert=True,
                )
                count += 1
            except Exception as e:
                print(f"⚠️ MongoDB 저장 오류 (항목 일부 실패): {e}")
                raise

    print(f"✓ MongoDB 저장 완료: {count}개 항목 (student_id={student_id})")
    return count
