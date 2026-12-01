# -*- coding: utf-8 -*-
"""静态校验「多产品合并工作簿」：逐格比对静态值与公式（按合并规则重写后的文本）。

不需要 Excel/LibreOffice：公式只比文本，因此可确认合并时行号/列偏移改写、字符串字面量、
跨表引用都没有走样；金额是否算对由各款单文件工作簿的 checks 保证。

校验范围：
- 工作簿第一张「对内报价单」：各款从 A/F/K/P 起，明细行列映射与汇总行对齐后的公式改写；
- 每个产品分表：报价BOM + 报价底稿两块（首页不再重复放进分表）；
- 合并单元格、超链接、图片数量三方对账。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parent))
from merge_quotes import (  # noqa: E402
    BOTTOM,
    FRONT,
    LANDING,
    LANDING_COLS,
    FRONT_COLS,
    _landing_rows,
    rewrite_formula,
    rewrite_landing_formula,
)

COLS = FRONT_COLS
BLOCKS = (FRONT, BOTTOM)


def _same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)):
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)))
    return a == b


def main() -> int:
    if len(sys.argv) < 3:
        print('usage: verify_merge.py <merged.xlsx> <pairs.json>', file=sys.stderr)
        return 2
    merged_path, pairs_path = Path(sys.argv[1]), Path(sys.argv[2])
    pairs = json.loads(pairs_path.read_text(encoding='utf-8'))
    wb = openpyxl.load_workbook(merged_path)
    ok = True

    items = []
    for pair in pairs:
        sheet_name, source = pair[0], pair[1]
        front_rows, bottom_rows = pair[2], pair[3]
        front_start, bottom_start = pair[4], pair[5]
        src = openpyxl.load_workbook(source)
        cost_row = total_row = last_row = None
        if LANDING in src.sheetnames:
            cost_row, total_row, last_row = _landing_rows(src[LANDING])
        items.append({'name': sheet_name, 'src': src, 'frontRows': front_rows, 'bottomRows': bottom_rows,
                      'frontStart': front_start, 'bottomStart': bottom_start,
                      'costRow': cost_row, 'totalRow': total_row, 'lastRow': last_row})

    totals = [x['totalRow'] for x in items if x['totalRow']]
    global_total = max(totals) if totals else None

    sheets = []
    for item in items:
        ws = wb[item['name']]
        src = item['src']
        deltas = {FRONT: item['frontStart'] - 1, BOTTOM: item['bottomStart'] - 1}
        value_mismatch = []
        formula_mismatch = []
        for sheet_const in BLOCKS:
            if sheet_const not in src.sheetnames:
                continue
            rows = item['frontRows'] if sheet_const == FRONT else item['bottomRows']
            offset = deltas[sheet_const]
            sws = src[sheet_const]
            for r in range(1, rows + 1):
                for c in range(1, COLS + 1):
                    s = sws.cell(r, c)
                    d = ws.cell(r + offset, c)
                    if isinstance(s.value, str) and s.value.startswith('='):
                        expected = rewrite_formula(s.value, block_delta=offset, deltas=deltas)
                        if d.value != expected:
                            formula_mismatch.append({'cell': d.coordinate, 'expected': expected, 'actual': d.value})
                    elif not _same(s.value, d.value):
                        value_mismatch.append({'cell': d.coordinate, 'expected': s.value, 'actual': d.value})
        src_blocks = [src[name] for name in BLOCKS if name in src.sheetnames]
        src_merges = sum(len(block.merged_cells.ranges) for block in src_blocks)
        dst_merges = len(ws.merged_cells.ranges)
        src_links = sum(1 for block in src_blocks for row in block.iter_rows() for cell in row if cell.hyperlink)
        dst_links = sum(1 for row in ws.iter_rows() for cell in row if cell.hyperlink)
        src_images = sum(len(getattr(block, '_images', []) or []) for block in src_blocks)
        dst_images = len(getattr(ws, '_images', []) or [])
        if src_merges != dst_merges or src_links != dst_links or src_images != dst_images:
            ok = False
        if value_mismatch or formula_mismatch:
            ok = False
        sheets.append({'sheet': item['name'],
                       'valueMismatch': value_mismatch[:10],
                       'formulaMismatch': formula_mismatch[:10],
                       'merges': [src_merges, dst_merges],
                       'links': [src_links, dst_links],
                       'images': [src_images, dst_images]})

    landing_report = {'present': LANDING in wb.sheetnames, 'blocks': []}
    if landing_report['present']:
        landing_ws = wb[LANDING]
        for index, item in enumerate(items):
            if not item['totalRow']:
                continue
            col_off = index * (LANDING_COLS + 1)
            extra = global_total - item['totalRow']
            cost_row = item['costRow']

            def map_row(r, cost_row=cost_row, extra=extra):
                return r + extra if r >= cost_row else r

            targets = {FRONT: (item['name'], item['frontStart'] - 1),
                       BOTTOM: (item['name'], item['bottomStart'] - 1)}
            sws = item['src'][LANDING]
            value_mismatch = []
            formula_mismatch = []
            for r in range(1, item['lastRow'] + 1):
                for c in range(1, LANDING_COLS + 1):
                    s = sws.cell(r, c)
                    d = landing_ws.cell(map_row(r), c + col_off)
                    if isinstance(s.value, str) and s.value.startswith('='):
                        expected = rewrite_landing_formula(s.value, col_delta=col_off, map_row=map_row,
                                                           sheet_targets=targets)
                        if d.value != expected:
                            formula_mismatch.append({'cell': d.coordinate, 'expected': expected, 'actual': d.value})
                    elif not _same(s.value, d.value):
                        value_mismatch.append({'cell': d.coordinate, 'expected': s.value, 'actual': d.value})
            if value_mismatch or formula_mismatch:
                ok = False
            landing_report['blocks'].append({
                'sheet': item['name'],
                'startColumn': col_off + 1,
                'totalRow': global_total,
                'valueMismatch': value_mismatch[:10],
                'formulaMismatch': formula_mismatch[:10],
            })

    print(json.dumps({'ok': ok, 'sheets': sheets, 'landing': landing_report}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
