# 전북대 LMS 크롤링 API 서버

전북대학교 스마트학습관리시스템(ieLMS)을 Playwright 기반으로 크롤링하는 FastAPI 서버입니다.

## 주요 기능

✅ **Selenium 기반** - 안정적인 브라우저 자동화 (Python 3.14 호환)  
✅ **Google OTP 지원** - 2단계 인증 처리  
✅ **쿠키 세션 관리** - 로그인 상태 7일간 유지  
✅ **FastAPI** - 빠르고 현대적인 REST API  
✅ **자동 문서화** - Swagger UI 제공  
✅ **자동 ChromeDriver 관리** - webdriver-manager 사용  

---

## 설치 방법

### 1. 가상환경 생성 및 활성화

```bash
cd "/Users/hwang-kyeongjae/Desktop/ai agent/크롤링/jbnu.ib"

# 가상환경 생성
python -m venv .venv

# 가상환경 활성화 (Mac/Linux)
source .venv/bin/activate

# 가상환경 활성화 (Windows)
.venv\Scripts\activate
```

### 2. 패키지 설치

```bash
pip install -r requirements.txt
```

### 3. ChromeDriver 확인

ChromeDriver는 webdriver-manager가 자동으로 설치하므로 별도 설치가 필요 없습니다!

### 4. MongoDB Cloud (Atlas) 연동 (선택)

크롤링 결과를 MongoDB Cloud에 저장하려면:

1. [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)에서 클러스터 생성
2. **Connect** → **Drivers** → Connection string 복사
3. 프로젝트 루트에 `.env` 파일 생성 후 아래 추가 (비밀번호만 본인 값으로 치환):

```env
MONGO_URI=mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
MONGO_DB=jbnu_lms
```

4. `/courses/{username}` API 호출 시 크롤링이 끝나면 자동으로 `lms_items` 컬렉션에 **upsert**됩니다.
   - `MONGO_URI`가 없으면 DB 저장은 건너뛰고 API 응답만 반환합니다.

---

## 실행 방법

### 서버 시작

```bash
# 방법 1: Python으로 직접 실행
python main.py

# 방법 2: uvicorn으로 실행
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 서버 접속

- **API 문서**: http://localhost:8000/docs
- **API 서버**: http://localhost:8000

---

## API 사용 가이드

### 1️⃣ 로그인 시작

```bash
curl -X POST "http://localhost:8000/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "202012345",
    "password": "your_password"
  }'
```

**응답 (OTP 필요):**
```json
{
  "status": "otp_required",
  "message": "OTP 입력이 필요합니다",
  "session_id": "abc-123-def-456"
}
```

### 2️⃣ OTP 제출

```bash
curl -X POST "http://localhost:8000/auth/submit-otp" \
  -H "Content-Type: application/json" \
  -d '{
    "session_id": "abc-123-def-456",
    "otp": "123456"
  }'
```

**응답:**
```json
{
  "status": "success",
  "message": "로그인 성공",
  "token": "token_202012345"
}
```

### 3️⃣ 강의 목록 조회

```bash
curl -X GET "http://localhost:8000/courses/202012345?semester=2025-2" \
  -H "Authorization: Bearer token_202012345"
```

**응답:**
```json
{
  "courses": [
    {
      "id": "course_0",
      "name": "2025-2학기 리눅스프로그래밍(4분반)",
      "professor": "박순찬",
      "semester": "2025-2"
    },
    {
      "id": "course_1",
      "name": "2025-2학기 클라우드컴퓨팅(2분반)",
      "professor": "박현찬",
      "semester": "2025-2"
    }
  ]
}
```

### 4️⃣ 로그인 상태 확인

```bash
curl -X GET "http://localhost:8000/auth/status/202012345"
```

**응답:**
```json
{
  "is_logged_in": true,
  "username": "202012345",
  "message": "로그인됨"
}
```

### 5️⃣ 로그아웃

```bash
curl -X DELETE "http://localhost:8000/auth/logout/202012345"
```

---

## 프로젝트 구조

```
jbnu.ib/
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI 앱
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py          # 인증 API (로그인, OTP, 로그아웃)
│   │   └── crawler.py       # 크롤링 API (강의 목록)
│   ├── core/
│   │   ├── __init__.py
│   │   ├── browser.py       # Selenium 브라우저 관리
│   │   ├── config.py        # 설정 및 상수
│   │   ├── db.py            # MongoDB 연결 및 인덱스
│   │   ├── db_utils.py      # 날짜 변환, dedup_key 생성
│   │   └── session.py       # 세션 및 쿠키 관리
│   ├── services/
│   │   ├── __init__.py
│   │   └── persist.py       # 크롤링 결과 → MongoDB 저장
│   └── models/
│       ├── __init__.py
│       └── schemas.py       # Pydantic 데이터 모델
├── storage/
│   └── cookies/             # 쿠키 저장 폴더 (자동 생성)
│       └── {username}_cookies.json
├── main.py                  # 서버 실행 스크립트
├── requirements.txt         # Python 패키지 목록
├── .gitignore              # Git 무시 파일
└── README.md               # 이 파일
```

---

## 설정 변경

### 브라우저를 화면에 표시 (디버깅)

`app/core/config.py` 파일 수정:

```python
BROWSER_HEADLESS = False  # True → False로 변경
```

### 기본 학기 변경

`app/core/config.py` 파일 수정:

```python
DEFAULT_SEMESTER = "2025-1"  # 원하는 학기로 변경
```

---

## 주의사항

⚠️ **개인정보 보호**
- 쿠키 파일(`storage/cookies/`)은 절대 Git에 커밋하지 마세요
- `.gitignore`에 이미 포함되어 있습니다

⚠️ **비밀번호 관리**
- 코드에 비밀번호를 하드코딩하지 마세요
- 환경변수나 별도 파일로 관리하세요

⚠️ **서버 부하**
- 학교 서버에 과도한 요청을 보내지 마세요
- 개인 용도로만 사용하세요

---

## 트러블슈팅

### ChromeDriver 오류가 발생하는 경우

webdriver-manager가 자동으로 설치하므로 일반적으로 문제가 없습니다.
수동 설치가 필요한 경우:

```bash
pip install --upgrade webdriver-manager
```

### 포트 8000이 이미 사용 중인 경우

`main.py` 파일 수정:

```python
uvicorn.run(
    "app.main:app",
    host="0.0.0.0",
    port=8001,  # 다른 포트로 변경
    reload=True
)
```

### 쿠키가 만료된 경우

로그아웃 후 다시 로그인:

```bash
curl -X DELETE "http://localhost:8000/auth/logout/202012345"
```

---

## 개발 환경

- **Python**: 3.14+ (또는 3.10+)
- **Selenium**: 4.0+
- **FastAPI**: 0.115+
- **OS**: macOS, Linux, Windows

---

## 참고

이 프로젝트는 [lxxzdrgnl/JBNU_Crawling_Practice](https://github.com/lxxzdrgnl/JBNU_Crawling_Practice)를 참고하여 작성되었습니다.

---

## 라이선스

개인 용도로만 사용하세요.
