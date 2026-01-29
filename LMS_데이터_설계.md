# LMS 일정 취합 & 요약 AI용 크롤링 데이터 설계

## 목표
전북대 LMS(ieLMS)에 흩어진 일정/공지/과제 정보를 AI가 요약·우선순위화할 수 있도록 크롤링 데이터 스키마 및 수집 전략을 정의

---

## 1. 크롤링 대상 페이지 (우선순위순)

### 1.1 최우선 - 통합 페이지
| 페이지 | URL 패턴 | 수집 데이터 | 우선순위 |
|--------|----------|------------|---------|
| **마이페이지/대시보드** | `/mypage/group/` | 전체 강의 목록, 최신 공지/과제 요약 | ⭐⭐⭐ |
| **캘린더/일정** | `/calendar/` (있다면) | 전체 과목 일정 통합 뷰 | ⭐⭐⭐ |
| **알림/공지 통합** | `/notices/` (있다면) | 전체 과목 공지사항 | ⭐⭐⭐ |

### 1.2 과목별 페이지
| 페이지 | URL 패턴 | 수집 데이터 | 우선순위 |
|--------|----------|------------|---------|
| **과목 홈** | `/group/{course_id}/` | 과목 개요, 담당 교수, 공지 최신글 | ⭐⭐⭐ |
| **과제(Assignments)** | `/group/{course_id}/board/assignment/` | 과제 목록 + 상세 | ⭐⭐⭐ |
| **시험/퀴즈** | `/group/{course_id}/board/exam/` 또는 `/quiz/` | 시험/퀴즈 일정, 응시 상태 | ⭐⭐⭐ |
| **공지사항** | `/group/{course_id}/board/notice/` | 과목별 공지 | ⭐⭐ |
| **강의 콘텐츠/주차별 학습** | `/group/{course_id}/lecture/` | 수강 진도, 마감일(있으면) | ⭐⭐ |
| **토론/Q&A** | `/group/{course_id}/board/qna/` | 토론 참여 요구사항 | ⭐ |
| **출석** | `/group/{course_id}/attendance/` | 출석 상태, 결석 횟수 | ⭐⭐ |

### 1.3 전북대 LMS 특성 고려
- **실제 URL 구조**: 전북대 LMS는 그룹(group) 기반으로 구성됨
- **동적 로딩**: JavaScript로 콘텐츠가 동적으로 로드되므로 Selenium 필수
- **인증**: 쿠키 기반 세션 유지 필요 + OTP 2단계 인증

---

## 2. 필수 추출 필드 (스키마)

### 2.1 핵심 필드 (모든 항목 공통)
| 필드명 | 타입 | 설명 | 예시 |
|--------|------|------|------|
| `item_id` | string | 고유 식별자 (course_id + item_type + 순번) | `"CS101_assignment_001"` |
| `course_id` | string | 과목 코드/ID | `"CS101"` |
| `course_name` | string | 과목명 | `"자료구조"` |
| `instructor` | string | 담당 교수 (가능하면) | `"홍길동"` |
| `item_type` | enum | 항목 유형 | `"assignment"`, `"quiz"`, `"exam"`, `"notice"`, `"lecture"`, `"attendance"` |
| `title` | string | 제목 | `"중간고사 과제 #1"` |
| `due_at` | datetime | 마감일시 (ISO 8601) | `"2025-02-15T23:59:59+09:00"` |
| `start_at` | datetime | 시작일시 (선택) | `"2025-02-01T00:00:00+09:00"` |
| `status` | enum | 상태 | `"submitted"`, `"pending"`, `"overdue"`, `"completed"`, `"opened"`, `"closed"` |
| `url` | string | 원본 링크 (절대 URL) | `"https://ieilms.jbnu.ac.kr/group/123/board/assignment/456"` |
| `created_at` | datetime | 생성일시 | `"2025-01-28T10:00:00+09:00"` |
| `updated_at` | datetime | 마지막 수정일시 | `"2025-01-28T15:30:00+09:00"` |
| `crawled_at` | datetime | 크롤링 수집 시각 | `"2025-01-28T18:00:00+09:00"` |

### 2.2 item_type별 필수 필드 추가
```python
# assignment (과제)
{
    "submission_status": "submitted" | "pending" | "graded",
    "submission_date": "2025-02-14T23:55:00+09:00",
    "score": 95.0,  # 채점된 경우
    "max_score": 100.0
}

# quiz, exam (퀴즈/시험)
{
    "exam_type": "quiz" | "midterm" | "final",
    "duration_minutes": 60,
    "attempt_status": "not_started" | "in_progress" | "completed",
    "score": 88.0,
    "max_score": 100.0
}

# notice (공지)
{
    "is_read": true,
    "is_important": false,  # 중요 공지 여부
    "author": "홍길동 교수"
}

# lecture (강의 수강)
{
    "week_number": 3,
    "lecture_type": "video" | "document" | "live",
    "progress_rate": 75.0,  # %
    "completion_status": "completed" | "in_progress" | "not_started"
}

# attendance (출석)
{
    "attendance_type": "online" | "offline",
    "attendance_status": "present" | "absent" | "late",
    "total_sessions": 15,
    "attended_sessions": 12
}
```

---

## 3. 선택 필드 (요약/우선순위화 강화)

### 3.1 상세 정보
| 필드명 | 타입 | 설명 | 활용 목적 |
|--------|------|------|----------|
| `description` | string | 과제/공지 본문 (HTML/마크다운) | AI 요약, 키워드 추출 |
| `attachments` | array | 첨부파일 목록 | 파일 다운로드, 자료 확인 |
| `tags` | array | 태그/키워드 | `["필수", "중요", "추가점수"]` |
| `related_links` | array | 관련 링크 | 참고자료, 외부 링크 |

#### attachments 스키마
```json
{
  "attachments": [
    {
      "filename": "assignment1.pdf",
      "filesize": "2.3MB",
      "extension": "pdf",
      "download_url": "https://ieilms.jbnu.ac.kr/download/12345"
    }
  ]
}
```

### 3.2 점수/비중 관련
| 필드명 | 타입 | 설명 |
|--------|------|------|
| `weight` | float | 성적 반영 비중 (%) | 
| `score` | float | 획득 점수 |
| `max_score` | float | 만점 |
| `grading_criteria` | string | 채점 기준 |

### 3.3 제출/응시 방법
| 필드명 | 타입 | 설명 |
|--------|------|------|
| `submission_method` | enum | `"online"`, `"file_upload"`, `"text"`, `"offline"` |
| `submission_format` | string | 파일 형식 제한 (예: `.pdf, .docx`) |
| `allow_late_submission` | boolean | 지각 제출 허용 여부 |
| `late_penalty` | string | 지각 패널티 (예: "일당 10점 감점") |

### 3.4 AI 요약용 키워드
| 필드명 | 타입 | 설명 |
|--------|------|------|
| `keywords_detected` | array | AI가 감지한 키워드: `["필수", "중요", "추가점수", "시험범위"]` |
| `priority_keywords` | array | 우선순위 높은 키워드: `["마감임박", "미제출", "필수과제"]` |

---

## 4. 우선순위 로직용 파생값

### 4.1 긴급도 (Urgency)
```python
def calculate_urgency(due_at: datetime, now: datetime) -> dict:
    """마감까지 남은 시간 기반 긴급도"""
    if not due_at:
        return {"urgency_score": 0, "urgency_level": "none"}
    
    remaining_hours = (due_at - now).total_seconds() / 3600
    
    if remaining_hours < 0:
        return {"urgency_score": 100, "urgency_level": "overdue"}
    elif remaining_hours < 24:
        return {"urgency_score": 90, "urgency_level": "critical"}
    elif remaining_hours < 72:
        return {"urgency_score": 70, "urgency_level": "high"}
    elif remaining_hours < 168:  # 1주
        return {"urgency_score": 40, "urgency_level": "medium"}
    else:
        return {"urgency_score": 10, "urgency_level": "low"}
```

### 4.2 중요도 (Importance)
```python
def calculate_importance(item_type: str, weight: float, keywords: list) -> dict:
    """항목 유형, 배점, 키워드 기반 중요도"""
    base_score = {
        "exam": 100,
        "assignment": 80,
        "quiz": 60,
        "attendance": 50,
        "notice": 30,
        "lecture": 40
    }.get(item_type, 20)
    
    # 배점 가중치
    weight_bonus = min(weight or 0, 30)
    
    # 키워드 가중치
    keyword_bonus = 0
    if "필수" in keywords or "required" in [k.lower() for k in keywords]:
        keyword_bonus += 20
    if "중요" in keywords or "important" in [k.lower() for k in keywords]:
        keyword_bonus += 15
    if "추가점수" in keywords or "extra" in [k.lower() for k in keywords]:
        keyword_bonus += 10
    
    total_score = min(base_score + weight_bonus + keyword_bonus, 100)
    
    return {
        "importance_score": total_score,
        "importance_level": "high" if total_score >= 70 else "medium" if total_score >= 40 else "low"
    }
```

### 4.3 리스크 (Risk)
```python
def calculate_risk(status: str, urgency_score: int, importance_score: int) -> dict:
    """미제출 + 긴급 + 중요 조합 리스크"""
    risk_score = 0
    
    # 미제출/미완료 상태
    if status in ["pending", "not_started"]:
        risk_score += 40
    elif status == "overdue":
        risk_score += 60
    
    # 긴급도 반영
    risk_score += urgency_score * 0.3
    
    # 중요도 반영
    risk_score += importance_score * 0.3
    
    return {
        "risk_score": min(risk_score, 100),
        "risk_level": "critical" if risk_score >= 80 else "high" if risk_score >= 60 else "medium" if risk_score >= 30 else "low"
    }
```

### 4.4 최종 우선순위 점수
```python
def calculate_priority(urgency: dict, importance: dict, risk: dict) -> dict:
    """통합 우선순위 점수"""
    priority_score = (
        urgency["urgency_score"] * 0.4 +
        importance["importance_score"] * 0.3 +
        risk["risk_score"] * 0.3
    )
    
    return {
        "priority_score": round(priority_score, 2),
        "priority_rank": "P0" if priority_score >= 80 else "P1" if priority_score >= 60 else "P2" if priority_score >= 40 else "P3"
    }
```

---

## 5. JSON 스키마 정의

### 5.1 통합 스키마 (TypeScript 형식)
```typescript
interface LMSItem {
  // 필수 필드
  item_id: string;
  course_id: string;
  course_name: string;
  instructor?: string;
  item_type: "assignment" | "quiz" | "exam" | "notice" | "lecture" | "attendance";
  title: string;
  due_at?: string;  // ISO 8601
  start_at?: string;
  status: "submitted" | "pending" | "overdue" | "completed" | "opened" | "closed" | "not_started" | "in_progress";
  url: string;
  created_at?: string;
  updated_at?: string;
  crawled_at: string;
  
  // 선택 필드
  description?: string;
  attachments?: Attachment[];
  tags?: string[];
  weight?: number;
  score?: number;
  max_score?: number;
  submission_method?: "online" | "file_upload" | "text" | "offline";
  keywords_detected?: string[];
  
  // 파생 필드
  urgency?: UrgencyScore;
  importance?: ImportanceScore;
  risk?: RiskScore;
  priority?: PriorityScore;
}

interface Attachment {
  filename: string;
  filesize?: string;
  extension: string;
  download_url: string;
}

interface UrgencyScore {
  urgency_score: number;
  urgency_level: "none" | "low" | "medium" | "high" | "critical" | "overdue";
  remaining_hours?: number;
}

interface ImportanceScore {
  importance_score: number;
  importance_level: "low" | "medium" | "high";
}

interface RiskScore {
  risk_score: number;
  risk_level: "low" | "medium" | "high" | "critical";
}

interface PriorityScore {
  priority_score: number;
  priority_rank: "P0" | "P1" | "P2" | "P3";
}
```

### 5.2 응답 형식 (과목별 그룹핑)
```typescript
interface LMSDataResponse {
  user: {
    username: string;
    semester: string;
  };
  courses: Course[];
  all_items: LMSItem[];
  summary: Summary;
  updated_at: string;
}

interface Course {
  course_id: string;
  course_name: string;
  instructor: string;
  items: LMSItem[];
}

interface Summary {
  total_items: number;
  by_type: {
    assignment: number;
    quiz: number;
    exam: number;
    notice: number;
    lecture: number;
    attendance: number;
  };
  by_status: {
    pending: number;
    completed: number;
    overdue: number;
  };
  high_priority_count: number;
  urgent_items: LMSItem[];
}
```

---

## 6. JSON 샘플 데이터

### 6.1 샘플 1: 과제 (Assignment)
```json
{
  "item_id": "CS101_assignment_003",
  "course_id": "CS101",
  "course_name": "자료구조",
  "instructor": "홍길동",
  "item_type": "assignment",
  "title": "중간고사 대비 과제 #3 - 트리 구조 구현",
  "due_at": "2025-02-15T23:59:59+09:00",
  "start_at": "2025-02-01T00:00:00+09:00",
  "status": "pending",
  "url": "https://ieilms.jbnu.ac.kr/group/12345/board/assignment/678",
  "created_at": "2025-01-28T10:00:00+09:00",
  "updated_at": "2025-01-28T15:30:00+09:00",
  "crawled_at": "2025-01-28T18:00:00+09:00",
  "description": "<p>이진 탐색 트리(BST)를 C++로 구현하고, 삽입/삭제/검색 기능을 테스트하세요.</p><p><strong>필수 요구사항:</strong></p><ul><li>코드 주석 필수</li><li>시간복잡도 분석 포함</li></ul>",
  "attachments": [
    {
      "filename": "assignment3_template.cpp",
      "filesize": "1.2MB",
      "extension": "cpp",
      "download_url": "https://ieilms.jbnu.ac.kr/download/12345"
    }
  ],
  "tags": ["필수", "중간고사 범위", "코딩"],
  "weight": 15.0,
  "max_score": 100.0,
  "submission_method": "file_upload",
  "submission_format": ".cpp, .zip",
  "allow_late_submission": true,
  "late_penalty": "일당 10점 감점",
  "keywords_detected": ["필수", "중간고사", "코딩"],
  "urgency": {
    "urgency_score": 70,
    "urgency_level": "high",
    "remaining_hours": 66.0
  },
  "importance": {
    "importance_score": 95,
    "importance_level": "high"
  },
  "risk": {
    "risk_score": 75,
    "risk_level": "high"
  },
  "priority": {
    "priority_score": 78.5,
    "priority_rank": "P0"
  }
}
```

### 6.2 샘플 2: 공지사항 (Notice)
```json
{
  "item_id": "ENG202_notice_015",
  "course_id": "ENG202",
  "course_name": "영어작문",
  "instructor": "김영희",
  "item_type": "notice",
  "title": "[중요] 기말고사 일정 및 범위 안내",
  "due_at": null,
  "start_at": null,
  "status": "opened",
  "url": "https://ieilms.jbnu.ac.kr/group/23456/board/notice/890",
  "created_at": "2025-01-27T09:00:00+09:00",
  "updated_at": "2025-01-27T09:00:00+09:00",
  "crawled_at": "2025-01-28T18:00:00+09:00",
  "description": "<p><strong>기말고사 일정:</strong> 2025년 2월 20일 (목) 10:00-12:00</p><p><strong>시험 범위:</strong> 9주차~15주차 강의 내용 전체</p><p>시험 방식: 에세이 작성 (영문 500단어 이상)</p>",
  "attachments": [],
  "tags": ["중요", "기말고사"],
  "is_read": false,
  "is_important": true,
  "author": "김영희 교수",
  "keywords_detected": ["중요", "기말고사", "시험"],
  "urgency": {
    "urgency_score": 10,
    "urgency_level": "low",
    "remaining_hours": null
  },
  "importance": {
    "importance_score": 65,
    "importance_level": "medium"
  },
  "risk": {
    "risk_score": 25,
    "risk_level": "low"
  },
  "priority": {
    "priority_score": 31.5,
    "priority_rank": "P2"
  }
}
```

### 6.3 샘플 3: 퀴즈 (Quiz)
```json
{
  "item_id": "MATH301_quiz_007",
  "course_id": "MATH301",
  "course_name": "선형대수학",
  "instructor": "박철수",
  "item_type": "quiz",
  "title": "10주차 온라인 퀴즈 - 고유값과 고유벡터",
  "due_at": "2025-01-30T23:59:59+09:00",
  "start_at": "2025-01-29T00:00:00+09:00",
  "status": "not_started",
  "url": "https://ieilms.jbnu.ac.kr/group/34567/quiz/456",
  "created_at": "2025-01-26T14:00:00+09:00",
  "updated_at": "2025-01-26T14:00:00+09:00",
  "crawled_at": "2025-01-28T18:00:00+09:00",
  "description": "10주차 강의 내용 복습을 위한 객관식 퀴즈입니다. 총 10문제, 제한시간 30분.",
  "exam_type": "quiz",
  "duration_minutes": 30,
  "attempt_status": "not_started",
  "max_score": 10.0,
  "weight": 5.0,
  "submission_method": "online",
  "allow_late_submission": false,
  "keywords_detected": ["퀴즈", "객관식"],
  "urgency": {
    "urgency_score": 90,
    "urgency_level": "critical",
    "remaining_hours": 18.0
  },
  "importance": {
    "importance_score": 65,
    "importance_level": "medium"
  },
  "risk": {
    "risk_score": 82,
    "risk_level": "critical"
  },
  "priority": {
    "priority_score": 80.1,
    "priority_rank": "P0"
  }
}
```

---

## 7. 크롤링 구현 체크리스트

### 7.1 인증 & 세션 관리
- [x] 로그인 기능 (ID/PW)
- [x] OTP 2단계 인증
- [x] 쿠키 기반 세션 유지 (7일)
- [ ] 세션 만료 감지 및 자동 재로그인
- [ ] 병렬 크롤링 시 세션 충돌 방지

### 7.2 동적 콘텐츠 처리
- [x] Selenium 사용 (JavaScript 실행)
- [ ] 페이지 로딩 대기 (explicit wait)
- [ ] AJAX 요청 완료 대기
- [ ] 무한 스크롤 처리 (있는 경우)
- [ ] 페이지네이션 처리

### 7.3 데이터 수집 전략
#### 우선순위별 수집
1. **P0 (즉시)**: 캘린더/대시보드 → 모든 일정 통합
2. **P1 (과목별)**: 과제/시험/퀴즈 목록
3. **P2 (선택)**: 공지사항, 강의 콘텐츠
4. **P3 (부가)**: 토론, Q&A

#### 크롤링 주기
- **실시간 필요**: 과제 마감 임박 시 (매 1시간)
- **일반**: 매일 1-2회 (오전 9시, 오후 6시)
- **저빈도**: 공지사항 (매일 1회)

### 7.4 중복 방지 & 변경 감지
```python
# item_id 기준 중복 체크
def is_duplicate(item_id: str, existing_ids: set) -> bool:
    return item_id in existing_ids

# updated_at 기준 변경 감지
def has_changed(new_item: dict, old_item: dict) -> bool:
    return new_item["updated_at"] > old_item["updated_at"]

# 증분 크롤링 (변경된 항목만)
def incremental_crawl(last_crawl_time: datetime):
    # updated_at >= last_crawl_time인 항목만 수집
    pass
```

### 7.5 에러 처리
- [ ] 네트워크 타임아웃 재시도 (최대 3회)
- [ ] 페이지 로드 실패 시 스킵 + 로그
- [ ] 선택자 변경 감지 (파싱 실패 시 알림)
- [ ] 쿠키 만료 시 자동 재로그인

### 7.6 성능 최적화
- [ ] 병렬 크롤링 (과목별 동시 처리, 최대 5개)
- [ ] 캐싱 (변경되지 않은 데이터는 재사용)
- [ ] headless 모드 (프로덕션)
- [ ] 크롤링 속도 제한 (서버 부하 방지, 요청당 1-2초 대기)

### 7.7 데이터 저장 & 관리
```python
# 저장 형식
{
  "data_version": "1.0",
  "crawled_at": "2025-01-28T18:00:00+09:00",
  "user": {
    "username": "202017448",
    "semester": "2025-2"
  },
  "items": [...],  # LMSItem 배열
  "summary": {...}
}
```

- [ ] JSON 파일로 로컬 저장
- [ ] SQLite/PostgreSQL DB 저장 (선택)
- [ ] 버전 관리 (변경 이력 추적)
- [ ] 자동 백업 (일 단위)

### 7.8 로깅 & 모니터링
```python
# 크롤링 로그
{
  "timestamp": "2025-01-28T18:00:00+09:00",
  "status": "success" | "partial" | "failed",
  "items_collected": 45,
  "errors": [
    {
      "course_id": "CS101",
      "error_type": "timeout",
      "message": "페이지 로드 실패"
    }
  ],
  "duration_seconds": 125.3
}
```

---

## 8. 페이지별 선택자 매핑 (전북대 LMS)

### 8.1 마이페이지 (`/mypage/group/`)
| 데이터 | CSS 선택자 (예상) | 추출 방법 |
|--------|------------------|----------|
| 강의 목록 | `.groupBox`, `#myGroupList` | `div.groupBox > ul > li` |
| 과목명 | `.groupName`, `a.course-link` | `.text.strip()` |
| 교수명 | `.instructor`, `.prof` | `.text.strip()` |
| 과목 링크 | `a[href*="/group/"]` | `.get("href")` |

### 8.2 과제 목록 (`/group/{course_id}/board/assignment/`)
| 데이터 | CSS 선택자 | 추출 방법 |
|--------|-----------|----------|
| 과제 목록 | `table.board_list tbody tr` | 각 `<tr>` 순회 |
| 제목 | `td.title a`, `.subject a` | `.text.strip()` |
| 마감일 | `td.date`, `.dueDate` | 날짜 파싱 |
| 상태 | `td.status`, `.badge` | "제출완료", "미제출" 등 |
| 링크 | `a[href*="/assignment/"]` | `.get("href")` |

### 8.3 공지사항 (`/group/{course_id}/board/notice/`)
| 데이터 | CSS 선택자 | 추출 방법 |
|--------|-----------|----------|
| 공지 목록 | `table.notice_list tbody tr` | 각 `<tr>` 순회 |
| 제목 | `td.title a` | `.text.strip()` |
| 작성자 | `td.author` | `.text.strip()` |
| 작성일 | `td.date` | 날짜 파싱 |
| 중요 표시 | `.important`, `.badge-important` | 존재 여부 확인 |

### 8.4 퀴즈/시험 (`/group/{course_id}/quiz/`)
| 데이터 | CSS 선택자 | 추출 방법 |
|--------|-----------|----------|
| 퀴즈 목록 | `.quiz-list li`, `table.exam_list tr` | 순회 |
| 제목 | `.quiz-title`, `td.title` | `.text.strip()` |
| 시작/종료 시각 | `.quiz-period`, `td.period` | 날짜 범위 파싱 |
| 응시 상태 | `.quiz-status`, `.badge` | "응시 완료", "미응시" |
| 제한 시간 | `.duration` | 분 단위 추출 |

### 8.5 강의 콘텐츠 (`/group/{course_id}/lecture/`)
| 데이터 | CSS 선택자 | 추출 방법 |
|--------|-----------|----------|
| 주차별 목록 | `.week-list li`, `.lecture-list tr` | 순회 |
| 주차 | `.week-number` | 숫자 추출 |
| 진도율 | `.progress-bar`, `.completion-rate` | % 파싱 |
| 수강 여부 | `.status`, `.completed-badge` | 체크 |

---

## 9. 실제 구현 예시 (Python + Selenium)

### 9.1 과제 크롤링 함수
```python
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from datetime import datetime
from typing import List

def crawl_assignments(driver, course_id: str, course_name: str) -> List[dict]:
    """과제 목록 크롤링"""
    url = f"https://ieilms.jbnu.ac.kr/group/{course_id}/board/assignment/"
    driver.get(url)
    
    # 페이지 로딩 대기
    wait = WebDriverWait(driver, 10)
    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "table.board_list")))
    
    assignments = []
    rows = driver.find_elements(By.CSS_SELECTOR, "table.board_list tbody tr")
    
    for idx, row in enumerate(rows):
        try:
            # 기본 정보 추출
            title_elem = row.find_element(By.CSS_SELECTOR, "td.title a")
            title = title_elem.text.strip()
            url = title_elem.get_attribute("href")
            
            due_date_text = row.find_element(By.CSS_SELECTOR, "td.date").text.strip()
            due_at = parse_datetime(due_date_text)  # "2025-02-15 23:59" → ISO 8601
            
            status_elem = row.find_element(By.CSS_SELECTOR, "td.status")
            status = parse_status(status_elem.text.strip())  # "제출완료" → "submitted"
            
            # item_id 생성
            item_id = f"{course_id}_assignment_{idx+1:03d}"
            
            # 우선순위 계산
            now = datetime.now()
            urgency = calculate_urgency(due_at, now)
            importance = calculate_importance("assignment", 15.0, [])
            risk = calculate_risk(status, urgency["urgency_score"], importance["importance_score"])
            priority = calculate_priority(urgency, importance, risk)
            
            assignment = {
                "item_id": item_id,
                "course_id": course_id,
                "course_name": course_name,
                "item_type": "assignment",
                "title": title,
                "due_at": due_at.isoformat() if due_at else None,
                "status": status,
                "url": url,
                "crawled_at": now.isoformat(),
                "urgency": urgency,
                "importance": importance,
                "risk": risk,
                "priority": priority
            }
            
            assignments.append(assignment)
            
        except Exception as e:
            print(f"과제 파싱 실패 (row {idx}): {e}")
            continue
    
    return assignments

def parse_datetime(date_str: str) -> datetime:
    """날짜 문자열 파싱"""
    # "2025-02-15 23:59" → datetime
    # "2025.02.15" → datetime (시간 기본값 23:59)
    # "02/15 23:59" → datetime (현재 연도)
    # 실제 LMS 형식에 맞게 구현
    pass

def parse_status(status_str: str) -> str:
    """상태 문자열 정규화"""
    status_map = {
        "제출완료": "submitted",
        "제출": "submitted",
        "미제출": "pending",
        "지각": "late",
        "채점완료": "graded"
    }
    return status_map.get(status_str, "pending")
```

### 9.2 통합 크롤러
```python
class LMSCrawler:
    def __init__(self, username: str, password: str):
        self.username = username
        self.browser = LMSBrowser()
        # ... (기존 코드)
    
    def crawl_all(self, semester: str = "2025-2") -> dict:
        """전체 데이터 크롤링"""
        # 로그인
        self.login()
        
        # 강의 목록
        courses = self.get_courses()
        
        all_items = []
        
        # 각 과목별 크롤링
        for course in courses:
            course_id = course["id"]
            course_name = course["name"]
            
            # 과제
            assignments = self.crawl_assignments(course_id, course_name)
            all_items.extend(assignments)
            
            # 퀴즈/시험
            quizzes = self.crawl_quizzes(course_id, course_name)
            all_items.extend(quizzes)
            
            # 공지
            notices = self.crawl_notices(course_id, course_name)
            all_items.extend(notices)
        
        # 우선순위 정렬
        all_items.sort(key=lambda x: x["priority"]["priority_score"], reverse=True)
        
        # 요약 생성
        summary = self.generate_summary(all_items)
        
        return {
            "user": {
                "username": self.username,
                "semester": semester
            },
            "courses": courses,
            "items": all_items,
            "summary": summary,
            "crawled_at": datetime.now().isoformat()
        }
    
    def generate_summary(self, items: List[dict]) -> dict:
        """데이터 요약"""
        from collections import Counter
        
        return {
            "total_items": len(items),
            "by_type": dict(Counter(item["item_type"] for item in items)),
            "by_status": dict(Counter(item["status"] for item in items)),
            "high_priority_count": len([i for i in items if i["priority"]["priority_rank"] in ["P0", "P1"]]),
            "urgent_items": [i for i in items if i["urgency"]["urgency_level"] in ["critical", "high"]][:10]
        }
```

---

## 10. 다음 단계 (구현 로드맵)

### Phase 1: 기본 크롤링 (현재)
- [x] 로그인/세션 관리
- [x] 강의 목록 크롤링
- [ ] 과제 목록 크롤링
- [ ] 데이터 JSON 저장

### Phase 2: 전체 항목 수집
- [ ] 퀴즈/시험 크롤링
- [ ] 공지사항 크롤링
- [ ] 강의 콘텐츠 크롤링
- [ ] 첨부파일 정보 수집

### Phase 3: 우선순위 & AI 요약
- [ ] 우선순위 계산 로직 구현
- [ ] 키워드 추출 (자연어 처리)
- [ ] AI 요약 API 연동 (GPT-4 등)
- [ ] 알림 기능 (마감 임박 시)

### Phase 4: 서비스화
- [ ] RESTful API 완성
- [ ] 웹 대시보드 (React/Vue)
- [ ] 모바일 알림 (Push Notification)
- [ ] 자동 크롤링 스케줄러

---

## 참고 자료
- 전북대 LMS: https://ieilms.jbnu.ac.kr
- Selenium 문서: https://www.selenium.dev/documentation/
- BeautifulSoup: https://www.crummy.com/software/BeautifulSoup/
- FastAPI: https://fastapi.tiangolo.com/
