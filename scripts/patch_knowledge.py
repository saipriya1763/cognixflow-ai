from pathlib import Path

routes = Path("backend/api/routes.py")
src = routes.read_text(encoding="utf-8")
if "/knowledge/search" not in src:
    src = src.replace(
        "from datetime import datetime, timezone",
        "from datetime import datetime, timezone\nfrom pathlib import Path",
        1,
    )
    endpoint = """@router.get('/knowledge/search')
def search_knowledge(q: str = '', db: Session = Depends(get_db)):
    policy_path = Path(__file__).resolve().parents[2] / 'knowledge-base' / 'nexabank-policies.md'
    text = policy_path.read_text(encoding='utf-8') if policy_path.exists() else ''
    terms = [t.lower() for t in q.split() if t.strip()]
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.startswith('#')]
    matches = [ln for ln in lines if not terms or any(t in ln.lower() for t in terms)]
    _audit(db, 'knowledge-agent', 'KNOWLEDGE_SEARCH', 'policy', 'nexabank-policies.md', f'q={q}')
    db.commit()
    return {'source': 'knowledge-base/nexabank-policies.md', 'query': q, 'matches': matches[:10]}

"""
    src = src.replace("@router.get('/analytics/summary')", endpoint + "@router.get('/analytics/summary')", 1)
    routes.write_text(src, encoding="utf-8")

tests = Path("tests/test_api.py")
tsrc = tests.read_text(encoding="utf-8")
if "def test_knowledge_search" not in tsrc:
    tsrc += """
def test_knowledge_search():
    headers = {'Authorization': f'Bearer {API_BEARER_TOKEN}'}
    res = client.get('/api/v1/knowledge/search?q=dispute', headers=headers)
    assert res.status_code == 200
    assert len(res.json()['matches']) >= 1
"""
    tests.write_text(tsrc, encoding="utf-8")
