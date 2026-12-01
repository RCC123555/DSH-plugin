# -*- coding: utf-8 -*-
"""把多份「三表报价」工作簿合并成一个交付工作簿。

合并规则（与历史交付一致）：
- 工作簿第一张固定为「对内报价单」，各款简易报价从左到右并排：A、F、K、P 起，
  每款占 4 列、块间空 1 列；各款从同一行起，合计行按本批最长款对齐；
- 每个产品一张工作表，工作表名形如 ``01_产品简称``，表内自上而下是「报价BOM」「报价底稿」；
- 产品分表的列宽取两表逐列最大值（保证内容都能读）；
- 公式、合并单元格、超链接、图片、行高、数字格式全部随内容搬运，
  公式里的跨表引用改写成本表引用（按块行偏移整体下移）。
"""
from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from io import BytesIO
from pathlib import Path

import openpyxl
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Alignment, Border, Font, PatternFill
from openpyxl.utils import column_index_from_string, get_column_letter
from openpyxl.worksheet.hyperlink import Hyperlink

FRONT = '报价BOM'
BOTTOM = '报价底稿'
LANDING = '对内报价单'
FRONT_COLS = 12             # 报价BOM 右侧 L 列有净利率等公式，底稿会引用
LANDING_COLS = 4            # 对内报价单只有 成本明细/数量/单价/金额 四列
GAP = 4                     # 相邻两块之间空 3 行
DEFAULT_COL_WIDTH = 8.43

# 单元格引用（可带表名前缀）与区域
REF = re.compile(
    r"(?:(?P<sheet>'[^']+'|[A-Za-z\u4e00-\u9fff_][A-Za-z0-9\u4e00-\u9fff_.]*)!)?"
    r"(?P<ref>\$?[A-Z]{1,3}\$?\d+(?::\$?[A-Z]{1,3}\$?\d+)?)"
)
ENDPOINT = re.compile(r'(?P<cdollar>\$?)(?P<col>[A-Z]{1,3})(?P<rdollar>\$?)(?P<row>\d+)')
STRING_LITERAL = re.compile(r'("(?:[^"]|"")*")')


def _shift_ref(ref: str, delta: int) -> str:
    if delta == 0:
        return ref
    out = []
    for endpoint in ref.split(':'):
        m = ENDPOINT.fullmatch(endpoint)
        if not m:
            return ref
        out.append('%s%s%s%d' % (m.group('cdollar'), m.group('col'), m.group('rdollar'), int(m.group('row')) + delta))
    return ':'.join(out)


def rewrite_formula(formula: str, *, block_delta: int, deltas: dict[str, int]) -> str:
    """把公式里的引用改写为本表引用。

    block_delta : 当前区块自身行偏移（对内报价单=0，BOM=front_start-1，底稿=bottom_start-1）。
    deltas      : {源表名: 该块在目标表里的行偏移}，用于改写带表名的跨表引用。
    """
    if not isinstance(formula, str) or not formula.startswith('='):
        return formula
    pieces = STRING_LITERAL.split(formula)
    for index in range(0, len(pieces), 2):          # 偶数下标 = 代码片段，奇数 = 字符串字面量
        chunk = pieces[index]

        def repl(match: re.Match) -> str:
            sheet = match.group('sheet')
            if sheet:
                name = sheet.strip("'")
                if name in deltas:
                    delta = deltas[name]
                else:
                    return match.group(0)
            else:
                delta = block_delta
            return _shift_ref(match.group('ref'), delta)

        pieces[index] = REF.sub(repl, chunk)
    return ''.join(pieces)


def _copy_style(src, dst) -> None:
    if not src.has_style:
        return
    dst.font = copy.copy(src.font)
    dst.border = copy.copy(src.border)
    dst.fill = copy.copy(src.fill)
    dst.number_format = src.number_format
    dst.protection = copy.copy(src.protection)
    dst.alignment = copy.copy(src.alignment)


def _rewrite_location(location: str | None, deltas: dict[str, int]) -> str | None:
    if not location:
        return location
    text = location
    if '!' in text:
        sheet, _, ref = text.rpartition('!')
        name = sheet.strip("'")
        if name in deltas:
            return _shift_ref(ref, deltas[name])
        return text
    return _shift_ref(text, deltas.get(BOTTOM, 0))


def _copy_block(src_ws, dst_ws, *, rows, cols, row_offset, block_delta, deltas, images):
    for r in range(1, rows + 1):
        for c in range(1, cols + 1):
            s = src_ws.cell(r, c)
            d = dst_ws.cell(r + row_offset, c)
            if isinstance(s.value, str) and s.value.startswith('='):
                d.value = rewrite_formula(s.value, block_delta=block_delta, deltas=deltas)
            elif s.value is not None:
                d.value = s.value
            _copy_style(s, d)
            if s.hyperlink is not None:
                link = s.hyperlink
                d.hyperlink = Hyperlink(
                    ref=d.coordinate,
                    target=link.target,
                    location=_rewrite_location(link.location, deltas) if link.location else None,
                    tooltip=link.tooltip,
                    display=link.display,
                )
        height = src_ws.row_dimensions[r].height
        if height is not None:
            dst_ws.row_dimensions[r + row_offset].height = height
    if images:
        for image in images:
            data = image.ref
            if hasattr(data, 'getvalue'):
                payload = data.getvalue()
            elif isinstance(data, (bytes, bytearray)):
                payload = bytes(data)
            else:
                continue
            new_image = XLImage(BytesIO(payload))
            new_image.width = image.width
            new_image.height = image.height
            anchor = copy.copy(image.anchor)
            try:
                anchor._from.row = anchor._from.row + row_offset
            except Exception:
                pass
            new_image.anchor = anchor
            dst_ws.add_image(new_image)


def _copy_merges(src_ws, dst_ws, *, rows, row_offset):
    for merged in src_ws.merged_cells.ranges:
        if merged.min_row <= rows:
            dst_ws.merge_cells(start_row=merged.min_row + row_offset, start_column=merged.min_col,
                               end_row=min(merged.max_row, rows) + row_offset, end_column=merged.max_col)



def _shift_ref_both(ref: str, *, map_row, col_delta: int) -> str:
    out = []
    for endpoint in ref.split(':'):
        m = ENDPOINT.fullmatch(endpoint)
        if not m:
            return ref
        col = get_column_letter(column_index_from_string(m.group('col')) + col_delta)
        out.append('%s%s%s%d' % (m.group('cdollar'), col, m.group('rdollar'), map_row(int(m.group('row')))))
    return ':'.join(out)


def rewrite_landing_formula(formula: str, *, col_delta: int, map_row, sheet_targets: dict) -> str:
    """改写并排首页里的公式。

    col_delta     : 本款在首页里的列偏移（0/5/10/15…）。
    map_row       : 首页内的行映射（明细行不动，汇总行整体下移 extra 行使合计对齐）。
    sheet_targets : {源表名: (产品分表名, 行偏移)}，用于把本表引用改成对应产品分表。
    """
    if not isinstance(formula, str) or not formula.startswith('='):
        return formula
    pieces = STRING_LITERAL.split(formula)
    for index in range(0, len(pieces), 2):
        chunk = pieces[index]

        def repl(match: re.Match) -> str:
            sheet = match.group('sheet')
            if sheet:
                name = sheet.strip("'")
                target = sheet_targets.get(name)
                if not target:
                    return match.group(0)
                new_name, delta = target
                return "'%s'!%s" % (new_name, _shift_ref(match.group('ref'), delta))
            return _shift_ref_both(match.group('ref'), map_row=map_row, col_delta=col_delta)

        pieces[index] = REF.sub(repl, chunk)
    return ''.join(pieces)


def _landing_rows(ws):
    """返回 (成本合计行, 含税合计行, 最后有效行)。"""
    cost_row = total_row = None
    last_row = 1
    for r in range(1, ws.max_row + 1):
        label = str(ws.cell(r, 1).value or '')
        if cost_row is None and label.startswith('成本合计'):
            cost_row = r
        if total_row is None and label.startswith('含税合计'):
            total_row = r
        if ws.cell(r, 1).value not in (None, ''):
            last_row = r
    return cost_row, total_row, last_row


def build_landing_sheet(workbook, products):
    """把各产品的「对内报价单」并排拼成工作簿第一张。"""
    blocks = []
    for product in products:
        if not product.get('hasLanding'):
            continue
        src = openpyxl.load_workbook(product['path'])
        ws = src[LANDING]
        cost_row, total_row, last_row = _landing_rows(ws)
        if not cost_row or not total_row:
            continue
        blocks.append(dict(product, ws=ws, costRow=cost_row, totalRow=total_row, lastRow=last_row))
    if not blocks:
        return None
    global_total = max(b['totalRow'] for b in blocks)
    sheet = workbook.create_sheet(index=0, title=LANDING)
    sheet.sheet_view.showGridLines = False
    last_col = LANDING_COLS
    for i, block in enumerate(blocks):
        ws = block['ws']
        col_off = i * (LANDING_COLS + 1)
        extra = global_total - block['totalRow']
        cost_row = block['costRow']

        def map_row(r, cost_row=cost_row, extra=extra):
            return r + extra if r >= cost_row else r

        targets = {FRONT: (block['title'], block['frontStart'] - 1),
                   BOTTOM: (block['title'], block['bottomStart'] - 1)}
        for r in range(1, block['lastRow'] + 1):
            dst_row = map_row(r)
            for c in range(1, LANDING_COLS + 1):
                src_cell = ws.cell(r, c)
                dst_cell = sheet.cell(dst_row, c + col_off)
                if isinstance(src_cell.value, str) and src_cell.value.startswith('='):
                    dst_cell.value = rewrite_landing_formula(src_cell.value, col_delta=col_off,
                                                             map_row=map_row, sheet_targets=targets)
                elif src_cell.value is not None:
                    dst_cell.value = src_cell.value
                _copy_style(src_cell, dst_cell)
            height = ws.row_dimensions[r].height
            if height:
                sheet.row_dimensions[dst_row].height = height
        for merged in ws.merged_cells.ranges:
            if merged.min_col > LANDING_COLS:
                continue
            sheet.merge_cells(start_row=map_row(merged.min_row), start_column=merged.min_col + col_off,
                              end_row=map_row(merged.max_row),
                              end_column=min(merged.max_col, LANDING_COLS) + col_off)
        for c in range(1, LANDING_COLS + 1):
            width = ws.column_dimensions[get_column_letter(c)].width or DEFAULT_COL_WIDTH
            sheet.column_dimensions[get_column_letter(c + col_off)].width = width
        if i < len(blocks) - 1:
            sheet.column_dimensions[get_column_letter(col_off + LANDING_COLS + 1)].width = 3
        last_col = max(last_col, col_off + LANDING_COLS)
    sheet.print_area = 'A1:%s%d' % (get_column_letter(last_col), global_total + 2)
    sheet.sheet_properties.pageSetUpPr = copy.copy(blocks[0]['ws'].sheet_properties.pageSetUpPr)
    sheet.page_setup.paperSize = 9
    sheet.page_setup.orientation = 'landscape'
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 1
    sheet.page_setup.horizontalCentered = True
    return {'rows': global_total + 2, 'columns': last_col,
            'blocks': [{'title': b['title'], 'startColumn': i * (LANDING_COLS + 1) + 1,
                        'startLetter': get_column_letter(i * (LANDING_COLS + 1) + 1),
                        'totalRow': global_total} for i, b in enumerate(blocks)]}

def _max_widths(*sources) -> dict:
    widths = {}
    for ws in sources:
        for key, dim in ws.column_dimensions.items():
            if dim.width:
                widths[key] = max(widths.get(key, 0), dim.width)
    return widths


def _footer_row(ws) -> int:
    for r in range(1, ws.max_row + 1):
        value = ws.cell(r, 1).value
        if isinstance(value, str) and value.strip().startswith('IE核价员'):
            return r
    return ws.max_row


def build_product_sheet(target, source_path: Path, title: str):
    """产品分表只放「报价BOM」+「报价底稿」两块；简易报价统一放到工作簿首张「对内报价单」。"""
    src = openpyxl.load_workbook(source_path)
    front, bottom = src[FRONT], src[BOTTOM]
    has_landing = LANDING in src.sheetnames

    front_last = _footer_row(front)
    bottom_last = bottom.max_row

    front_start = 1
    bottom_start = front_start + front_last - 1 + GAP
    deltas = {FRONT: front_start - 1, BOTTOM: bottom_start - 1}

    sheet = target.create_sheet(title=title)
    sheet.sheet_view.showGridLines = False

    _copy_block(front, sheet, rows=front_last, cols=FRONT_COLS, row_offset=deltas[FRONT],
                block_delta=deltas[FRONT], deltas=deltas,
                images=list(getattr(front, '_images', []) or []))
    _copy_block(bottom, sheet, rows=bottom_last, cols=FRONT_COLS, row_offset=deltas[BOTTOM],
                block_delta=deltas[BOTTOM], deltas=deltas, images=[])

    _copy_merges(front, sheet, rows=front_last, row_offset=deltas[FRONT])
    _copy_merges(bottom, sheet, rows=bottom_last, row_offset=deltas[BOTTOM])

    for key, width in _max_widths(front, bottom).items():
        sheet.column_dimensions[key].width = width

    last_row = deltas[BOTTOM] + bottom_last
    sheet.print_area = 'A1:I%d' % last_row
    sheet.sheet_properties.pageSetUpPr = copy.copy(front.sheet_properties.pageSetUpPr)
    sheet.page_setup.orientation = 'landscape'
    sheet.page_setup.fitToWidth = 1
    sheet.page_setup.fitToHeight = 0
    return {'title': title, 'hasLanding': has_landing,
            'frontRows': front_last, 'frontStart': front_start,
            'bottomRows': bottom_last, 'bottomStart': bottom_start,
            'lastRow': last_row}


def write_summary(workbook, summary: dict):
    headers = summary.get('headers') or []
    rows = summary.get('rows') or []
    notes = summary.get('notes') or []
    title = summary.get('title') or ''

    ws = workbook.create_sheet(index=0, title='00_汇总')
    ws.sheet_view.showGridLines = False
    thin = openpyxl.styles.Side(style='thin', color='B7B7B7')
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    if title:
        ws.cell(1, 1, title).font = Font(name='Microsoft YaHei', size=12, bold=True)
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(len(headers), 1))
        ws.cell(1, 1).alignment = Alignment(vertical='center')
    head_row = 2 if title else 1
    fill = PatternFill('solid', fgColor='DDEBF7')
    for index, head in enumerate(headers, 1):
        cell = ws.cell(head_row, index, head)
        cell.font = Font(name='Microsoft YaHei', bold=True)
        cell.fill = fill
        cell.border = border
        cell.alignment = Alignment(wrap_text=True, horizontal='center', vertical='center')
    for offset, row in enumerate(rows, 1):
        for index, value in enumerate(row, 1):
            cell = ws.cell(head_row + offset, index, value)
            cell.border = border
            cell.font = Font(name='Microsoft YaHei')
            if isinstance(value, float):
                cell.number_format = '0.0000'
            if len(str(value)) > 24:
                cell.alignment = Alignment(wrap_text=True, vertical='center')
        ws.row_dimensions[head_row + offset].height = 32
    widths = summary.get('widths') or []
    for index, width in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(index)].width = width

    if notes:
        note_ws = workbook.create_sheet(index=1, title='00_口径说明')
        note_ws.sheet_view.showGridLines = False
        for offset, line in enumerate(notes, 1):
            cell = note_ws.cell(offset, 1, line)
            cell.alignment = Alignment(wrap_text=True, vertical='top')
            cell.font = Font(name='Microsoft YaHei')
            note_ws.row_dimensions[offset].height = 34
        note_ws.column_dimensions['A'].width = 120


def main(argv=None):
    parser = argparse.ArgumentParser(description='多产品报价合并为一个工作簿（每产品一张分表）。')
    parser.add_argument('--source', action='append', required=True, help='源工作簿（可重复，顺序即分表顺序）')
    parser.add_argument('--name', action='append', default=None, help='分表名（可重复，缺省用源文件名）')
    parser.add_argument('--summary', help='汇总 JSON（title/headers/rows/notes/widths）')
    parser.add_argument('--out', required=True, help='输出 xlsx 路径')
    args = parser.parse_args(argv)

    sources = [Path(item) for item in args.source]
    names = list(args.name or [])
    workbook = openpyxl.Workbook()
    workbook.remove(workbook.active)

    summary = {}
    if args.summary:
        summary = json.loads(Path(args.summary).read_text(encoding='utf-8'))
    if summary:
        write_summary(workbook, summary)

    sheets = []
    products = []
    for index, source in enumerate(sources):
        if index < len(names) and names[index]:
            title = names[index]
        else:
            title = re.sub(r'[\\/:*?"<>|]+', '_', source.stem)[:31]
        info = build_product_sheet(workbook, source, title)
        sheets.append(info)
        products.append(dict(info, path=source))

    landing = build_landing_sheet(workbook, products)
    if landing is not None:
        workbook.active = 0
        for position, ws in enumerate(workbook.worksheets):
            ws.sheet_view.tabSelected = position == 0

    if workbook.calculation is None:
        from openpyxl.workbook.properties import CalcProperties
        workbook.calculation = CalcProperties(fullCalcOnLoad=True)
    workbook.calculation.fullCalcOnLoad = True
    workbook.calculation.calcMode = 'auto'

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    workbook.save(out)
    print(json.dumps({'ok': True, 'output': str(out.resolve()), 'sheets': sheets,
                      'landing': landing}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
