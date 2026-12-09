import os
import json
from contextlib import asynccontextmanager

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai

from config import (
    ENV_PATH, DOC_PATH, MIN_SIMILARITY, REJECTION_MESSAGE,
    STATIC_DIR, TOP_K
)
from embedding_service import load_or_create_doc_index
from llm_service import generate_answer
from retrieval_service import retrieve_racquet_docs

class QuestionRequest(BaseModel):
    question: str = Field(min_length=1)

def create_gemini_client():
    load_dotenv(ENV_PATH)
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key is None: raise RuntimeError(".env 파일에서 GEMINI_API_KEY가 없습니다.")
    client = genai.Client(api_key=api_key)
    return client

def build_reference_context(retrieval_results):
    reference_parts = []
    for rank, result in enumerate(retrieval_results, start=1):
        doc = result["document"]
        doc_id = doc["id"]
        title = (doc.get("title") or "(제목 없음)")
        source = (doc.get("source") or "(출처 없음)")
        content = doc["content"]
        # 챗봇 서비스에 맞게 재가공 할 수 있다
        reference_part = (
            f"[참고 문서 {rank}]\n"
            f"문서 ID: {doc_id}\n"
            f"제목: {title}\n"
            f"출처: {source}\n"
            f"내용: {content}"
        )
        reference_parts.append(reference_part)
    reference_context = "\n\n".join(reference_parts)
    return reference_context

@asynccontextmanager
async def lifespan(app: FastAPI):
    print("=== RAG 웹 챗봇 초기화 ===")
    gemini_client = create_gemini_client()
    with open(DOC_PATH, "r", encoding="utf-8") as f:
        documents = json.load(f)
    print("불러온 지식 문서 수: ", len(documents))
    doc_index = load_or_create_doc_index(gemini_client, documents)

    # 여러 API 함수에서 사용할 데이터를 FastAPI app에 저장한다.
    app.state.gemini_client = gemini_client
    app.state.doc_index = doc_index
    print("사용할 문서 인덱스 수: ", len(doc_index))

    print("=== RAG 웹 챗봇 초기화 완료 ===")
    yield
    print("=== RAG 웹 챗봇 서버 종료 ===")

app = FastAPI(title="RAG Web Chatbot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")

@app.post("/ask")
def ask(request: QuestionRequest):
    print("\n[서버] POST /ask 요청을 받았습니다.")
    question = request.question.strip()
    if question == "": raise HTTPException(status_code=400, detail="질문을 입력하세요")
    gemini_client = app.state.gemini_client
    doc_index = app.state.doc_index
    print("\n==========================")
    print("사용자 질문 : ", question)

    # 1~2. 수치 조건 검색 또는 기존 임베딩 기반 검색
    filtered_results, search_mode = retrieve_racquet_docs(
        gemini_client, doc_index, question, TOP_K, MIN_SIMILARITY
    )
    print("검색 방식:", search_mode, "/ 참고 문서 수:", len(filtered_results))

    if len(filtered_results) == 0:
        print("관련 근거를 찾지 못해 생성 모델을 호출하지 않습니다.")
        if search_mode == "numeric":
            return {"answer": "현재 수집된 라켓 데이터에서 해당 수치 조건을 만족하는 제품을 확인할 수 없습니다."}
        return {"answer": REJECTION_MESSAGE}

    # 3. 참고 문맥 구성
    reference_context = build_reference_context(filtered_results)
    if search_mode == "numeric":
        reference_context = (f"수치 조건을 충족한 후보: {len(filtered_results)}개(현재 수집 데이터 기준). "
                             "추천은 이 후보 안에서만 하며 조건에 맞는 스펙을 제시한다.\n\n"
                             + reference_context)
    print("\n=== 생성 모델에 전달할 참고 문서 === ")
    print(reference_context)

    # 4. gemini를 활용한 답변 생성
    try:
        answer = generate_answer(gemini_client, question, reference_context)
    except RuntimeError as error:
        print("\n답변 생성 오류: ", error)
        raise HTTPException(status_code=503, detail=str(error)) from error

    print("\n=== 생성된 답변 ===")
    print(answer)

    return {"answer": answer}

def main():
    uvicorn.run(app, host="127.0.0.1", port=8010)

if __name__ == "__main__":
    main()