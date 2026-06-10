#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
半自动红旗扫描（第一层）—— 基于 John Ousterhout《软件设计哲学》14 个红旗信号。

用途：在第二层深度审查之前，做一次高召回、低精度的快速扫描，标出候选问题点。
本脚本只做机械启发式检测，输出"候选"，不做确认。确认留给审核员（第二层）。

检测项（均可正则可靠识别）：
  RF05 传递方法候选   —— return this.x(...) / return self.x(...) 式转发
  RF06 重复块候选     —— 连续 N 行的规范化代码块在文件内重复出现
  RF11 模糊名候选     —— 函数/方法名命中万能词（data/manage/process/handle...）
  RF14 通用容器候选   —— Pair/Tuple/std::pair/Map.Entry 掩盖语义
  TACT 战术痕迹       —— TODO/FIXME/HACK/XXX/WIP 注释堆积

用法:
  python scan_red_flags.py <path> [--lang auto] [--format md|json] [--min-repeat 5]

注意: 仅依赖 Python 标准库，跨平台。
"""

import argparse
import json
import os
import re
import sys
from collections import defaultdict

# ---- 语言按扩展名 ----
LANG_EXT = {
    'java':   ['.java'],
    'kotlin': ['.kt'],
    'csharp': ['.cs'],
    'cpp':    ['.cpp', '.cc', '.cxx', '.hpp', '.hh', '.h', '.c'],
    'ts':     ['.ts', '.tsx'],
    'js':     ['.js', '.jsx', '.mjs', '.cjs'],
    'go':     ['.go'],
    'py':     ['.py'],
    'rust':   ['.rs'],
    'php':    ['.php'],
    'ruby':   ['.rb'],
}

ALL_EXTS = sorted({ext for exts in LANG_EXT.values() for ext in exts})

IGNORE_DIRS = {
    'node_modules', '.git', '.hg', '.svn', 'dist', 'build', 'target',
    'vendor', '.idea', '.vscode', '__pycache__', 'out', 'bin', 'obj',
    '.next', '.nuxt', 'coverage', '.cache',
}
IGNORE_EXTS = {'.min.js', '.min.css', '.lock'}

# ---- 模糊词集合（RF11） ----
VAGUE_WORDS = {
    'data', 'info', 'information', 'datum',
    'manage', 'manager', 'management',
    'process', 'processor', 'processing',
    'handle', 'handler',
    'helper', 'helpers',
    'util', 'utils', 'utility',
    'temp', 'tmp',
    'object', 'thing', 'stuff',
    'manager', 'do', 'run', 'exec',
}

# ---- 规则 ----
# 每条: rf, name, regex, group(提取名所在的捕获组，None=不提取), vocab(若需词表过滤), hint
RULES = [
    {
        'rf': 'RF05', 'name': '传递方法候选',
        'regex': re.compile(r'\breturn\s+(?:self|this)\.[A-Za-z_][\w.]*\s*\('),
        'group': None, 'vocab': None, 'hint': '中',
        'desc': '方法体疑似仅把调用转发给底层同签名方法，检查类间责任是否混淆',
    },
    {
        'rf': 'RF11', 'name': '模糊函数名候选(def/func/fn)',
        'regex': re.compile(r'\b(?:def|func|fn|function|fun)\s+([A-Za-z_]\w*)'),
        'group': 1, 'vocab': VAGUE_WORDS, 'hint': '中',
        'desc': '函数名命中万能词，几乎不传递信息；难挑名常指向更深的设计问题',
    },
    {
        'rf': 'RF11', 'name': '模糊方法名候选(OOP)',
        'regex': re.compile(
            r'\b(?:public|private|protected|static|final|abstract|override|virtual|inline)'
            r'(?:\s+[A-Za-z_][\w<>\[\],\s]*?)?\s+([A-Za-z_]\w*)\s*\('),
        'group': 1, 'vocab': VAGUE_WORDS, 'hint': '中',
        'desc': '方法名命中万能词（manage/process/handle 等），考虑更精确的名',
    },
    {
        'rf': 'RF11', 'name': '模糊变量名候选(const/let/var/val)',
        'regex': re.compile(r'\b(?:const|let|var|val)\s+([A-Za-z_]\w*)\s*='),
        'group': 1, 'vocab': VAGUE_WORDS, 'hint': '低',
        'desc': '变量名命中万能词，补充单位/限定词更精确',
    },
    {
        'rf': 'RF14', 'name': '通用容器候选',
        'regex': re.compile(r'\b(?:Pair|Tuple|std::pair|std::tuple|Map\.Entry|AbstractMap\.SimpleEntry)\s*(?:<|\[|\()'),
        'group': None, 'vocab': None, 'hint': '中',
        'desc': '通用容器(Pair/Tuple)掩盖元素语义，考虑定义专用结构并用有意义字段名',
    },
    {
        'rf': 'TACT', 'name': '战术痕迹',
        'regex': re.compile(r'\b(TODO|FIXME|HACK|XXX|WIP)\b'),
        'group': None, 'vocab': None, 'hint': '低',
        'desc': '战术编程痕迹堆积处常是设计负债区，值得战略性偿还',
    },
]


def detect_lang(path):
    """按扩展名识别语言，返回语言名或 None。"""
    ext = os.path.splitext(path)[1].lower()
    for lang, exts in LANG_EXT.items():
        if ext in exts:
            return lang
    return None


def iter_source_files(root, lang_filter):
    """递归遍历源码文件，跳过忽略目录。"""
    if os.path.isfile(root):
        yield root
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in IGNORE_DIRS]
        for fn in filenames:
            if os.path.splitext(fn)[1].lower() in IGNORE_EXTS:
                continue
            full = os.path.join(dirpath, fn)
            lang = detect_lang(full)
            if lang is None:
                continue
            if lang_filter and lang_filter != 'auto' and lang != lang_filter:
                continue
            yield full


def scan_line_rules(lines, lang):
    """逐行跑规则，返回 findings 列表。"""
    findings = []
    for i, line in enumerate(lines, start=1):
        for rule in RULES:
            m = rule['regex'].search(line)
            if not m:
                continue
            if rule['vocab'] is not None and rule['group'] is not None:
                token = m.group(rule['group'])
                if token not in rule['vocab']:
                    continue
            findings.append({
                'line': i,
                'rf': rule['rf'],
                'name': rule['name'],
                'hint': rule['hint'],
                'desc': rule['desc'],
                'evidence': line.strip()[:160],
            })
    return findings


def scan_duplicate_blocks(lines, min_repeat=5):
    """检测连续 min_repeat 行的规范化块在文件内重复出现 (RF06)。
    规范化：去首尾空白、剔除纯空白行与单行注释行。"""
    norm = []
    for ln in lines:
        s = ln.strip()
        if not s:
            continue
        if s.startswith(('//', '#', '*')) or s.startswith('/*'):
            continue
        norm.append(s)
    if len(norm) < min_repeat * 2:
        return []

    counts = defaultdict(list)
    for i in range(len(norm) - min_repeat + 1):
        block = '\n'.join(norm[i:i + min_repeat])
        key = block
        counts[key].append(i)

    seen_blocks = set()
    dup_hits = []
    # 用原文行号近似定位：找第一个出现该规范块的原始区间
    for block, starts in counts.items():
        if len(starts) < 2 or block in seen_blocks:
            continue
        seen_blocks.add(block)
        # 映射回原始行号（取首次出现的起始行）
        first_norm_idx = starts[0]
        orig_line = _norm_idx_to_line(lines, first_norm_idx)
        dup_hits.append({
            'line': orig_line,
            'rf': 'RF06',
            'name': '重复块候选',
            'hint': '中',
            'desc': f'连续 ≥{min_repeat} 行的代码块在文件内重复 {len(starts)} 处，考虑抽取更深的通用模块',
            'evidence': block.split('\n')[0][:160],
        })
    # 邻近去重：滑动窗口会在同一重复区产生多个重叠候选，合并行号差 < min_repeat 的相邻项
    dup_hits.sort(key=lambda d: d['line'])
    dedup = []
    for h in dup_hits:
        if dedup and h['line'] - dedup[-1]['line'] < min_repeat:
            continue
        dedup.append(h)
    return dedup


def _norm_idx_to_line(lines, norm_idx):
    """把规范化序列的索引映射回原始文件行号（近似）。"""
    count = -1
    for i, ln in enumerate(lines, start=1):
        s = ln.strip()
        if not s or s.startswith(('//', '#', '*')) or s.startswith('/*'):
            continue
        count += 1
        if count == norm_idx:
            return i
    return 1


def scan_file(path, lang, min_repeat):
    try:
        with open(path, 'r', encoding='utf-8', errors='replace') as f:
            lines = f.readlines()
    except (OSError, UnicodeDecodeError):
        return []
    findings = scan_line_rules(lines, lang)
    findings.extend(scan_duplicate_blocks(lines, min_repeat))
    for fd in findings:
        fd['file'] = path.replace('\\', '/')
        fd['lang'] = lang
    return findings


def severity_rank(hint):
    return {'高': 0, '中': 1, '低': 2}.get(hint, 3)


def render_markdown(findings):
    findings.sort(key=lambda d: (severity_rank(d['hint']), d['rf'], d['file']))
    out = []
    out.append('# 第一层红旗扫描候选清单\n')
    out.append('> 本清单为机械启发式的**候选**，需第二层深度审查确认。空段表示无候选。\n')
    by_rf = defaultdict(list)
    for fd in findings:
        by_rf[fd['rf']].append(fd)
    order = ['RF05', 'RF06', 'RF11', 'RF14', 'TACT']
    for rf in order:
        items = by_rf.get(rf, [])
        if not items:
            continue
        out.append(f'\n## {rf} · {items[0]["name"]} （{len(items)} 处）\n')
        out.append('| 严重度 | 位置 | 语言 | 证据 |')
        out.append('|---|---|---|---|')
        for fd in items:
            ev = fd['evidence'].replace('|', '\\|')
            out.append(f"| {fd['hint']} | {fd['file']}:{fd['line']} | {fd['lang']} | `{ev}` |")
        out.append(f"\n> {items[0]['desc']}\n")
    out.append('\n---\n')
    out.append(f'**候选总数**：{len(findings)}　|　请进入第二层深度审查（见 references/dimension-*.md）确认。')
    return '\n'.join(out)


def render_json(findings):
    return json.dumps(findings, ensure_ascii=False, indent=2)


def main(argv=None):
    # Windows 控制台默认 GBK，强制 stdout UTF-8 以避免中文乱码
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except (AttributeError, OSError):
        pass
    ap = argparse.ArgumentParser(description='第一层红旗扫描（《软件设计哲学》14 红旗）')
    ap.add_argument('path', help='待扫描的文件或目录')
    ap.add_argument('--lang', default='auto',
                    help='语言过滤：auto|java|kotlin|csharp|cpp|ts|js|go|py|rust|php|ruby')
    ap.add_argument('--format', default='md', choices=['md', 'json'], help='输出格式')
    ap.add_argument('--min-repeat', type=int, default=5,
                    help='重复块最小行数阈值（RF06），默认 5')
    args = ap.parse_args(argv)

    if not os.path.exists(args.path):
        sys.stderr.write(f'路径不存在: {args.path}\n')
        return 2

    lang_filter = args.lang if args.lang in LANG_EXT or args.lang == 'auto' else 'auto'
    findings = []
    for f in iter_source_files(args.path, lang_filter):
        lang = detect_lang(f)
        findings.extend(scan_file(f, lang, args.min_repeat))

    if args.format == 'json':
        print(render_json(findings))
    else:
        print(render_markdown(findings))
    return 0


if __name__ == '__main__':
    sys.exit(main())
