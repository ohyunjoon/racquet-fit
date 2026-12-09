"""수동 조사한 제조사 공칭 스펙 JSON을 교수님 RAG 지식 문서 구조로 변환."""
import json
from pathlib import Path

DATA = Path(__file__).resolve().parent
FIELDS = {
    'head_size_sq_in': ('헤드 사이즈', ' sq.in.'),
    'unstrung_weight_g': ('스트링 미포함 공칭 무게', 'g'),
    'strung_weight_g': ('스트링 포함 무게', 'g'),
    'length_in': ('길이', 'in'),
    'balance_mm': ('밸런스', 'mm'),
    'beam_mm': ('프레임 두께', 'mm'),
    'string_pattern': ('스트링 패턴', ''),
    'manufacturer_swingweight_kg_cm2': ('제조사 표기 스윙웨이트(측정 조건 미확인)', ' kg·cm²'),
    'stiffness_ra': ('강성', ' RA'),
    'style': ('제품군 설계 특성', ''),
    'manufacturer_target': ('제조사 대상 사용자', ''),
}

def main():
    records = json.loads((DATA / 'tennis_racquets.json').read_text(encoding='utf-8'))
    docs, ids, models = [], set(), set()
    for r in records:
        key = (r['brand'], r['model'], r['release_year'])
        assert r['id'] not in ids and key not in models, f'중복: {key}'
        assert 2024 <= r['release_year'] <= 2026 and r['source'].startswith('https://') and r['release_source'].startswith('https://')
        assert r['unstrung_weight_g'] > 0 and r['head_size_sq_in'] > 0
        ids.add(r['id']); models.add(key)
        title = f"{r['brand']} {r['model']} ({r['release_year']})"
        lines = [f'라켓 모델: {title}', f"제품 세대 출시연도: {r['release_year']}년"]
        for field, (label, unit) in FIELDS.items():
            val = r.get(field)
            if val is not None:
                if isinstance(val, list): val = '/'.join(map(str, val))
                lines.append(f'{label}: {val}{unit}')
        if r.get('notes'): lines.append(r['notes'])
        lines.append(f"출시연도 근거: {r['release_source']}")
        docs.append({'id':r['id'],'title':title,'content':'\n'.join(lines),'source':r['source'],'specs':r})
    (DATA / 'racquet_documents.json').write_text(json.dumps(docs,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(f'RAG 문서 {len(docs)}개 생성 완료')

if __name__ == '__main__': main()
