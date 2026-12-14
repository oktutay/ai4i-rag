"""Run inside the container: wait for the models, then post the sample questions as pasted text."""
import json, sys, time, urllib.request

def call(path, body=None):
    request = urllib.request.Request("http://127.0.0.1:9007" + path,
                                     data=json.dumps(body).encode() if body else None,
                                     headers={"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(request, timeout=300))

start = time.time()
while True:
    try:
        if call("/health")["loaded"]:
            break
    except OSError:
        pass
    if time.time() - start > 420:
        sys.exit("models did not load")
    time.sleep(3)
print(f"ready after {time.time()-start:.0f}s")
labels = {"single": "Chọn 1 đáp án", "multi": "Chọn nhiều đáp án", "truefalse": "Đúng/sai"}
for q in json.load(sys.stdin):
    text = f"Câu {q['id']}. ({labels[q['kind']]}) {q['question']}\n" + "\n".join(f"{k}. {v}" for k, v in q["options"].items())
    out = call("/api/solve", {"text": text})
    print(q["id"], out["kind"], out["answer"], out["method"], out["seconds"])
with urllib.request.urlopen("http://127.0.0.1:9007/", timeout=30) as page:
    print("trang web:", page.status)
