"""
Chrome 설치 위치 찾기 스크립트
"""
import os
import platform

print("🔍 Chrome 설치 위치를 찾는 중...\n")

chrome_paths = []
if platform.system() == 'Darwin':  # macOS
    chrome_paths = [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
        os.path.expanduser('~/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'),
        '/Applications/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing',
    ]
    
    print("macOS에서 Chrome을 찾는 중...")
    print("\n확인 중인 경로:")
    for path in chrome_paths:
        exists = "✅" if os.path.exists(path) else "❌"
        print(f"{exists} {path}")

elif platform.system() == 'Linux':
    chrome_paths = [
        '/usr/bin/google-chrome',
        '/usr/bin/chromium-browser',
        '/usr/bin/chromium',
    ]
elif platform.system() == 'Windows':
    chrome_paths = [
        'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe',
        'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
        os.path.expanduser('~\\AppData\\Local\\Google\\Chrome\\Application\\chrome.exe'),
    ]
    
    print("Windows에서 Chrome을 찾는 중...")
    print("\n확인 중인 경로:")
    for path in chrome_paths:
        exists = "✅" if os.path.exists(path) else "❌"
        print(f"{exists} {path}")

# 찾은 Chrome 경로
found_paths = [path for path in chrome_paths if os.path.exists(path)]

if found_paths:
    print(f"\n✅ Chrome을 찾았습니다!")
    for path in found_paths:
        print(f"   {path}")
else:
    print("\n❌ Chrome을 찾을 수 없습니다.")
    print("\n해결 방법:")
    if platform.system() == 'Darwin':
        print("1. Finder를 열고 '응용 프로그램' 폴더로 이동")
        print("2. 'Google Chrome' 앱을 찾으세요")
        print("3. 없다면 설치: https://www.google.com/chrome/")
        print("\n4. Chrome 대신 Safari로 테스트하려면:")
        print("   pip install selenium[safari]")
    elif platform.system() == 'Windows':
        print("1. Chrome이 설치되어 있는지 확인하세요")
        print("2. 없다면 설치: https://www.google.com/chrome/")
        print("3. 설치 후 이 스크립트를 다시 실행하세요")
    else:
        print("1. Chrome을 설치하세요: https://www.google.com/chrome/")

# macOS에서만 mdfind로 추가 검색
if platform.system() == 'Darwin':
    print("\n\n🔍 mdfind로 추가 검색 중...")
    import subprocess
    try:
        result = subprocess.run(['mdfind', 'kMDItemKind == "Application"'], 
                              capture_output=True, text=True, timeout=5)
        chrome_apps = [line for line in result.stdout.split('\n') if 'chrome' in line.lower()]
        if chrome_apps:
            print("\n추가로 발견된 Chrome 관련 앱:")
            for app in chrome_apps[:10]:  # 최대 10개만 표시
                print(f"   {app}")
    except Exception as e:
        print(f"mdfind 실패: {e}")
