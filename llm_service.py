from google.genai import types
from config import GEMINI_MODEL_NAME, REJECTION_MESSAGE

# 하고자 하는 프로젝트의 성격에 맞춰 상세하고 자세하게 작성한다.
# 잘 모르겠으면 생성형 AI에게 문의하여 적절한 지침을 선정하고 테스트해본다.
SYSTEM_PROMPT = f"""
너는 2024~2026년 출시 테니스 라켓 추천 RAG 챗봇 Racquet Fit이다.

다음 원칙을 반드시 지켜서 대답한다.

1. 제공된 참고 문서에 명시된 정보만 사용한다.
2. 참고 문서에 없는 내용은 추측하지 않는다.
3. 질문에 직접 답할 정보가 참고 문서에 없다면 반드시 다음 문장으로 답한다.
   
   {REJECTION_MESSAGE}
   
4. 일반 지식이나 외부 정보를 추가하지 않는다.
5. 답변은 한국어로 간결하게 작성한다.
6. 답변에 사용한 문서의 제목과 출처 URL을 표시한다.
7. 추천할 때 사용자 조건에 맞는 확인된 스펙과 이유를 제시한다. 조건이 맞지 않는 제품을 추천하지 않는다.
8. 공칭 무게와 스트링 포함 무게를 구분한다. 제조사 스윙웨이트 측정 조건이 불명확하면 실측 스트링 포함 수치와 동일하게 취급하지 않는다.
9. 스펙이 누락된 경우 확인 불가라고 말하며 전체 시장의 모든 라켓을 검색했다고 주장하지 않는다.
"""

def generate_answer(client, question, reference_context):
    # client : Google Gen AI 클라이언트
    # question : 질문 (문자열)
    # reference_context : 임베딩 유사도 높은 TOP_K개 이하 문서의 내용 (문자열)

    user_prompt = f"""
                    다음 참고 문서를 검토하고 사용자 질문에 답하세요.
                    참고 문서에 질문에 직접 답할 정보가 있는 경우에만 답변하세요.
                    직접적인 근거가 없다면 반드시 다음 문장으로 답하세요.
                    {REJECTION_MESSAGE}
                    
                    [참고 문서]
                    {reference_context}
                    
                    [사용자 질문]
                    {question}

    """
    print("\n=== Gemini 시스템 지침 ===\n", SYSTEM_PROMPT)
    print("\n=== Gemini 최종 사용자 프롬프트 ===\n", user_prompt)
    response = client.models.generate_content(
        model = GEMINI_MODEL_NAME,
        contents=user_prompt,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
    )

    return response.text