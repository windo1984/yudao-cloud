# -*- coding: utf-8 -*-
"""Restyle yudao-cloud.pdm diagrams to compact name+comment cards."""
import html
import re
from collections import defaultdict
from pathlib import Path

PATH = Path(r"D:\z390_svn\fighter-github\yudao\yudao-cloud-fork\models\yudao-cloud.pdm")

ASCII_W = 260
CJK_W = 520
PAD_X = 900
MIN_W = 5000
H_TWO = 2000
H_ONE = 1300
GAP_X = 2200
GAP_Y = 2800
COMP_GAP_X = 3600
COMP_GAP_Y = 3200
MAX_ROW_W = 130000


def text_w(s):
    if not s:
        return 0
    w = 0
    for ch in s:
        w += CJK_W if ord(ch) > 127 else ASCII_W
    return w


def symbol_size(name, comment):
    lines = [name or ""]
    if comment and comment != name:
        lines.append(comment)
    w = max(text_w(line) for line in lines) + PAD_X * 2
    w = max(MIN_W, w)
    w = (w + 99) // 100 * 100
    h = H_TWO if len(lines) > 1 else H_ONE
    return w, h


def join_label(joins, col_code):
    parts = []
    for parent_col, child_col in joins:
        pc = col_code.get(parent_col, "")
        cc = col_code.get(child_col, "")
        if not pc and not cc:
            continue
        if pc == cc or not pc:
            parts.append(cc or pc)
        elif not cc:
            parts.append(pc)
        else:
            parts.append(f"{pc}::{cc}")
    return ", ".join(parts)


class Box:
    def __init__(self, left, top, right, bottom):
        self.l = int(round(left))
        self.t = int(round(top))
        self.r = int(round(right))
        self.b = int(round(bottom))
        if self.t < self.b:
            self.t, self.b = self.b, self.t
        if self.l > self.r:
            self.l, self.r = self.r, self.l

    def shift(self, dx, dy):
        dx = int(round(dx))
        dy = int(round(dy))
        self.l += dx
        self.r += dx
        self.t += dy
        self.b += dy

    @property
    def cx(self):
        return (self.l + self.r) // 2

    @property
    def cy(self):
        return (self.t + self.b) // 2


def rect_overlaps(a, b, gap=80):
    return (min(a.r, b.r) > max(a.l, b.l) + gap) and (
        min(a.t, b.t) > max(a.b, b.b) + gap
    )


def main():
    raw = PATH.read_bytes()
    text = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    original_len = len(text)

    # --- display preferences: whole-line flags only ---
    flag_subs = [
        (r"(?m)^Reference\.ChildRole=Yes$", "Reference.ChildRole=No"),
        (r"(?m)^Reference\.Stereotype=Yes$", "Reference.Stereotype=No"),
        (r"(?m)^Reference\.DisplayName=No$", "Reference.DisplayName=Yes"),
        (r"(?m)^Reference\.ParentRole=Yes$", "Reference.ParentRole=No"),
        (r"(?m)^Activate automatic link routing=Yes$", "Activate automatic link routing=No"),
    ]
    flag_counts = {}
    for pat, repl in flag_subs:
        text, n = re.subn(pat, repl, text)
        flag_counts[pat] = n

    def fix_table_layout_line(line):
        if not line.startswith("Table_SymbolLayout="):
            return line, False
        new = line.replace(
            "&lt;Separator Name=&quot;Separator&quot; /&gt;[CRLF] ",
            "",
            1,
        )
        new = new.replace(
            "Name=&quot;Comment&quot; Attribute=&quot;Comment&quot; Prefix=&quot;&quot; Suffix=&quot;&quot; Alignment=&quot;LEFT&quot;",
            "Name=&quot;Comment&quot; Attribute=&quot;Comment&quot; Prefix=&quot;&quot; Suffix=&quot;&quot; Alignment=&quot;CNTR&quot;",
            1,
        )
        return new, new != line

    lines = text.split("\n")
    layout_fixed = 0
    for i, line in enumerate(lines):
        new, changed = fix_table_layout_line(line)
        if changed:
            lines[i] = new
            layout_fixed += 1
    text = "\n".join(lines)

    table_font = """<a:FontList>STRN 0 微软雅黑,8,N
DISPNAME 0 微软雅黑,9,N
OWNRDISPNAME 0 微软雅黑,8,N
Columns 0 微软雅黑,8,N
TablePkColumns 0 微软雅黑,8,U
TableFkColumns 0 微软雅黑,8,N
Keys 0 微软雅黑,8,N
Indexes 0 微软雅黑,8,N
Triggers 0 微软雅黑,8,N
LABL 0 微软雅黑,9,N</a:FontList>"""
    old_table_font_re = re.compile(
        r"<a:FontList>STRN 0 新宋体,8,N\n"
        r"DISPNAME 0 新宋体,8,N\n"
        r"OWNRDISPNAME 0 新宋体,8,N\n"
        r"Columns 0 新宋体,8,N\n"
        r"TablePkColumns 0 新宋体,8,U\n"
        r"TableFkColumns 0 新宋体,8,N\n"
        r"Keys 0 新宋体,8,N\n"
        r"Indexes 0 新宋体,8,N\n"
        r"Triggers 0 新宋体,8,N\n"
        r"LABL 0 新宋体,8,N</a:FontList>"
    )
    text, table_font_n = old_table_font_re.subn(table_font, text)

    ref_font_old = (
        "<a:FontList>CENTER 0 新宋体,8,N\n"
        "SOURCE 0 新宋体,8,N\n"
        "DESTINATION 0 新宋体,8,N</a:FontList>"
    )
    ref_font_new = (
        "<a:FontList>CENTER 0 微软雅黑,8,N\n"
        "SOURCE 0 微软雅黑,8,N\n"
        "DESTINATION 0 微软雅黑,8,N</a:FontList>"
    )
    ref_font_n = text.count(ref_font_old)
    text = text.replace(ref_font_old, ref_font_new)

    def bump_tabl(m):
        block = m.group(0)
        block = block.replace("新宋体", "微软雅黑")
        block = block.replace("DISPNAMEFont=微软雅黑,8,N", "DISPNAMEFont=微软雅黑,9,N")
        block = block.replace("LABLFont=微软雅黑,8,N", "LABLFont=微软雅黑,9,N")
        block = block.replace("Width=9000", "Width=5600")
        block = block.replace("Height=7500", "Height=2000")
        return block

    text, tabl_n = re.subn(
        r"\[DisplayPreferences\\Symbol\\TABL\].*?(?=\n\[DisplayPreferences\\Symbol\\)",
        bump_tabl,
        text,
        flags=re.S,
    )
    song_left = text.count("新宋体")
    text = text.replace("新宋体", "微软雅黑")

    # --- model objects ---
    tables = {}
    for m in re.finditer(r"<o:Table Id=\"(o\d+)\">(.*?)</o:Table>", text, re.S):
        body = m.group(2)
        name_m = re.search(r"<a:Name>([^<]*)</a:Name>", body)
        comment_m = re.search(r"<a:Comment>([^<]*)</a:Comment>", body)
        name = html.unescape(name_m.group(1)) if name_m else ""
        comment = html.unescape(comment_m.group(1)) if comment_m else ""
        tables[m.group(1)] = {"name": name, "comment": comment}

    col_code = {}
    for m in re.finditer(
        r"<o:Column Id=\"(o\d+)\">\s*<a:ObjectID>[^<]*</a:ObjectID>\s*"
        r"<a:Name>[^<]*</a:Name>\s*<a:Code>([^<]*)</a:Code>",
        text,
        re.S,
    ):
        col_code[m.group(1)] = html.unescape(m.group(2))

    references = {}
    name_edits = []
    for m in re.finditer(r"<o:Reference Id=\"(o\d+)\">(.*?)</o:Reference>", text, re.S):
        body = m.group(2)
        name_m = re.search(r"<a:Name>([^<]*)</a:Name>", body)
        joins = re.findall(
            r"<c:Object1>\s*<o:Column Ref=\"(o\d+)\"/>\s*</c:Object1>\s*"
            r"<c:Object2>\s*<o:Column Ref=\"(o\d+)\"/>\s*</c:Object2>",
            body,
            re.S,
        )
        label = join_label(joins, col_code)
        references[m.group(1)] = label
        if name_m and label and html.unescape(name_m.group(1)) != label:
            abs_start = m.start(2) + name_m.start(1)
            abs_end = m.start(2) + name_m.end(1)
            name_edits.append((abs_start, abs_end, html.escape(label, quote=False)))

    # --- diagrams ---
    table_sym_re = re.compile(r"<o:TableSymbol Id=\"(o\d+)\">(.*?)</o:TableSymbol>", re.S)
    rect_re = re.compile(r"<a:Rect>\(\((-?\d+),(-?\d+)\), \((-?\d+),(-?\d+)\)</a:Rect>")
    ref_sym_re = re.compile(
        r"<o:ReferenceSymbol Id=\"(o\d+)\">(.*?)</o:ReferenceSymbol>", re.S
    )
    pts_re = re.compile(r"<a:ListOfPoints>\(\(.*?\)\)</a:ListOfPoints>", re.S)

    replacements = list(name_edits)
    diagrams = 0
    table_symbols = 0
    ref_symbols = 0
    overlaps = 0
    max_tables = 0

    for sm in re.finditer(r"<c:Symbols>(.*?)</c:Symbols>", text, re.S):
        base = sm.start(1)
        body = sm.group(1)
        syms = {}
        for tm in table_sym_re.finditer(body):
            inner = tm.group(2)
            rm = rect_re.search(inner)
            obj = re.search(r"<o:Table Ref=\"(o\d+)\"/>", inner)
            if not rm or not obj:
                continue
            syms[tm.group(1)] = {
                "table": obj.group(1),
                "rect_span": (
                    base + tm.start(2) + rm.start(),
                    base + tm.start(2) + rm.end(),
                ),
            }
        refs = []
        for rm in ref_sym_re.finditer(body):
            inner = rm.group(2)
            rect_m = rect_re.search(inner)
            pts_m = pts_re.search(inner)
            src = re.search(r"<c:SourceSymbol>\s*<o:TableSymbol Ref=\"(o\d+)\"/>", inner)
            dst = re.search(
                r"<c:DestinationSymbol>\s*<o:TableSymbol Ref=\"(o\d+)\"/>", inner
            )
            obj = re.search(r"<o:Reference Ref=\"(o\d+)\"/>", inner)
            if not (rect_m and pts_m and src and dst and obj):
                continue
            refs.append(
                {
                    "id": rm.group(1),
                    "src": src.group(1),
                    "dst": dst.group(1),
                    "ref": obj.group(1),
                    "rect_span": (
                        base + rm.start(2) + rect_m.start(),
                        base + rm.start(2) + rect_m.end(),
                    ),
                    "pts_span": (
                        base + rm.start(2) + pts_m.start(),
                        base + rm.start(2) + pts_m.end(),
                    ),
                }
            )
        if not syms:
            continue
        diagrams += 1
        table_symbols += len(syms)
        ref_symbols += len(refs)
        max_tables = max(max_tables, len(syms))

        nodes = list(syms)
        name_key = {}
        sizes = {}
        for sid in nodes:
            meta = tables.get(syms[sid]["table"], {"name": sid, "comment": ""})
            name_key[sid] = meta["name"] or sid
            sizes[sid] = symbol_size(meta["name"], meta["comment"])

        edges = []
        self_edges = defaultdict(list)
        for ref in refs:
            c, p = ref["src"], ref["dst"]
            if c not in syms or p not in syms:
                continue
            if c == p:
                self_edges[c].append(ref)
            else:
                edges.append((c, p, ref))

        adj = defaultdict(set)
        for c, p, _ref in edges:
            adj[c].add(p)
            adj[p].add(c)
        seen = set()
        comps = []
        for n in nodes:
            if n in seen:
                continue
            stack = [n]
            seen.add(n)
            comp = []
            while stack:
                u = stack.pop()
                comp.append(u)
                for v in adj[u]:
                    if v not in seen:
                        seen.add(v)
                        stack.append(v)
            comps.append(comp)
        comps.sort(key=lambda comp: min(name_key[n] for n in comp))

        pos = {}
        channel_x = {}
        cursor_x = 0
        cursor_y = 0
        row_depth = 0

        parents_of = defaultdict(set)
        children_of = defaultdict(set)
        for c, p, _ref in edges:
            parents_of[c].add(p)
            children_of[p].add(c)

        for comp in comps:
            comp_set = set(comp)
            local_edges = [(c, p) for c, p, _r in edges if c in comp_set and p in comp_set]
            local_pos, content_w, content_h, extra_right = layout_component(
                comp, local_edges, parents_of, children_of, sizes, name_key, self_edges
            )
            # skip-edge channel sits in extra_right
            if cursor_x > 0 and cursor_x + content_w + extra_right > MAX_ROW_W:
                cursor_y -= row_depth + COMP_GAP_Y
                cursor_x = 0
                row_depth = 0
            for n, box in local_pos.items():
                box.shift(cursor_x, cursor_y)
                pos[n] = box
            channel_x[id(comp)] = cursor_x + content_w + 700
            for n in comp:
                channel_x[n] = cursor_x + content_w + 700
            cursor_x += content_w + extra_right + COMP_GAP_X
            row_depth = max(row_depth, content_h)

        # overlap check
        ids = list(pos)
        for i in range(len(ids)):
            for j in range(i + 1, len(ids)):
                if rect_overlaps(pos[ids[i]], pos[ids[j]]):
                    overlaps += 1

        for sid, box in pos.items():
            start, end = syms[sid]["rect_span"]
            repl = f"<a:Rect>(({box.l},{box.t}), ({box.r},{box.b}))</a:Rect>"
            replacements.append((start, end, repl))

        grouped = defaultdict(list)
        for c, p, ref in edges:
            grouped[(c, p)].append(ref)
        for (c, p), group in grouped.items():
            if c not in pos or p not in pos:
                continue
            nslots = len(group)
            for slot, ref in enumerate(group):
                pts = route_edge(pos[c], pos[p], slot, nslots, channel_x.get(c, pos[c].r + 800))
                write_link(replacements, ref, pts, references.get(ref["ref"], ""))
        for sid, group in self_edges.items():
            if sid not in pos:
                continue
            for slot, ref in enumerate(group):
                pts = self_loop(pos[sid], slot, len(group))
                write_link(replacements, ref, pts, references.get(ref["ref"], ""))

    # apply from the end so spans stay valid
    replacements.sort(key=lambda item: item[0], reverse=True)
    # detect overlap of spans
    for i in range(len(replacements) - 1):
        if replacements[i][0] < replacements[i + 1][1]:
            raise SystemExit(
                f"overlapping edit {replacements[i][0]}:{replacements[i][1]} vs {replacements[i+1]}"
            )
    parts = []
    cursor = len(text)
    for start, end, repl in replacements:
        parts.append(text[end:cursor])
        parts.append(repl)
        cursor = start
    parts.append(text[:cursor])
    text = "".join(reversed(parts))

    PATH.write_bytes(text.replace("\n", "\r\n").encode("utf-8"))
    print("original_chars", original_len)
    print("new_chars", len(text))
    print("flag_counts", flag_counts)
    print("layout_fixed", layout_fixed)
    print("table_font", table_font_n)
    print("ref_font", ref_font_n)
    print("tabl_blocks", tabl_n)
    print("songti_before_global", song_left)
    print("diagrams", diagrams)
    print("table_symbols", table_symbols)
    print("ref_symbols", ref_symbols)
    print("max_tables", max_tables)
    print("name_edits", len(name_edits))
    print("overlaps", overlaps)
    print("tables", len(tables))
    print("columns", len(col_code))
    print("references", len(references))


def layout_component(comp, local_edges, parents_of, children_of, sizes, name_key, self_edges):
    comp_set = set(comp)
    # pair: one parent, one child
    if len(comp) == 2 and local_edges:
        child_ids = {c for c, _p in local_edges}
        parent_ids = {p for _c, p in local_edges}
        roots = parent_ids - child_ids
        leaves = child_ids - parent_ids
        if len(roots) == 1 and len(leaves) == 1:
            p = next(iter(roots))
            c = next(iter(leaves))
            pw, ph = sizes[p]
            cw, ch = sizes[c]
            band = max(ph, ch)
            p_top = -(band - ph) // 2
            c_top = -(band - ch) // 2
            pos = {
                p: Box(0, p_top, pw, p_top - ph),
                c: Box(pw + GAP_X, c_top, pw + GAP_X + cw, c_top - ch),
            }
            content_w = pos[c].r
            content_h = band
            extra = extra_right_for(comp, pos, self_edges, local_edges)
            return pos, content_w, content_h, extra

    rank = {}
    visiting = set()

    def rank_of(n):
        if n in rank:
            return rank[n]
        if n in visiting:
            return 0
        visiting.add(n)
        ps = [p for p in parents_of[n] if p in comp_set and p != n]
        if not ps:
            rank[n] = 0
        else:
            rank[n] = 1 + max(rank_of(p) for p in ps)
        visiting.remove(n)
        return rank[n]

    for n in comp:
        rank_of(n)

    by = defaultdict(list)
    for n in comp:
        by[rank[n]].append(n)
    ranks = sorted(by)
    for r in ranks:
        by[r].sort(key=lambda n: name_key[n])

    def index_map(r):
        return {n: i for i, n in enumerate(by[r])}

    for _ in range(4):
        for r in ranks[1:]:
            idx = index_map(r - 1)

            def key_down(n, idx=idx, r=r):
                ps = [p for p in parents_of[n] if p in comp_set and rank.get(p) == r - 1]
                if not ps:
                    return (1, name_key[n])
                return (0, sum(idx.get(p, 0) for p in ps) / len(ps), name_key[n])

            by[r].sort(key=key_down)
        for r in reversed(ranks[:-1]):
            idx = index_map(r + 1)

            def key_up(n, idx=idx, r=r):
                cs = [c for c in children_of[n] if c in comp_set and rank.get(c) == r + 1]
                if not cs:
                    return (1, name_key[n])
                return (0, sum(idx.get(c, 0) for c in cs) / len(cs), name_key[n])

            by[r].sort(key=key_up)

    pos = {}
    y = 0
    row_right = 0
    for r in ranks:
        h = max(sizes[n][1] for n in by[r])
        bottom = y - h
        x = 0
        for n in by[r]:
            w, nh = sizes[n]
            pos[n] = Box(x, bottom + nh, x + w, bottom)
            x += w + GAP_X
        row_right = max(row_right, x - GAP_X if by[r] else 0)
        y = bottom - GAP_Y
    for r in ranks:
        ns = by[r]
        row_w = pos[ns[-1]].r - pos[ns[0]].l
        shift = (row_right - row_w) // 2 - pos[ns[0]].l
        if shift:
            for n in ns:
                pos[n].shift(shift, 0)
    content_h = max(box.t - box.b for box in pos.values())
    # content height from y=0 down to lowest bottom; tops may be 0
    lowest = min(box.b for box in pos.values())
    content_h = -lowest
    extra = extra_right_for(comp, pos, self_edges, local_edges)
    return pos, row_right, content_h, extra


def extra_right_for(comp, pos, self_edges, local_edges):
    if not pos:
        return 0
    rightmost = max(pos[n].r for n in comp)
    extra = 0
    # self loops hang off the right of their own box; reserve past the component edge
    for n in comp:
        loops = len(self_edges.get(n, []))
        if loops:
            need = pos[n].r + 900 + 350 * (loops - 1) + 400 - rightmost
            extra = max(extra, need, 0)
    # non-adjacent edges use a side channel
    rank_span = {}
    # approximate: any edge whose boxes do not share x-overlap and are not a simple pair
    # reserve one channel lane per such edge, minimum one lane if any skip
    lanes = 0
    for c, p in local_edges:
        cb, pb = pos[c], pos[p]
        gap = cb.t - pb.b if False else None
        adjacent_vertical = pb.b >= cb.t and (pb.b - cb.t) <= GAP_Y + 400
        x_overlap = min(cb.r, pb.r) - max(cb.l, pb.l) > 500
        horizontal = abs(cb.cy - pb.cy) < max(cb.t - cb.b, pb.t - pb.b)
        if adjacent_vertical and x_overlap:
            continue
        if horizontal and (cb.l >= pb.r or pb.l >= cb.r):
            continue
        if adjacent_vertical:
            continue  # elbow stays in the rank gap
        lanes += 1
    if lanes:
        extra = max(extra, 700 + 450 * lanes + 400)
    return extra


def route_edge(child, parent, slot, nslots, channel):
    # child is source, parent is destination (arrow at parent)
    # horizontal pair: child to the right of parent, similar vertical center
    same_band = abs(child.cy - parent.cy) <= max(child.t - child.b, parent.t - parent.b) // 2 + 200
    if same_band and child.l >= parent.r - 50:
        y = spread(max(child.b, parent.b), min(child.t, parent.t), slot, nslots)
        return [(child.l, y), (parent.r, y)]
    if same_band and parent.l >= child.r - 50:
        y = spread(max(child.b, parent.b), min(child.t, parent.t), slot, nslots)
        return [(child.r, y), (parent.l, y)]

    parent_above = parent.b >= child.t - 50
    vertical_gap = parent.b - child.t
    if parent_above and 0 <= vertical_gap <= GAP_Y + 600:
        lo = max(child.l, parent.l) + 500
        hi = min(child.r, parent.r) - 500
        if hi > lo + 80:
            x = spread(lo, hi, slot, nslots)
            return [(x, child.t), (x, parent.b)]
        cx = spread(child.l + 400, child.r - 400, slot, nslots)
        px = spread(parent.l + 400, parent.r - 400, slot, nslots)
        mid = (child.t + parent.b) // 2
        mid += (slot - (nslots - 1) / 2) * 180
        mid = int(mid)
        return [(cx, child.t), (cx, mid), (px, mid), (px, parent.b)]

    x_out = int(channel + slot * 450)
    cy = child.cy
    py = parent.cy
    return [(child.r, cy), (x_out, cy), (x_out, py), (parent.r, py)]


def spread(lo, hi, slot, nslots):
    lo = int(lo)
    hi = int(hi)
    if hi < lo:
        lo, hi = hi, lo
    if nslots <= 1:
        return (lo + hi) // 2
    return int(lo + (hi - lo) * (slot + 1) / (nslots + 1))


def self_loop(box, slot, nslots):
    span = box.t - box.b
    y_top = int(box.t - span * (0.28 + 0.06 * slot))
    y_bot = int(box.b + span * (0.28 + 0.06 * slot))
    if y_top < y_bot:
        y_top, y_bot = y_bot, y_top
    x_out = box.r + 900 + slot * 350
    return [(box.r, y_top), (x_out, y_top), (x_out, y_bot), (box.r, y_bot)]


def write_link(replacements, ref, pts, label):
    # drop duplicate consecutive points
    clean = [pts[0]]
    for pt in pts[1:]:
        if pt != clean[-1]:
            clean.append(pt)
    pts = clean
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    left, right = min(xs), max(xs)
    low, high = min(ys), max(ys)
    label_w = text_w(label) + 500
    if right - left < 300:
        cx = (left + right) // 2
        half = max(700, label_w // 2)
        left = cx - half
        right = cx + half
    else:
        left -= 200
        right += 200
        # keep the label near the middle horizontally by widening if needed
        mid = (min(xs) + max(xs)) // 2
        half = label_w // 2
        left = min(left, mid - half)
        right = max(right, mid + half)
    if high - low < 300:
        cy = (low + high) // 2
        low = cy - 500
        high = cy + 500
    else:
        low -= 200
        high += 200
    pts_txt = ",".join(f"({int(x)},{int(y)})" for x, y in pts)
    replacements.append(
        (
            ref["rect_span"][0],
            ref["rect_span"][1],
            f"<a:Rect>(({int(left)},{int(low)}), ({int(right)},{int(high)}))</a:Rect>",
        )
    )
    replacements.append(
        (
            ref["pts_span"][0],
            ref["pts_span"][1],
            f"<a:ListOfPoints>({pts_txt})</a:ListOfPoints>",
        )
    )


if __name__ == "__main__":
    main()
