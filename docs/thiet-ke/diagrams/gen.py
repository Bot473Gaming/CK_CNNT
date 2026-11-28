"""Sinh sơ đồ từ một đặc tả: .drawio (chỉnh sửa được) và .svg (nhúng báo cáo). Chạy: python docs/thiet-ke/diagrams/gen.py"""
import html
from pathlib import Path

OUT = Path(__file__).parent
STYLE = {  # fill, stroke
    "box": ("#EEF2FF", "#4F46E5"), "ok": ("#DCFCE7", "#15803D"), "err": ("#FEE2E2", "#B91C1C"),
    "warn": ("#FEF3C7", "#B45309"), "db": ("#E0F2FE", "#0369A1"), "dec": ("#FFF7ED", "#C2410C"),
    "zone": ("#FAFAFA", "#6B7280"), "note": ("#FFFFFF", "#9CA3AF"),
}


def anchor(a, b):
    """Điểm trên biên hình chữ nhật a theo hướng tới tâm b."""
    ax, ay = a["x"] + a["w"] / 2, a["y"] + a["h"] / 2
    bx, by = b["x"] + b["w"] / 2, b["y"] + b["h"] / 2
    dx, dy = bx - ax, by - ay
    if dx == 0 and dy == 0:
        return ax, ay
    sx = (a["w"] / 2) / abs(dx) if dx else float("inf")
    sy = (a["h"] / 2) / abs(dy) if dy else float("inf")
    s = min(sx, sy)
    return ax + dx * s, ay + dy * s


def render(name, title, nodes, edges, W, H):
    N = {n["id"]: n for n in nodes}
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="Helvetica,Arial,sans-serif">',
           '<defs><marker id="ar" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto"><path d="M0,0 L10,4 L0,8 z" fill="#374151"/></marker></defs>',
           f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>',
           f'<text x="20" y="28" font-size="18" font-weight="700" fill="#111827">{html.escape(title)}</text>']
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    for n in sorted(nodes, key=lambda n: n["kind"] != "zone"):
        f, s = STYLE[n["kind"]]
        dash = ' stroke-dasharray="6 4"' if n["kind"] == "zone" else ""
        rx = 18 if n["kind"] == "dec" else 8
        svg.append(f'<rect x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" rx="{rx}" fill="{f}" stroke="{s}" stroke-width="1.6"{dash}/>')
        lines = n["text"].split("\n")
        if n["kind"] == "zone":
            ty = n["y"] + 18
            for i, ln in enumerate(lines):
                svg.append(f'<text x="{n["x"] + 10}" y="{ty + i * 15}" font-size="12" font-weight="700" fill="{s}">{html.escape(ln)}</text>')
        else:
            lh = 15
            ty = n["y"] + n["h"] / 2 - (len(lines) - 1) * lh / 2 + 4
            for i, ln in enumerate(lines):
                w = "700" if i == 0 else "400"
                svg.append(f'<text x="{n["x"] + n["w"] / 2}" y="{ty + i * lh}" font-size="12" text-anchor="middle" font-weight="{w}" fill="#111827">{html.escape(ln)}</text>')
        val = html.escape("<br>".join(html.escape(l) for l in lines), quote=True) if False else "&lt;br&gt;".join(html.escape(l) for l in lines)
        st = (f"rounded=1;whiteSpace=wrap;html=1;fillColor={f};strokeColor={s};fontSize=12;"
              + ("dashed=1;verticalAlign=top;align=left;spacingLeft=8;" if n["kind"] == "zone" else ""))
        cells.append(f'<mxCell id="{n["id"]}" value="{val}" style="{st}" vertex="1" parent="1"><mxGeometry x="{n["x"]}" y="{n["y"]}" width="{n["w"]}" height="{n["h"]}" as="geometry"/></mxCell>')
    for i, e in enumerate(edges):
        a, b = N[e[0]], N[e[1]]
        label = e[2] if len(e) > 2 else ""
        x1, y1 = anchor(a, b)
        x2, y2 = anchor(b, a)
        color = "#B91C1C" if label.startswith("!") else "#374151"
        label = label.lstrip("!")
        svg.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="{color}" stroke-width="1.5" marker-end="url(#ar)"/>')
        if label:
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            tw = len(label) * 6.4 + 8
            svg.append(f'<rect x="{mx - tw / 2:.0f}" y="{my - 9:.0f}" width="{tw:.0f}" height="16" fill="#FFFFFF" opacity="0.92"/>')
            svg.append(f'<text x="{mx:.0f}" y="{my + 3:.0f}" font-size="11" text-anchor="middle" fill="{color}">{html.escape(label)}</text>')
        cells.append(f'<mxCell id="e{i}" value="{html.escape(label)}" style="endArrow=block;html=1;strokeColor={color};fontSize=11;" edge="1" parent="1" source="{e[0]}" target="{e[1]}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    svg.append("</svg>")
    (OUT / f"{name}.svg").write_text("\n".join(svg))
    xml = (f'<mxfile host="app.diagrams.net"><diagram name="{html.escape(title)}"><mxGraphModel dx="1200" dy="800" grid="1" pageWidth="{W}" pageHeight="{H}">'
           f'<root>{"".join(cells)}</root></mxGraphModel></diagram></mxfile>')
    (OUT / f"{name}.drawio").write_text(xml)


def n(id, kind, text, x, y, w, h):
    return dict(id=id, kind=kind, text=text, x=x, y=y, w=w, h=h)


# 1. Luồng đăng ký
flow_nodes = [
    n("cl", "box", "Sinh viên (trình duyệt/k6)\nPOST /register", 330, 50, 220, 50),
    n("ng", "warn", "nginx: limit_req 200 r/s, burst 100\n[điểm nghẽn 1: CPU nginx / giới hạn tốc độ]", 290, 130, 300, 56),
    n("r429", "err", "429 Too Many Requests\n(không tới API/DB)", 700, 130, 190, 56),
    n("api", "warn", "FastAPI (api1 | api2): validate body\n[điểm nghẽn 2: CPU 1 core, pool 20 kết nối]", 290, 220, 300, 56),
    n("r422", "err", "422 / 404\n(body sai, SV/HP không có)", 700, 220, 190, 56),
    n("ins", "db", "BEGIN; INSERT registrations ON CONFLICT\nDO NOTHING (UNIQUE student+course, idem_key)", 250, 310, 380, 56),
    n("dup", "ok", "200 DUPLICATE (trùng)\nhoặc 422 KEY_REUSED", 700, 310, 190, 56),
    n("upd", "dec", "UPDATE courses SET seats_left = seats_left-1\nWHERE id=? AND seats_left > 0 RETURNING\n[điểm nghẽn 3: row lock hàng courses]", 250, 400, 380, 70),
    n("ful", "err", "ROLLBACK -> 409 FULL\n(không bản ghi mồ côi)", 700, 407, 190, 56),
    n("ok", "ok", "COMMIT -> 201 CREATED\nseats_left giảm đúng 1", 300, 510, 280, 50),
    n("pg", "db", "PostgreSQL 16 (1 primary)\n[điểm nghẽn 4: IOPS ghi, fsync]", 300, 590, 280, 50),
]
flow_edges = [("cl", "ng"), ("ng", "r429", "!vượt ngưỡng"), ("ng", "api", "trong ngưỡng"), ("api", "r422", "!sai"),
              ("api", "ins", "hợp lệ"), ("ins", "dup", "conflict"), ("ins", "upd", "inserted"),
              ("upd", "ful", "!0 dòng (hết chỗ)"), ("upd", "ok", "1 dòng"), ("ok", "pg", "ghi WAL")]
render("luong-dang-ky", "Luồng đăng ký học phần và các điểm nghẽn", flow_nodes, flow_edges, 930, 670)

# 2. Mạng Docker
net_nodes = [
    n("zE", "zone", "edge 172.20.0.0/24 (vào từ host)", 20, 50, 200, 330),
    n("zA", "zone", "app 172.20.1.0/24", 250, 50, 330, 330),
    n("zD", "zone", "data 172.20.2.0/24", 610, 50, 250, 330),
    n("zM", "zone", "mon 172.20.3.0/24", 250, 400, 330, 170),
    n("host", "note", "Host (127.0.0.1)\n:8080 nginx\n:3000 grafana\n:9090 prometheus\n:5433 postgres", 35, 90, 170, 110),
    n("k6", "box", "k6 (container tạm)\nchạy trong mạng edge", 35, 240, 170, 60),
    n("ngx", "warn", "nginx 1.27\nedge + app\nround-robin, limit_req", 275, 90, 140, 70),
    n("a1", "box", "api1 FastAPI\napp + data\n1 CPU / 512 MB", 430, 180, 140, 70),
    n("a2", "box", "api2 FastAPI\napp + data\n1 CPU / 512 MB", 430, 270, 140, 70),
    n("rd", "note", "redis 7\n(mở rộng queue)", 275, 290, 120, 60),
    n("pgx", "db", "postgres 16\nchỉ mạng data\n2 CPU / 1 GB\nroles: app_rw, backup_ro", 640, 110, 190, 110),
    n("bk", "note", "backup/*.sh\n(docker exec pg_dump)", 640, 260, 190, 60),
    n("pr", "box", "prometheus\napp + mon", 430, 440, 130, 60),
    n("gf", "box", "grafana\nmon", 275, 440, 120, 60),
]
net_edges = [("host", "ngx", ":8080"), ("k6", "ngx", "http://nginx"), ("ngx", "a1"), ("ngx", "a2"),
             ("a1", "pgx", "SQL"), ("a2", "pgx", "SQL"), ("pr", "a2", "scrape /metrics"), ("gf", "pr"), ("bk", "pgx")]
render("mang", "Sơ đồ mạng và phân vùng (Docker network)", net_nodes, net_edges, 900, 600)

# 3. ER
er_nodes = [
    n("st", "db", "students\nid PK\ncode UNIQUE", 40, 70, 200, 90),
    n("rg", "box", "registrations\nid PK (bigserial)\nstudent_id FK\ncourse_id FK\nidem_key UNIQUE (null được)\ncreated_at timestamptz\nUNIQUE(student_id, course_id)", 320, 50, 260, 150),
    n("cs", "db", "courses\nid PK\ncode UNIQUE\ncapacity >= 0\nseats_left\nCHECK 0 <= seats_left <= capacity", 660, 60, 250, 130),
    n("nt", "note", "Chống đăng ký trùng: UNIQUE(student_id, course_id)\nChống vượt chỉ tiêu: UPDATE ... WHERE seats_left > 0 + CHECK", 260, 240, 420, 50),
]
render("csdl", "Mô hình dữ liệu (ER)", er_nodes, [("st", "rg", "1 - N"), ("cs", "rg", "1 - N")], 940, 320)

# 4. Race: naive vs atomic
race_nodes = [
    n("t1", "err", "NAIVE (check-then-act) — lỗi", 30, 50, 380, 30),
    n("a_r", "box", "A: SELECT seats_left -> 1", 30, 100, 180, 44),
    n("b_r", "box", "B: SELECT seats_left -> 1", 230, 100, 180, 44),
    n("a_w", "warn", "A: INSERT + seats_left = 0", 30, 190, 180, 44),
    n("b_w", "warn", "B: INSERT + seats_left = 0", 230, 190, 180, 44),
    n("bad", "err", "2 bản ghi cho 1 chỗ (vượt chỉ tiêu)\n+ lost update", 90, 280, 260, 50),
    n("t2", "ok", "ATOMIC — đúng", 480, 50, 380, 30),
    n("a2", "box", "A: INSERT; UPDATE\nWHERE seats_left>0\n(giữ row lock)", 480, 100, 180, 60),
    n("b2", "box", "B: INSERT; UPDATE\nWHERE seats_left>0\n(chờ lock)", 680, 100, 180, 60),
    n("a2c", "ok", "A: 1 dòng -> COMMIT\n201 CREATED", 480, 200, 180, 44),
    n("b2c", "err", "B: A commit xong, 0 dòng\nROLLBACK -> 409 FULL", 680, 200, 180, 44),
    n("good", "ok", "đúng 1 bản ghi, seats_left = 0", 540, 280, 260, 50),
]
race_edges = [("a_r", "a_w", "!thấy còn chỗ"), ("b_r", "b_w", "!thấy còn chỗ"), ("a_w", "bad"), ("b_w", "bad"),
              ("a2", "a2c"), ("b2", "b2c", "chờ"), ("a2c", "good"), ("b2c", "good")]
render("race", "Vì sao hai yêu cầu cùng đọc thấy còn một chỗ vẫn gây lỗi", race_nodes, race_edges, 900, 360)
print("ok")
