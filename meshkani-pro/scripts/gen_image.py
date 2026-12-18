#!/usr/bin/env python3
"""Generate (or edit) one image through the OpenRouter Images API.

  gen_image.py --kind post|story|object --prompt-file P --out raw.png [--ref prev.png] [--model M]

Writes the raw model image to --out and a sidecar <out>.json with the model,
parameters, prompt hash, usage and reported cost. Reads OPENROUTER_API_KEY from
the environment and never prints it.
"""
import argparse
import base64
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cost_ledger

CONFIG = json.loads((Path(__file__).resolve().parent.parent / "config.json").read_text())
IMG = CONFIG["images"]


def call(body, timeout=300):
    req = urllib.request.Request(
        IMG["endpoint"],
        data=json.dumps(body).encode(),
        headers={
            "Authorization": "Bearer " + os.environ["OPENROUTER_API_KEY"],
            "Content-Type": "application/json",
            "HTTP-Referer": "https://www.instagram.com/meshkani.pro/",
            "X-Title": "meshkani.pro publisher",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read())


def data_url(path):
    mime = "image/png" if path.suffix.lower() == ".png" else "image/jpeg"
    return f"data:{mime};base64," + base64.b64encode(path.read_bytes()).decode()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", choices=["post", "story", "object", "sheet", "board", "board4", "postboard", "storyboard3"], required=True)
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ref", action="append", default=[], help="reference/edit-source image")
    ap.add_argument("--model", default=IMG["primary_model"])
    ap.add_argument("--quality", default=IMG["quality"])
    # image budget (user rule 2026-11-01, repeated): every image a post/story/reel needs comes from ONE sheet, at most
    # TWO, then cropped. The ledger counts calls per package; a third call is refused unless --override-reason.
    ap.add_argument("--ledger", default=os.environ.get("IMG_LEDGER", ""),
                    help="image-call counter of ONE package; default work/ledgers/image_<content>.jsonl, else next to --out")
    ap.add_argument("--max-calls", type=int, default=2)
    ap.add_argument("--override-reason", default="")
    ap.add_argument("--cost-ledger", default=os.environ.get("COST_LEDGER", "work/cost_ledger.jsonl"))
    ap.add_argument("--content", default=os.environ.get("CONTENT_ID", ""))
    ap.add_argument("--run", default=os.environ.get("RUN_ID", ""))
    ap.add_argument("--stage", default="image")
    ap.add_argument("--reason", default="", help="why this image call is needed; a colour or type change is refused")
    args = ap.parse_args()

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("OPENROUTER_API_KEY is not set in this environment.", file=sys.stderr)
        return 5

    ledger = Path(args.ledger) if args.ledger else (Path("work/ledgers") / f"image_{args.content}.jsonl" if args.content
                                                    else Path(args.out).parent / "image_ledger.jsonl")
    ledger.parent.mkdir(parents=True, exist_ok=True)
    args.ledger = str(ledger)
    used_calls = len(ledger.read_text().splitlines()) if ledger.exists() else 0
    if used_calls >= args.max_calls and not args.override_reason:
        print(f"image budget: {used_calls} generation calls already in {ledger} (max {args.max_calls}). Put every "
              "image of this package in one sheet (--kind board/postboard/storyboard3) and crop it; pass "
              "--override-reason only for a logged exception.", file=sys.stderr)
        return 7

    allowed, why = cost_ledger.regen_check(cost_ledger.read(args.cost_ledger), args.content or "shared", args.reason)
    if not allowed:
        print(why, file=sys.stderr)
        return 8

    prompt = Path(args.prompt_file).read_text()
    spec = IMG[args.kind]
    if spec.get("background") == "transparent" and args.model == IMG["primary_model"] and IMG.get("transparent_model"):
        args.model = IMG["transparent_model"]   # Seedream has no transparent background (user rule 2026-12-11)
    base = {"model": args.model, "prompt": prompt, "n": 1, "quality": args.quality,
            "output_format": "png"}
    if spec.get("background"):          # reel cut-outs: transparent PNG
        base["background"] = spec["background"]
    if args.ref:
        base["input_references"] = [
            {"type": "image_url", "image_url": {"url": data_url(Path(p))}} for p in args.ref]

    # Exact pixel size first; if the provider rejects it, fall back to the
    # nearest supported aspect ratio (finalize.py crops to the exact ratio).
    attempts = [dict(base, size=spec["request_size"]),
                dict(base, aspect_ratio=spec["fallback_aspect_ratio"])]
    last_err = None
    resp = used = None
    tries = 0

    def log(outcome, basis, amount=None, request_id=None, note=""):
        cost_ledger.add(args.cost_ledger, "openrouter", args.model, args.stage, args.run, args.content, tries, request_id,
                        "image", 1, basis, outcome, amount, "USD", note)

    for body in attempts:
        for retry in range(3):
            tries += 1
            try:
                resp, used = call(body), body
                break
            except urllib.error.HTTPError as e:
                detail = e.read().decode(errors="replace")[:600]
                last_err = f"HTTP {e.code}: {detail}"
                log("error", "unknown", note=f"HTTP {e.code}")
                if e.code in (429, 500, 502, 503, 524, 529):
                    time.sleep(10 * (retry + 1))
                    continue
                break
            except (urllib.error.URLError, TimeoutError) as e:
                last_err = f"network: {e}"
                log("error", "unknown", note="network error, charge not known")
                time.sleep(10 * (retry + 1))
        if resp:
            break
    if not resp:
        print(json.dumps({"ok": False, "error": last_err}, ensure_ascii=False))
        return 1

    item = resp["data"][0]
    raw = base64.b64decode(item["b64_json"])
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(raw)
    meta = {
        "ok": True,
        "file": str(out),
        "model": used["model"],
        "params": {k: v for k, v in used.items() if k not in ("prompt", "input_references")},
        "references": args.ref,
        "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
        "media_type": item.get("media_type"),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "usage": resp.get("usage"),
        "cost_usd": (resp.get("usage") or {}).get("cost"),
        "created": resp.get("created"),
    }
    Path(str(out) + ".json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    if meta["cost_usd"] is None:
        log("ok", "unknown", request_id=resp.get("id") or meta["sha256"][:24], note=args.reason or args.kind)
    else:
        log("ok", "billed", meta["cost_usd"], resp.get("id") or meta["sha256"][:24], args.reason or args.kind)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a") as fh:
        fh.write(json.dumps({"out": str(out), "kind": args.kind, "cost_usd": meta["cost_usd"], "override": args.override_reason}, ensure_ascii=False) + "\n")
    print(json.dumps(meta, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
