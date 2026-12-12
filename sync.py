# -*- coding: utf-8 -*-
"""把仓库里的 skills 同步到本地 Agent skills 目录，并校验哈希一致。

用法：
    python sync.py                # 默认同步到 %LOCALAPPDATA%\\hermes\\skills\\productivity
    python sync.py --dest <目录>   # 自定义目标
    python sync.py --check        # 只比对，不写入
"""
import argparse
import hashlib
import os
import shutil
import sys

SKILLS = ("现场咨询运营分析报表", "网电咨询运营分析报表")
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "skills")
SKIP = {"__pycache__", ".pyc", ".git"}


def default_dest():
    base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "hermes", "skills", "productivity")


def digest(root):
    """目录内所有文件的 sha256，按相对路径排序。

    哈希前把 CRLF 统一成 LF：git 检出会按 autocrlf 转换行尾，
    直接按原始字节比会把「只是换行符不同」误报成内容不一致。
    """
    out = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP]
        for f in sorted(fn):
            if f.endswith(".pyc"):
                continue
            p = os.path.join(dp, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            raw = open(p, "rb").read().replace(b"\r\n", b"\n")
            out[rel] = hashlib.sha256(raw).hexdigest()[:16]
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dest")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    dest = a.dest or default_dest()

    ok = True
    for name in SKILLS:
        src = os.path.join(REPO, name)
        dst = os.path.join(dest, name)
        if not os.path.isdir(src):
            print(f"[跳过] 仓库里没有 {name}")
            continue
        a_map = digest(src)
        b_map = digest(dst) if os.path.isdir(dst) else {}
        diff = sorted(set(a_map) ^ set(b_map)) + \
               sorted(k for k in set(a_map) & set(b_map) if a_map[k] != b_map[k])
        if a.check:
            print(f"{name}: {'一致' if not diff else '不一致 ' + str(len(diff)) + ' 个文件'}")
            for d in diff[:10]:
                print("   ", d)
            ok = ok and not diff
            continue
        if diff:
            if os.path.isdir(dst):
                shutil.rmtree(dst, ignore_errors=True)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            print(f"{name}: 已同步，覆盖 {len(diff)} 个差异文件")
        else:
            print(f"{name}: 已是最新")
        after = digest(dst)
        same = after == a_map
        ok = ok and same
        print(f"   校验：{'一致' if same else '仍不一致'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
