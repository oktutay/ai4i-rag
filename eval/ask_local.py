import json, sys, time, urllib.request
key = open('data/access_key.txt').read().strip()
qs = json.load(open('data/sample_questions.json', encoding='utf-8'))
for i in map(int, sys.argv[1:] or ['7']):
    q = next(x for x in qs if x['id'] == i)
    body = json.dumps({'question': q['question'], 'options': q['options'], 'kind': q['kind']}).encode('utf-8')
    req = urllib.request.Request(f'http://127.0.0.1:9007/api/solve?key={key}', body, {'Content-Type': 'application/json'})
    t = time.time()
    try:
        r = json.load(urllib.request.urlopen(req, timeout=1500))
        print(i, q['kind'], r['answer'], r['method'], r['probs'], f"{time.time()-t:.0f}s total", [s['book_page'] for s in r['sources']], flush=True)
    except Exception as e:
        print(i, 'ERROR', getattr(e, 'read', lambda: b'')()[:300], e, flush=True)
