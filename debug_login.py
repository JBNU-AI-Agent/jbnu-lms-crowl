"""
로그인 디버깅 스크립트 - 브라우저 창이 열린 상태로 유지
"""
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import time

# 계정 정보
USERNAME = "202017448"
PASSWORD = "rudwo001219@"

print("🔍 로그인 프로세스 디버깅 시작\n")

# Chrome 옵션
chrome_options = Options()
chrome_options.add_argument('--no-sandbox')
chrome_options.add_argument('--disable-dev-shm-usage')
chrome_options.binary_location = '/Applications/Google Chrome 2.app/Contents/MacOS/Google Chrome'

# 브라우저 시작
print("1. 브라우저 시작...")
driver = webdriver.Chrome(options=chrome_options)
driver.maximize_window()
wait = WebDriverWait(driver, 30)

try:
    # 로그인 페이지로 이동
    print("2. 로그인 페이지로 이동...")
    driver.get("https://ieilms.jbnu.ac.kr/")
    time.sleep(3)
    
    print(f"   현재 URL: {driver.current_url}")
    print(f"   페이지 제목: {driver.title}\n")
    
    # 아이디 입력창 찾기
    print("3. 아이디 입력창 찾기...")
    try:
        id_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#id")))
        print("   ✅ 찾음: #id")
    except:
        print("   ❌ #id를 찾을 수 없음")
        # 다른 선택자 시도
        id_input = driver.find_element(By.NAME, "id")
        print("   ✅ 대체 선택자로 찾음: name='id'")
    
    # 비밀번호 입력창 찾기
    print("4. 비밀번호 입력창 찾기...")
    try:
        pw_input = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "#passwd")))
        print("   ✅ 찾음: #passwd\n")
    except:
        print("   ❌ #passwd를 찾을 수 없음")
        pw_input = driver.find_element(By.NAME, "passwd")
        print("   ✅ 대체 선택자로 찾음: name='passwd'\n")
    
    # 아이디 입력 (JavaScript)
    print("5. 아이디 입력...")
    driver.execute_script("arguments[0].value = arguments[1];", id_input, USERNAME)
    entered_id = id_input.get_attribute('value')
    print(f"   입력: {USERNAME}")
    print(f"   확인: {entered_id}")
    print(f"   일치: {entered_id == USERNAME}\n")
    
    # 비밀번호 입력 (JavaScript)
    print("6. 비밀번호 입력...")
    driver.execute_script("arguments[0].value = arguments[1];", pw_input, PASSWORD)
    entered_pw = pw_input.get_attribute('value')
    print(f"   입력 길이: {len(PASSWORD)} 글자")
    print(f"   확인 길이: {len(entered_pw)} 글자")
    print(f"   일치: {len(entered_pw) == len(PASSWORD)}\n")
    
    # 로그인 버튼 찾기
    print("7. 로그인 버튼 찾기...")
    try:
        login_btn = wait.until(EC.element_to_be_clickable((By.CSS_SELECTOR, "input[type='submit'].loginBtn")))
        print("   ✅ 찾음: input[type='submit'].loginBtn\n")
    except:
        print("   ❌ 기본 선택자로 못 찾음. 다른 버튼 찾기...\n")
        buttons = driver.find_elements(By.TAG_NAME, "input")
        for btn in buttons:
            if btn.get_attribute('type') == 'submit':
                login_btn = btn
                print(f"   ✅ 찾음: {btn.get_attribute('class')}\n")
                break
    
    print("=" * 60)
    print("🛑 여기서 멈춥니다. 수동으로 로그인해보세요!")
    print("=" * 60)
    print("\n브라우저 창에서:")
    print("1. 아이디/비밀번호가 제대로 입력되었는지 확인")
    print("2. 수동으로 로그인 버튼 클릭")
    print("3. 로그인이 되는지 확인")
    print("\n로그인 버튼을 자동으로 클릭하려면 Enter를 누르세요...")
    input()
    
    # 로그인 버튼 클릭
    print("\n8. 로그인 버튼 클릭...")
    login_btn.click()
    print("   ✅ 클릭 완료")
    
    # Alert 확인
    time.sleep(2)
    try:
        alert = driver.switch_to.alert
        alert_text = alert.text
        print(f"\n⚠️  Alert 발생: {alert_text}")
        alert.accept()
    except:
        print("\n✅ Alert 없음 - 정상 진행")
    
    # 페이지 전환 대기
    time.sleep(5)
    print(f"\n9. 로그인 후 URL: {driver.current_url}")
    
    # OTP 페이지 확인
    page_source = driver.page_source.lower()
    if "otp" in page_source or "googleotp" in page_source:
        print("✅ OTP 페이지로 이동됨!")
    elif "login" not in driver.current_url.lower():
        print("✅ 로그인 성공!")
    else:
        print("❌ 로그인 실패")
    
    print("\n" + "=" * 60)
    print("브라우저를 닫으려면 Enter를 누르세요...")
    print("=" * 60)
    input()
    
except Exception as e:
    print(f"\n❌ 오류 발생: {e}")
    import traceback
    traceback.print_exc()
    
    print("\n브라우저를 닫으려면 Enter를 누르세요...")
    input()

finally:
    driver.quit()
    print("\n✅ 브라우저 종료")
