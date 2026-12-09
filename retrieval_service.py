import math
from embedding_service import create_embedding, prepare_question_for_embedding

# 유사도를 계산하기 위한 코사인 유사도 코드
def cosine_similarity(vector_a, vector_b):
    dot_product = 0
    magnitude_a = 0
    magnitude_b = 0

    for element_a, element_b in zip(vector_a, vector_b):
        dot_product += element_a * element_b
        magnitude_a += element_a * element_a
        magnitude_b += element_b * element_b

    magnitude_a = math.sqrt(magnitude_a)
    magnitude_b = math.sqrt(magnitude_b)

    if magnitude_a == 0 or magnitude_b == 0: return 0.0
    similarity = dot_product / (magnitude_a * magnitude_b)
    return similarity

# doc_index는 지식이 이미 임베딩 형태로 저장되었다는 것을 가정
# question을 임베딩으로 바꾸고 그것으로 코사인 유사도를 계산한 다음에
# top_k개 만큼 유사도가 높은 것을 추출한다.
def retrieve_docs_by_embedding(client, doc_index, question, top_k):
    question_text = prepare_question_for_embedding(question)
    question_embedding = create_embedding(client, question_text)
    retrieval_result = []

    for idx_item in doc_index:
        document = idx_item["document"]
        doc_embedding = idx_item["embedding"]
        similarity = cosine_similarity(question_embedding, doc_embedding)
        retrieval_result.append(
            {"similarity": similarity, "document": document}
        )
    retrieval_result.sort(key=lambda result: result["similarity"], reverse=True)
    return retrieval_result[:top_k]

def filter_results_by_similarity(retrieval_results, min_similarity):
    filtered_results = []
    for result in retrieval_results:
        if result["similarity"] >= min_similarity:
            filtered_results.append(result)
    return filtered_results

# 라켓 수치 조건 검색: 교수님 실습의 임베딩 검색과 별도로 적용
import re
import operator

COMPARISONS = {
    '이하': operator.le, '미만': operator.lt,
    '이상': operator.ge, '초과': operator.gt,
    '': operator.eq,
}
# 예: 300g 이하, 300그램, 100제곱인치, 100 sq.in., 98인치
NUMBER = r'\d+(?:\.\d+)?'
WEIGHT = r'(?:kg|킬로그램|그램|g(?![a-z]))'
HEAD = r'(?:제곱\s*인치|평방\s*인치|sq\s*\.?\s*in\.?|in\s*[²2]|인치|인치²)'
OP = r'(이하|미만|이상|초과)?'
BRANDS = {'Wilson': ('wilson', '윌슨'), 'Yonex': ('yonex', '요넥스'),
          'Babolat': ('babolat', '바볼랏', '바볼라'), 'HEAD': ('head', '헤드'),
          'Dunlop': ('dunlop', '던롭', '던로프', '던랍')}


YEAR = r'(?<!\d)((?:19|20)\d{2})(?![\d.]|\s*(?:g|kg|그램|킬로그램))'
YEAR_OPS = {'이후': '이상', '부터': '이상', '이전': '이하', '까지': '이하'}


def extract_year_conditions(question):
    year_range = re.search(rf'{YEAR}\s*년?\s*(?:부터|에서|[~～–-])\s*{YEAR}\s*년?', question)
    if year_range:
        low, high = map(int, year_range.groups())
        return [('release_year', '이상', low), ('release_year', '이하', high)]
    pattern = rf'{YEAR}\s*(?:년형|년도|년)?\s*(이후|부터|이전|까지|이상|이하|미만|초과)?'
    matches = re.findall(pattern, question)
    # 여러 세대를 나열한 모델 조회는 의미 검색에서 처리한다.
    if len(matches) > 1 and not all(op for _, op in matches):
        return []
    return [('release_year', YEAR_OPS.get(op, op), int(year)) for year, op in matches]


def extract_numeric_conditions(question):
    """지원하는 표현만 추출한다. 반환값: (필드, 비교 연산, 값)."""
    q = question.lower()
    conditions = []
    occupied = []
    # 길이 질문과 헤드 면적을 구별한다. 27인치는 라켓 길이일 수 있다.
    for unit, field in [(WEIGHT, 'unstrung_weight_g'), (HEAD, 'head_size_sq_in')]:
        def append(value, unit_text, comparison):
            value = float(value)
            if field == 'unstrung_weight_g' and unit_text in ('kg', '킬로그램'):
                value *= 1000
            conditions.append((field, comparison, value))

        # 280~300g 또는 280g~300g 같은 범위 표현
        pattern = rf'({NUMBER})\s*({unit})?\s*(?:~|～|–|에서|-)\s*({NUMBER})\s*({unit})'
        for match in re.finditer(pattern, q):
            low, first_unit, high, last_unit = match.groups()
            if field == 'head_size_sq_in' and float(high) < 70:
                continue
            append(low, first_unit or last_unit, '이상')
            append(high, last_unit, '이하')
            occupied.append(match.span())
        for match in re.finditer(rf'({NUMBER})\s*({unit})\s*{OP}', q):
            if any(a <= match.start() < b for a, b in occupied):
                continue
            value, unit_text, comparison = match.groups()
            if field == 'head_size_sq_in' and float(value) < 70:
                continue
            append(value, unit_text, comparison or '')
    # 스트링 포함 무게를 명시한 질문에서는 다른 필드를 사용한다.
    # 포함/미포함을 동시에 요청하는 복합 질문은 이 단계에서 처리하지 않는다.
    includes = bool(re.search(r'스트링\s*포함|strung\s*weight', q))
    excludes = bool(re.search(r'스트링\s*미포함|공칭|unstrung', q))
    if includes and not excludes:
        conditions = [('strung_weight_g' if f == 'unstrung_weight_g' else f, op, v)
                      for f, op, v in conditions]
    return conditions + extract_year_conditions(q)


def filter_docs_by_specs(doc_index, question, conditions):
    """숫자 비교를 통과한 문서만 반환. 누락된 값은 조건을 충족하지 않는다."""
    q = question.lower()
    # '헤드 사이즈'라는 표현을 HEAD 브랜드로 오인하지 않는다.
    head_area = rf'(?:헤드|head)\s*(?:사이즈|크기|size|면적|(?={NUMBER}\s*{HEAD}))'
    brand_text = re.sub(head_area, '', q)
    brands = {brand for brand, aliases in BRANDS.items()
              if any(alias in brand_text for alias in aliases)}
    matched = []
    for item in doc_index:
        doc = item['document']
        specs = doc.get('specs', {})
        if brands and specs.get('brand') not in brands:
            continue
        if all(isinstance(specs.get(field), (int, float)) and
               COMPARISONS[op](specs[field], value)
               for field, op, value in conditions):
            matched.append(item)
    return matched


def retrieve_racquet_docs(client, doc_index, question, top_k, min_similarity):
    """수치 조건은 정확히 필터링, 일반 질문은 기존 RAG 검색을 사용."""
    # 음식이나 음료를 대상으로 한 무게 질문에는 라켓 후보를 붙이지 않는다.
    food_topic = re.search(r'원두|커피|단백질|초콜릿|coffee|chocolate', question, re.I)
    racquet_topic = re.search(r'라켓|라케트|테니스|racquet|racket|tennis', question, re.I)
    if food_topic and not racquet_topic:
        return [], 'off_topic'
    conditions = extract_numeric_conditions(question)
    # 포함/미포함을 동시에 묻거나 숫자 조건이 OR로 연결된 경우 기존 검색으로 넘긴다.
    q = question.lower()
    mixed_weight = bool(re.search(r"스트링\s*포함|\bstrung\s*weight", q)) and bool(re.search(r"스트링\s*미포함|공칭|unstrung", q))
    complex_query = mixed_weight or bool(re.search(r"또는|혹은|\bor\b", q))
    # 모델 비교/조회에서 모델명 속의 숫자를 필터로 오해하지 않는다.
    # 명시적으로 조건을 가진 추천/검색 질문만 수치 검색으로 처리한다.
    is_search = bool(re.search(r'추천|찾아|검색|조건|목록|어떤|뭐가|있어|있나|알려', question))
    is_compare = bool(re.search(r'비교|차이|vs\b', question, re.I))
    if conditions and is_search and not is_compare and not complex_query:
        candidates = filter_docs_by_specs(doc_index, question, conditions)
        print('=== 수치 조건 검색 ===')
        print('조건:', conditions)
        print(f'조건 충족: {len(candidates)} / {len(doc_index)}개')
        if not candidates:
            return [], 'numeric'
        # 후보 전체를 Gemini에 전달하되 기존 코사인 유사도로 순위를 정한다.
        # 명확한 수치 조건을 통과한 후보에는 최소 유사도 제한을 적용하지 않는다.
        results = retrieve_docs_by_embedding(client, candidates, question, len(candidates))
        return results, 'numeric'
    results = retrieve_docs_by_embedding(client, doc_index, question, top_k)
    return filter_results_by_similarity(results, min_similarity), 'semantic'
