import os
import pyaudio
import datetime
import time
import requests
from google.cloud import speech

# ── 🔑 설정: Google STT 및 Aligo API ────────────────────────
os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = r"C:\Users\wwwe7\Desktop\nolbomy_model_two\curious-arch-447209-j4-1bd9c946b299.json"

ALIGO_API_KEY = 
ALIGO_USER_ID =
ALIGO_SENDER  = 
ALIGO_RECEIVER = 

# ── 🎙️ 오디오 설정 ──────────────────────────────
RATE  = 16000
CHUNK = int(RATE / 10)  # 100ms

client = speech.SpeechClient()
streaming_config = speech.StreamingRecognitionConfig(
    config=speech.RecognitionConfig(
        encoding=speech.RecognitionConfig.AudioEncoding.LINEAR16,
        sample_rate_hertz=RATE,
        language_code="ko-KR",
    ),
    interim_results=True
)

def mic_stream():
    p = pyaudio.PyAudio()
    stream = p.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=RATE,
        input=True,
        frames_per_buffer=CHUNK
    )
    print("🎤 음성 듣는 중... (Ctrl+C로 종료)")
    while True:
        chunk = stream.read(CHUNK)
        yield speech.StreamingRecognizeRequest(audio_content=chunk)

def detect_keyword(text: str) -> bool:
    kws = [
        "도와줘", "도 와줘", "도와 줘",
        "살 려 줘", "살 려줘", "살려 줘",
        "살려주세요", "살 려주세요", "살려 주세요",
        "살려주 세요", "살려주세 요", "살 려 주 세 요",
        "사람 살려", "끄악", "으악", "악"
    ]
    return any(k in text for k in kws)

def send_sms(message):
    # 알리고 API 예제 코드 형식에 맞춰 수정
    send_url = 'https://apis.aligo.in/send/'
    
    sms_data = {
        'key': ALIGO_API_KEY,           # API key
        'userid': ALIGO_USER_ID,        # 알리고 사이트 아이디
        'sender': ALIGO_SENDER,         # 발신번호
        'receiver': ALIGO_RECEIVER,     # 수신번호
        'msg': message,                 # 문자 내용
        'msg_type': 'SMS',             # 메시지 타입
        'testmode_yn': 'N'             # 테스트모드 N (실제 발송)
    }
    
    print(f"📱 SMS 전송 정보:")
    print(f"   발신: {ALIGO_SENDER}")
    print(f"   수신: {ALIGO_RECEIVER}")
    print(f"   내용: {message}")
    
    try:
        response = requests.post(send_url, data=sms_data)
        response_data = response.json()
        
        print("📨 문자 전송 응답:", response_data)
        
        # 응답 코드별 처리
        if response_data.get("result_code") == "1":
            print("✅ SMS 전송 성공!")
            print(f"📋 메시지 ID: {response_data.get('msg_id')}")
            print(f"📊 성공: {response_data.get('success_cnt')}건, 실패: {response_data.get('error_cnt')}건")
        else:
            error_msg = response_data.get("message", "알 수 없는 오류")
            print(f"❌ SMS 전송 실패: {error_msg}")
            print(f"🔍 에러 코드: {response_data.get('result_code')}")
            
            # 일반적인 오류 해결 가이드
            result_code = str(response_data.get("result_code"))
            if result_code == "-101":
                print("💡 해결방법: 받는이 번호를 확인하세요")
            elif result_code == "-102":
                print("💡 해결방법: 발신번호가 등록되지 않았습니다")
            elif result_code == "-103":
                print("💡 해결방법: API 키가 올바르지 않습니다")
            elif result_code == "-104":
                print("💡 해결방법: 사용자 ID가 올바르지 않습니다")
            elif result_code == "-105":
                print("💡 해결방법: 잔여 포인트가 부족합니다")
                
    except Exception as e:
        print(f"❌ 문자 전송 중 예외 발생: {e}")

# 중복 전송 방지를 위한 변수
last_sms_time = 0
SMS_COOLDOWN = 10  # 10초 쿨다운

def listen_and_detect():
    global last_sms_time
    
    try:
        requests_stream = mic_stream()
        responses = client.streaming_recognize(streaming_config, requests_stream)

        for response in responses:
            for result in response.results:
                transcript = result.alternatives[0].transcript.strip()
                now = datetime.datetime.now().isoformat()
                print(f"🗣️ [{now}] 인식된 문장: {transcript}")

                if detect_keyword(transcript):
                    current_time = time.time()
                    
                    # 쿨다운 체크 (중복 전송 방지)
                    if current_time - last_sms_time > SMS_COOLDOWN:
                        print("🚨 긴급 키워드 감지! SMS 전송 중...")
                        emergency_msg = f"[긴급상황 알림] {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}에 긴급 키워드가 감지되었습니다. 확인이 필요합니다."
                        send_sms(emergency_msg)
                        last_sms_time = current_time
                    else:
                        remaining_time = SMS_COOLDOWN - (current_time - last_sms_time)
                        print(f"⏰ SMS 쿨다운 중... {remaining_time:.1f}초 후 재전송 가능")
                        
    except Exception as e:
        print(f"❌ 음성 감지 중 오류: {e}")

if __name__ == "__main__":
    print("🚀 STT 음성 키워드 감지 프로그램 시작!")
    
    # 프로그램 시작 전 설정 확인
    print(f"📞 발신번호: {ALIGO_SENDER}")
    print(f"📱 수신번호: {ALIGO_RECEIVER}")
    print(f"🔑 API 키: {ALIGO_API_KEY[:10]}...")
    print(f"👤 사용자 ID: {ALIGO_USER_ID}")
    print()
    
    # 테스트 SMS 전송 (선택사항)
    test_response = input("시작 전 테스트 SMS를 전송하시겠습니까? (y/n): ")
    if test_response.lower() == 'y':
        print("📤 테스트 SMS 전송 중...")
        send_sms("STT 키워드 감지 프로그램이 시작되었습니다.")
        print()
    
    while True:
        try:
            listen_and_detect()
        except KeyboardInterrupt:
            print("\n👋 프로그램을 종료합니다.")
            break
        except Exception as e:
            print(f"❌ listen_and_detect()에서 예외 발생: {e}")
            print("🔄 3초 후 STT 재연결...")
            time.sleep(3)