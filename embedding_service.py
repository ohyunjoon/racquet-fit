import json
import math
import os
import tempfile

from google import genai
from google.genai import types

from config import EMBEDDING_DIMENSION, EMBEDDING_MODEL_NAME, EMD_PATH

# 웹페이지에서 입력받은 질문에 과업을 의미하는 task를 붙여서 의도를 명확하게 한다.
def prepare_question_for_embedding(question):
    return f"task: question answering | query: {question}"

# 지식에 담겨있는 문서에서 title과 content만 추출하여 문자열로 만듦
# 실제 서비스에서는 중요한 정보를 선별하여 만드는 방식도 있고,
#  -> 보다 정확할 수 있으나, 선별하지 않은 정보에는 답할 수가 없다.
# 문서 전체를 넣는 것도 방법이다.
#  -> 다양한 질문에 대답을 할 수 있겠으나 정확도가 떨어질 수 있다.
def prepare_document_for_embedding(document):
    title = document.get("title", "none")
    content = document["content"]
    return f"title: {title} | text: {content}"

# 임의의 text(질문, 지식의 문서도 될 수 있음)를 임베딩 벡터로 변환
def create_embedding(client, text):
    result = client.models.embed_content(
        model=EMBEDDING_MODEL_NAME, contents=text,
        config=types.EmbedContentConfig(output_dimensionality=EMBEDDING_DIMENSION)
    )
    embedding = result.embeddings[0].values
    return embedding

# return값에 해당하는 doc_index는
# prepare_document_for_embedding에서 추출한 특정 지식(문서)의 특정 내용과
# 그것을 EMBEDDING_MODEL로 임베딩한 벡터의 정보가 들어가 있다.
def create_document_index(client, docs):
    doc_index = []
    print("\n=== 문서 임베딩 생성 ===")
    for index, doc in enumerate(docs, start=1):
        doc_id = doc["id"]
        title = doc.get("title", "(제목 없음)")
        doc_text = prepare_document_for_embedding(doc)
        print(f"{index}/{len(docs)} {doc_id} / {title}")
        doc_embedding = create_embedding(client, doc_text)
        doc_index.append(
            {"document": doc, "embedding": doc_embedding}
        )
    print("\n=== 문서 임베딩 생성 완료 ===")
    return doc_index

# doc_index를 파일로 저장한다
def save_document_index(doc_index):
    index_data = {
        "embedding_model" : EMBEDDING_MODEL_NAME,
        "embedding_dimension" : EMBEDDING_DIMENSION,
        "item" : doc_index
    }

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=EMD_PATH.parent,
                                         delete=False) as stream:
            temp_path = stream.name
            json.dump(index_data, stream, ensure_ascii=False, allow_nan=False)
        os.replace(temp_path, EMD_PATH)
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

    print("임베딩 인덱스를 저장했습니다. ", EMD_PATH)

# 지식을 임베딩 벡터로 표현한 json을 불러오기
def load_saved_index():
    with open(EMD_PATH, "r", encoding="utf-8") as f:
        index_data = json.load(f)
    return index_data

def load_or_create_doc_index(client, docs):
    print("인덱스 경로:", EMD_PATH.resolve())
    cache = {}
    if EMD_PATH.exists():
        try:
            cache = load_saved_index()
        except (ValueError, UnicodeError):
            print("인덱스를 읽을 수 없어 다시 생성합니다.")
    if not isinstance(cache, dict):
        cache = {}
    compatible = (cache.get("embedding_model") == EMBEDDING_MODEL_NAME
                  and cache.get("embedding_dimension") == EMBEDDING_DIMENSION)
    items = cache.get("item")
    by_id = {}
    if compatible and isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("document"), dict):
                by_id[item["document"].get("id")] = item

    index = []
    missing = []
    for doc in docs:
        item = by_id.get(doc["id"], {})
        vector = item.get("embedding")
        if (item.get("document") == doc and isinstance(vector, list)
                and len(vector) == EMBEDDING_DIMENSION
                and all(type(v) in (int, float) and math.isfinite(v) for v in vector)):
            index.append(item)
        else:
            missing.append(doc)
    print(f"기존 임베딩 재사용: {len(index)}개 / 생성 필요: {len(missing)}개")
    if missing:
        index.extend(create_document_index(client, missing))
    indexed = {item["document"]["id"]: item for item in index}
    ordered = [indexed[doc["id"]] for doc in docs]
    if missing or not compatible or items != ordered:
        save_document_index(ordered)
    return ordered
