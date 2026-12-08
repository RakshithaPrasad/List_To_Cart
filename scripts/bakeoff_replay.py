"""Replays a finished bake-off run through the CURRENT Match + Recommend code, with no Read or Understand calls.

Each variant's saved parsed lines (outputs/<variant>/<list>.json "lines") go through match_recommend.process
again (A spelling only, the others spelling + meaning; embeddings come from the cache, a new text costs one
free-tier call). The result is a new run folder that bakeoff_score.py scores like any other. Use it to see what a
Match, Recommend, catalog or threshold change does before paying for a rerun. It is not a substitute for the
rerun: Read and Understand are frozen at the old run's outputs.

  /usr/bin/python3 -I scripts/bakeoff_replay.py tuning1                 # -> data/bakeoff/tuning1-replay
  /usr/bin/python3 -I scripts/bakeoff_replay.py tuning1 --out my-name
"""
import argparse, datetime, json, os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import bakeoff_run as br     # noqa: E402  (match_stage, fingerprint; importing calls nothing)

ap = argparse.ArgumentParser()
ap.add_argument("run_id")
ap.add_argument("--out", default="")
a = ap.parse_args()
src = os.path.join(br.OUT, a.run_id)
out_id = a.out or a.run_id + "-replay"
dst = os.path.join(br.OUT, out_id)
if os.path.exists(dst):
    shutil.rmtree(dst)          # a replay is cheap and always rebuilt from its source run
meta = json.load(open(os.path.join(src, "meta.json")))
meta.update(run_id=out_id, replay_of=a.run_id, fingerprint=br.fingerprint(),
            started=datetime.datetime.now().isoformat(timespec="seconds"))
for v in meta["variants"]:
    os.makedirs(os.path.join(dst, "outputs", v))
    for f in sorted(os.listdir(os.path.join(src, "outputs", v))):
        o = json.load(open(os.path.join(src, "outputs", v, f)))
        if o.get("lines"):          # also redoes a list whose run failed in Match (its lines were saved)
            m = br.match_stage(o["lines"], meaning=v not in ("A", "A-typed", "SELFTEST"))
            o["rows"] = m["rows"]
            if o.get("error"):
                o["error_in_run"], o["error"] = o["error"], None
        json.dump(o, open(os.path.join(dst, "outputs", v, f), "w"), ensure_ascii=False, indent=1)
json.dump(meta, open(os.path.join(dst, "meta.json"), "w"), indent=1)
print(f"replayed {a.run_id} -> {out_id}; score it with: /usr/bin/python3 -I scripts/bakeoff_score.py {out_id}")
