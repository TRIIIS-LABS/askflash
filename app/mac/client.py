"""Build from the terminal: client.py new|change [--engine codex] ..."""
import argparse, json, sys, time, urllib.error, urllib.request
from pathlib import Path

access = json.loads((Path.home() / "Library/Application Support/Askflash/studio.json").read_text())


def call(path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{access['port']}/{path}", json.dumps(body).encode() if body is not None else None,
                                 {"Authorization": "Bearer " + access["token"]})
    try:
        with urllib.request.urlopen(req, timeout=20) as r: return json.loads(r.read())
    except urllib.error.HTTPError as e: sys.exit(json.loads(e.read())["error"])


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["new", "change", "list", "watch"])
    p.add_argument("words", nargs="*", help="new IDEA | change PROJECT IDEA | watch PROJECT")
    p.add_argument("--engine", default="claude")
    a = p.parse_args()
    if a.action == "list":
        for x in call("projects"): print(x["id"], x["status"], x["name"], len(x["versions"]))
        sys.exit()
    if a.action == "new": view = call("projects", {"idea": " ".join(a.words), "engine": a.engine})
    elif a.action == "change": view = call(f"projects/{a.words[0]}/change", {"idea": " ".join(a.words[1:]), "engine": a.engine})
    else: view = call("projects/" + a.words[0])
    print(view["id"], flush=True)
    began, shown = time.time(), 0
    while True:
        view = call("projects/" + view["id"])
        for s in view["steps"][shown:]: print(f"{time.time() - began:5.0f}s  {s}", flush=True)
        shown = len(view["steps"])
        if view["status"] != "building": break
        time.sleep(1)
    if view["error"]: sys.exit(view["error"])
    v = view["versions"][-1]
    print(f"{time.time() - began:.0f}s  {view['name']} v{v['n']}: {v['about']}")
