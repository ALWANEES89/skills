#!/usr/bin/env python3
"""أداة إدارة مكتبة السكيلات — Skills library manager.

الأوامر:
  add <folder|zip> [--version X.Y.Z]   يضيف سكيل (أو يحدّثها) ويسجّلها في marketplace.json و README
  check                                 يتحقق من كل السكيلات (الاسم، الوصف، الأسرار)
  build                                 يبني dist/<name>.zip لكل سكيل (للرفع في claude.ai)
  catalog                               يعيد كتابة جدول السكيلات في README.md
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MARKETPLACE = ROOT / ".claude-plugin" / "marketplace.json"
PLUGINS = ROOT / "plugins"
DIST = ROOT / "dist"
README = ROOT / "README.md"
OWNER = "ALWANEES89"
REPO = "skills"
DOWNLOAD_BASE = f"https://github.com/{OWNER}/{REPO}/releases/latest/download"

NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_NAME = 64
MAX_DESC = 200  # حد claude.ai
SKIP_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini", "__pycache__", ".git"}

SECRET_PATTERNS = [
    (re.compile(r"sk-ant-[A-Za-z0-9_\-]{20,}"), "Anthropic API key"),
    (re.compile(r"sk-[A-Za-z0-9]{32,}"), "OpenAI-style API key"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9]{30,}"), "GitHub token"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{30,}"), "GitHub token"),
    (re.compile(r"AKIA[0-9A-Z]{16}"), "AWS access key"),
    (re.compile(r"AIza[0-9A-Za-z_\-]{35}"), "Google API key"),
    (re.compile(r"xox[baprs]-[A-Za-z0-9\-]{10,}"), "Slack token"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "Private key"),
    (re.compile(r"(?i)(api[_-]?key|secret|password|token)\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"), "Hard-coded secret"),
]


def die(msg: str) -> None:
    print(f"✖ {msg}", file=sys.stderr)
    sys.exit(1)


def parse_frontmatter(skill_md: Path) -> dict:
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^﻿?---\s*\n(.*?)\n---\s*(\n|$)", text, re.S)
    if not m:
        die(f"{skill_md}: ما فيه frontmatter (لازم يبدأ الملف بـ --- )")
    data: dict[str, str] = {}
    key = None
    for line in m.group(1).splitlines():
        km = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", line)
        if km:
            key = km.group(1)
            data[key] = km.group(2).strip()
        elif key and line.startswith((" ", "\t")):
            data[key] = (data[key] + " " + line.strip()).strip()
    for k, v in data.items():
        if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
            data[k] = v[1:-1]
        if v in (">", "|", ">-", "|-"):
            data[k] = ""
    return data


def validate_skill(skill_dir: Path) -> tuple[list[str], dict]:
    errors: list[str] = []
    skill_md = skill_dir / "SKILL.md"
    if not skill_md.is_file():
        return [f"{skill_dir}: ما فيه SKILL.md"], {}
    fm = parse_frontmatter(skill_md)
    name, desc = fm.get("name", ""), fm.get("description", "")
    if not name:
        errors.append("الحقل name ناقص")
    elif not NAME_RE.match(name) or len(name) > MAX_NAME:
        errors.append(f"الاسم '{name}' لازم يكون إنجليزي صغير بشرطات (مثل my-skill) وأقل من {MAX_NAME} حرف")
    elif "claude" in name or "anthropic" in name:
        errors.append(f"الاسم '{name}' ما يصير يحتوي claude أو anthropic")
    if not desc:
        errors.append("الحقل description ناقص")
    elif len(desc) > MAX_DESC:
        errors.append(f"الوصف طوله {len(desc)} حرف — claude.ai يقبل {MAX_DESC} كحد أقصى")
    errors += scan_secrets(skill_dir)
    return errors, fm


def scan_secrets(folder: Path) -> list[str]:
    hits = []
    for f in folder.rglob("*"):
        if not f.is_file() or f.stat().st_size > 2_000_000:
            continue
        try:
            text = f.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f"⚠ احتمال سر مكشوف ({label}) في {f.relative_to(folder.parent)}")
    return hits


def load_marketplace() -> dict:
    return json.loads(MARKETPLACE.read_text(encoding="utf-8"))


def save_marketplace(data: dict) -> None:
    data["plugins"].sort(key=lambda p: p["name"])
    MARKETPLACE.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def find_skill_root(src: Path) -> Path:
    if (src / "SKILL.md").is_file():
        return src
    found = sorted(src.rglob("SKILL.md"), key=lambda p: len(p.parts))
    if not found:
        die(f"ما لقيت SKILL.md داخل {src}")
    if len(found) > 1 and len(found[0].parts) == len(found[1].parts):
        die("فيه أكثر من SKILL.md — أضف كل سكيل بروحها")
    return found[0].parent


def bump(version: str) -> str:
    parts = (version.split(".") + ["0", "0", "0"])[:3]
    try:
        major, minor, patch = (int(p) for p in parts)
    except ValueError:
        return "1.0.0"
    return f"{major}.{minor}.{patch + 1}"


def cmd_add(args) -> None:
    src = Path(args.path).expanduser().resolve()
    if not src.exists():
        die(f"المسار غير موجود: {src}")
    tmp = None
    if src.is_file() and src.suffix.lower() == ".zip":
        tmp = Path(tempfile.mkdtemp())
        with zipfile.ZipFile(src) as z:
            for member in z.namelist():
                target = (tmp / member).resolve()
                if not str(target).startswith(str(tmp)):
                    die(f"ملف ZIP فيه مسار غير آمن: {member}")
            z.extractall(tmp)
        src = tmp
    skill_root = find_skill_root(src)
    errors, fm = validate_skill(skill_root)
    if errors:
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        die("صلّح الأخطاء فوق وجرب مرة ثانية")

    name, desc = fm["name"], fm["description"]
    plugin_dir = PLUGINS / name
    dest = plugin_dir / "skills" / name
    existed = dest.exists()
    if existed:
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(skill_root, dest, ignore=shutil.ignore_patterns(*SKIP_NAMES))

    mp = load_marketplace()
    entry = next((p for p in mp["plugins"] if p["name"] == name), None)
    old_version = entry.get("version", "1.0.0") if entry else None
    version = args.version or (bump(old_version) if entry else "1.0.0")

    manifest_dir = plugin_dir / ".claude-plugin"
    manifest_dir.mkdir(parents=True, exist_ok=True)
    manifest = {
        "name": name,
        "description": desc,
        "version": version,
        "author": {"name": OWNER, "url": f"https://github.com/{OWNER}"},
    }
    (manifest_dir / "plugin.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    new_entry = {"name": name, "source": f"./plugins/{name}", "description": desc, "version": version}
    if entry:
        entry.update(new_entry)
    else:
        mp["plugins"].append(new_entry)
    save_marketplace(mp)
    write_catalog()
    if tmp:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"✔ {'تحدّثت' if existed else 'انضافت'} السكيل: {name} (v{version})")
    print(f"  رابط التحميل بعد الرفع: {DOWNLOAD_BASE}/{name}.zip")


def all_skill_dirs() -> list[Path]:
    return sorted(p for p in PLUGINS.glob("*/skills/*") if p.is_dir())


def cmd_check(_args) -> None:
    mp = load_marketplace()
    names = {p["name"] for p in mp["plugins"]}
    problems = 0
    for d in all_skill_dirs():
        errors, fm = validate_skill(d)
        if fm and fm.get("name") != d.name:
            errors.append(f"اسم المجلد '{d.name}' لازم يطابق name في SKILL.md")
        if d.name not in names:
            errors.append("السكيل مو مسجلة في marketplace.json (استخدم add)")
        for e in errors:
            print(f"✖ {d.name}: {e}")
        problems += len(errors)
    for n in names:
        if not (PLUGINS / n / "skills" / n / "SKILL.md").is_file():
            print(f"✖ {n}: مسجلة في marketplace.json لكن ملفاتها ناقصة")
            problems += 1
    if problems:
        die(f"{problems} مشكلة")
    print(f"✔ كل شي سليم ({len(names)} سكيل)")


def cmd_build(_args) -> None:
    if DIST.exists():
        shutil.rmtree(DIST)
    DIST.mkdir()
    for d in all_skill_dirs():
        out = DIST / f"{d.name}.zip"
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
            for f in sorted(d.rglob("*")):
                if f.is_file() and not (set(f.relative_to(d).parts) & SKIP_NAMES):
                    # مجلد السكيل نفسه لازم يكون أول شي داخل الـZIP
                    z.write(f, Path(d.name) / f.relative_to(d))
        print(f"✔ {out.relative_to(ROOT)}")


def write_catalog() -> None:
    mp = load_marketplace()
    rows = ["| السكيل | الوصف | الإصدار | تحميل |", "|---|---|---|---|"]
    for p in mp["plugins"]:
        desc = p.get("description", "").replace("|", "\\|")
        rows.append(
            f"| `{p['name']}` | {desc} | {p.get('version', '')} | [ZIP]({DOWNLOAD_BASE}/{p['name']}.zip) |"
        )
    if len(rows) == 2:
        rows = ["_ما في سكيلات للحين — قريباً إن شاء الله._"]
    else:
        rows += ["", "**تركيب سريع في Claude Code (خطوة وحدة):**", "", "```"]
        rows += [f"/plugin install {p['name']} --marketplace {OWNER}/{REPO}" for p in mp["plugins"]]
        rows += ["```"]
    block = "<!-- CATALOG:START -->\n" + "\n".join(rows) + "\n<!-- CATALOG:END -->"
    text = README.read_text(encoding="utf-8")
    text = re.sub(r"<!-- CATALOG:START -->.*?<!-- CATALOG:END -->", lambda _m: block, text, flags=re.S)
    README.write_text(text, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add")
    a.add_argument("path")
    a.add_argument("--version")
    a.set_defaults(func=cmd_add)
    sub.add_parser("check").set_defaults(func=cmd_check)
    sub.add_parser("build").set_defaults(func=cmd_build)
    sub.add_parser("catalog").set_defaults(func=lambda _a: (write_catalog(), print("✔ README محدّث")))
    args = ap.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
