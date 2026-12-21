"""Copy exported n8n workflows into the repo, replacing literal secrets with placeholders.

Literal (non-expression) values of HTTP headers / query params whose name looks secret
(key, token, secret, password, auth) are replaced with REDACTED. Credentials saved in n8n are
never in exports (only their id/name), so nothing else needs removing.
Usage: python3 sanitize.py <export_dir> <workflows_dir>
"""
import json, glob, os, re, sys

SECRET_NAME = re.compile(r"(?i)(key|token|secret|password|passwd|auth)")
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
for old in glob.glob(os.path.join(dst, "*.json")):
    os.remove(old)
redacted = 0
for f in sorted(glob.glob(os.path.join(src, "*.json"))):
    wf = json.load(open(f))
    for node in wf.get("nodes", []):
        p = node.get("parameters", {})
        for group in ("headerParameters", "queryParameters", "bodyParameters"):
            for item in p.get(group, {}).get("parameters", []):
                v = str(item.get("value", ""))
                if SECRET_NAME.search(str(item.get("name", ""))) and v and not v.startswith("="):
                    item["value"] = "REDACTED - re-enter in n8n"
                    redacted += 1
                    print(f"redacted: {wf.get('name')} / {node.get('name')} / {item.get('name')}")
    slug = re.sub(r"[^a-z0-9]+", "-", wf.get("name", "workflow").lower()).strip("-")
    out = os.path.join(dst, f"{slug}__{wf['id']}.json")
    with open(out, "w") as fh:
        json.dump(wf, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
print(f"{len(glob.glob(os.path.join(dst, '*.json')))} workflows written, {redacted} value(s) redacted")
