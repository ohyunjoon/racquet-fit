from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
STATIC_DIR = BASE_DIR / "static"

DOC_PATH = DATA_DIR / "racquet_documents.json"
EMD_PATH = DATA_DIR / "racquet_embedding_index.json"
ENV_PATH = BASE_DIR / ".env"

# 챗봇 기본 정보
CHATBOT_NAME = "Racquet Fit"
CHATBOT_DESC = "2024~2026년 출시 테니스 라켓의 스펙 조회와 추천을 제공합니다."

# 임베딩 설정
EMBEDDING_MODEL_NAME = "gemini-embedding-2"
EMBEDDING_DIMENSION = 768
TOP_K = 3

# 유사도 경계치 (실험을 하면서 변화시켜봅니다)
# 너무 크면 결과가 안나올 수 있으며, 최소 0.5 이상이어야 함
MIN_SIMILARITY = 0.6

# 생성 모델 설정
GEMINI_MODEL_NAME = "gemini-3.1-flash-lite"
REJECTION_MESSAGE = "제공된 문서에서는 확인할 수 없습니다."

