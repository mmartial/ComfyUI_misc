#!/usr/bin/env python3
"""Remove the ComfyUI workflow from PNG metadata, keeping everything else.

Works at the PNG chunk level (stdlib only, no Pillow): the text chunk(s) whose
keyword is "workflow" are dropped; all other chunks -- including the A1111
"parameters" chunk and the image data -- are copied byte-for-byte, so the image
is not re-encoded.

Usage:
    png_strip_workflow.py image.png [more.png ...]          # writes image_noworkflow.png
    png_strip_workflow.py --in-place image.png              # overwrite the original
    png_strip_workflow.py --also-prompt image.png           # also drop the ComfyUI "prompt" (API graph) chunk
    png_strip_workflow.py --list image.png                  # only show text chunks and sizes
    png_strip_workflow.py --analyze image.png               # explain what takes space in the workflow
"""

import argparse
import hashlib
import json
import struct
import sys
import zlib
from collections import Counter, defaultdict
from pathlib import Path

PNG_SIG = b"\x89PNG\r\n\x1a\n"
TEXT_CHUNKS = (b"tEXt", b"iTXt", b"zTXt")


def iter_chunks(data):
    if not data.startswith(PNG_SIG):
        raise ValueError("not a PNG file")
    pos = len(PNG_SIG)
    while pos < len(data):
        if pos + 8 > len(data):
            raise ValueError("truncated chunk header")
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            raise ValueError(f"truncated {ctype!r} chunk")
        yield ctype, data[pos + 8:pos + 8 + length], data[pos:end]
        pos = end
        if ctype == b"IEND":
            break


def text_keyword(ctype, body):
    if ctype in TEXT_CHUNKS:
        return body.split(b"\0", 1)[0].decode("latin-1")
    return None


def text_value(ctype, body):
    """Decode the text of a tEXt / zTXt / iTXt chunk."""
    _key, rest = body.split(b"\0", 1)
    if ctype == b"tEXt":
        return rest.decode("latin-1")
    if ctype == b"zTXt":
        return zlib.decompress(rest[1:]).decode("latin-1")
    # iTXt: flag, method, language\0, translated keyword\0, text
    flag = rest[0]
    _lang, rest = rest[2:].split(b"\0", 1)
    _tkey, text = rest.split(b"\0", 1)
    return (zlib.decompress(text) if flag else text).decode("utf-8")


# ---------------------------------------------------------------- analysis

def jsize(obj):
    # Compact size, so the parts add up regardless of how the file was written.
    return len(json.dumps(obj, separators=(",", ":")).encode("utf-8"))


def fmt(n):
    return f"{n / 1024:,.1f} KB" if n < 1024 * 1024 else f"{n / 1024 / 1024:,.2f} MB"


def pct(n, total):
    return f"{100 * n / total:5.1f}%" if total else "  -  "


def preview(s, width=70):
    s = " ".join(s.split())
    return s if len(s) <= width else s[:width - 1] + "…"


def node_label(node):
    title = node.get("title")
    t = node.get("type", "?")
    return f"#{node.get('id')} {t}" + (f" \"{title}\"" if title and title != t else "")


def walk_strings(obj, path, out):
    if isinstance(obj, str):
        out.append((path, obj))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            walk_strings(v, f"{path}.{k}", out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            walk_strings(v, f"{path}[{i}]", out)


def analyze_workflow(raw, top):
    wf = json.loads(raw)
    stored = len(raw.encode("utf-8"))
    total = compact = jsize(wf)  # percentages below are of the compact size
    subgraphs = (wf.get("definitions") or {}).get("subgraphs") or []
    sg_by_id = {s.get("id"): s for s in subgraphs}

    print(f"\n=== workflow: {fmt(stored)} ({stored:,} bytes) ===")
    print(f"  root nodes: {len(wf.get('nodes', []))}, subgraph definitions: {len(subgraphs)}")
    print(f"  whitespace overhead (vs. compact JSON): {fmt(stored - compact)} ({pct(stored - compact, stored).strip()})")

    print("\n-- Top-level sections")
    for k, v in sorted(wf.items(), key=lambda kv: -jsize(kv[1])):
        n = jsize(v)
        if n >= 1024:
            print(f"  {fmt(n):>10} {pct(n, total)}  {k}")

    # All nodes, root and inside subgraphs, with their location.
    nodes = [("root", n) for n in wf.get("nodes", [])]
    for s in subgraphs:
        nodes += [(f"subgraph '{s.get('name')}'", n) for n in s.get("nodes", [])]

    by_type = defaultdict(lambda: [0, 0, 0])  # count, bytes, max
    by_field = Counter()
    for _, n in nodes:
        size = jsize(n)
        t = n.get("type", "?")
        if t in sg_by_id:
            t = f"<subgraph instance: {sg_by_id[t].get('name')}>"
        e = by_type[t]
        e[0] += 1
        e[1] += size
        e[2] = max(e[2], size)
        for k, v in n.items():
            by_field[k] += jsize(v)

    print(f"\n-- Bytes per node field (all {len(nodes)} nodes, root + subgraphs)")
    for k, n in by_field.most_common(top):
        print(f"  {fmt(n):>10} {pct(n, total)}  {k}")

    print(f"\n-- Node types by total size (top {top})")
    print(f"  {'total':>10} {'share':>6} {'count':>5} {'largest':>10}  type")
    for t, (c, n, mx) in sorted(by_type.items(), key=lambda kv: -kv[1][1])[:top]:
        print(f"  {fmt(n):>10} {pct(n, total)} {c:>5} {fmt(mx):>10}  {t}")

    print(f"\n-- Largest individual nodes (top {top})")
    for loc, n in sorted(nodes, key=lambda ln: -jsize(ln[1]))[:top]:
        size = jsize(n)
        big = sorted(((k, jsize(v)) for k, v in n.items()), key=lambda kv: -kv[1])[:3]
        parts = ", ".join(f"{k} {fmt(s)}" for k, s in big)
        print(f"  {fmt(size):>10} {pct(size, total)}  {node_label(n)}  [{loc}]\n{'':20}{parts}")

    if subgraphs:
        uses = Counter()
        for _, n in nodes:
            if n.get("type") in sg_by_id:
                uses[n["type"]] += 1
        by_name = defaultdict(lambda: [0, 0, 0, 0])  # definitions, bytes, inner nodes, instances
        for s in subgraphs:
            e = by_name[s.get("name")]
            e[0] += 1
            e[1] += jsize(s)
            e[2] += len(s.get("nodes", []))
            e[3] += uses[s.get("id")]
        print(f"\n-- Subgraph definitions grouped by name (top {top})")
        print(f"  {'total':>10} {'share':>6} {'defs':>4} {'uses':>4} {'nodes':>5}  name")
        for name, (c, n, inner, u) in sorted(by_name.items(), key=lambda kv: -kv[1][1])[:top]:
            print(f"  {fmt(n):>10} {pct(n, total)} {c:>4} {u:>4} {inner:>5}  {name}")
        dup = sum(n - n // c for c, n, _, _ in by_name.values() if c > 1)
        if dup:
            print(f"  -> same-name subgraphs defined more than once: ~{fmt(dup)} in extra copies"
                  " (copy/paste of a subgraph node creates a new definition)")

    # Large strings, embedded data and repeated text.
    strings = []
    walk_strings(wf, "", strings)
    data_uris = [(p, s) for p, s in strings if s.startswith("data:")]
    if data_uris:
        n = sum(len(s) for _, s in data_uris)
        print(f"\n-- Embedded data URIs (base64 images etc.): {len(data_uris)}, {fmt(n)} {pct(n, total).strip()}")
        for p, s in sorted(data_uris, key=lambda ps: -len(ps[1]))[:top]:
            print(f"  {fmt(len(s)):>10}  {s[:s.find(',')][:40]}  at {p}")

    groups = defaultdict(list)
    for p, s in strings:
        if len(s) >= 1024 and not s.startswith("data:"):
            groups[hashlib.sha1(s.encode("utf-8")).hexdigest()].append((p, s))
    if groups:
        rows = sorted(groups.values(), key=lambda g: -len(g[0][1]) * len(g))
        n = sum(len(g[0][1]) * len(g) for g in rows)
        print(f"\n-- Long text values (>= 1 KB): {sum(len(g) for g in rows)} occurrences, {fmt(n)} {pct(n, total).strip()}")
        print(f"  {'total':>10} {'each':>10} {'x':>3}  text / first location")
        for g in rows[:top]:
            s = g[0][1]
            print(f"  {fmt(len(s) * len(g)):>10} {fmt(len(s)):>10} {len(g):>3}  {preview(s)}\n{'':30}at {g[0][0]}")

    named = by_field.get("widgets_values_named", 0)
    if named:
        print(f"\nNote: 'widgets_values_named' ({fmt(named)}) repeats every widget value a second time"
              " by name (written by the ComfyUI frontend itself), so long prompt text is stored twice per node.")


def process(path, drop, in_place, list_only, analyze=False, top=15):
    if analyze:
        found = False
        for ctype, body, _ in iter_chunks(path.read_bytes()):
            if text_keyword(ctype, body) == "workflow":
                found = True
                analyze_workflow(text_value(ctype, body), top)
        if not found:
            print(f"{path}: no workflow chunk")
        return True

    data = path.read_bytes()
    kept, removed = [], []
    for ctype, body, raw in iter_chunks(data):
        key = text_keyword(ctype, body)
        if list_only:
            if key is not None:
                print(f"  {ctype.decode()} {key!r}: {len(body):,} bytes")
            continue
        if key is not None and key.lower() in drop:
            removed.append((key, len(body)))
        else:
            kept.append(raw)

    if list_only:
        return True
    if not removed:
        print(f"{path}: no {'/'.join(sorted(drop))} chunk found, nothing to do")
        return True

    out = PNG_SIG + b"".join(kept)
    # Sanity check: re-parse the result and verify CRCs.
    for ctype, body, raw in iter_chunks(out):
        if zlib.crc32(ctype + body) & 0xFFFFFFFF != struct.unpack(">I", raw[-4:])[0]:
            raise ValueError(f"CRC mismatch in {ctype!r} after rewrite")

    dest = path if in_place else path.with_name(f"{path.stem}_noworkflow{path.suffix}")
    tmp = dest.with_name(dest.name + ".tmp")
    tmp.write_bytes(out)
    tmp.replace(dest)

    desc = ", ".join(f"{k} ({n:,} bytes)" for k, n in removed)
    print(f"{path} -> {dest}\n  removed: {desc}\n  size: {len(data):,} -> {len(out):,} bytes")
    return True


def main():
    ap = argparse.ArgumentParser(description="Strip the ComfyUI workflow from PNG metadata (keeps A1111 'parameters').")
    ap.add_argument("files", nargs="+", type=Path)
    ap.add_argument("--in-place", action="store_true", help="overwrite the input file instead of writing *_noworkflow.png")
    ap.add_argument("--also-prompt", action="store_true", help="also remove the ComfyUI 'prompt' (API format) chunk")
    ap.add_argument("--list", action="store_true", help="only list text chunks, do not modify anything")
    ap.add_argument("--analyze", action="store_true", help="report what takes space in the workflow, do not modify anything")
    ap.add_argument("--top", type=int, default=15, help="rows per section in --analyze (default 15)")
    args = ap.parse_args()

    drop = {"workflow"} | ({"prompt"} if args.also_prompt else set())
    ok = True
    for f in args.files:
        if args.list or args.analyze:
            print(f"{f}:")
        try:
            process(f, drop, args.in_place, args.list, args.analyze, args.top)
        except (OSError, ValueError) as e:
            print(f"{f}: ERROR: {e}", file=sys.stderr)
            ok = False
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
