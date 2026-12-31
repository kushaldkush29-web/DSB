"""Pure-Python PDF 1.4 generator for Civic Governance Complaint Reports."""

from datetime import datetime, timezone


def _pdf_escape(text):
    s = str(text or "")
    s = s.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    # Keep printable ASCII for standard Helvetica PDF encoding
    return "".join(ch if 32 <= ord(ch) <= 126 else "?" for ch in s)


def _truncate(text, max_len):
    s = str(text or "")
    if len(s) <= max_len:
        return s
    return s[: max_len - 3] + "..."


def build_report_pdf(summary, departments, areas, complaints):
    """Build a valid multi-page PDF report and return bytes."""
    pages_commands = []

    def new_page():
        cmds = []
        # Header banner
        cmds.append("0.04 0.30 0.50 rg 0 740 612 52 re f")
        cmds.append("BT /F2 15 Tf 1 1 1 rg 36 768 Td (Digital Suggestion Box - Municipal Governance Report) Tj ET")
        cmds.append(
            f"BT /F1 9 Tf 0.85 0.93 1 rg 36 752 Td (Generated on {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}) Tj ET"
        )
        return cmds

    cmds = new_page()
    y = 716

    # Summary KPI block
    cmds.append("BT /F2 12 Tf 0.05 0.25 0.45 rg 36 716 Td (Executive Summary) Tj ET")
    y -= 18
    kpis = [
        f"Total Complaints: {summary.get('total', 0)}   |   Waste Management: {summary.get('waste_total', 0)}   |   Road Maintenance: {summary.get('road_total', 0)}",
        f"Pending: {summary.get('pending', 0)}   |   In Progress: {summary.get('in_progress', 0)}   |   Resolved: {summary.get('resolved', 0)}   |   Rejected: {summary.get('rejected', 0)}",
        f"Average Resolution Time: {summary.get('avg_resolution_hours', 0)} hours",
    ]
    for line in kpis:
        cmds.append(f"BT /F1 10 Tf 0.15 0.18 0.22 rg 36 {y} Td ({_pdf_escape(line)}) Tj ET")
        y -= 15

    y -= 10
    cmds.append("BT /F2 12 Tf 0.05 0.25 0.45 rg 36 {y} Td (Department-Wise Breakdown) Tj ET".format(y=y))
    y -= 16
    for d in departments:
        line = f"- {d['department_name']}: Total {d['total']} (Resolved: {d['resolved']}, Pending: {d['pending']})"
        cmds.append(f"BT /F1 9.5 Tf 0.2 0.2 0.2 rg 42 {y} Td ({_pdf_escape(line)}) Tj ET")
        y -= 14

    y -= 10
    cmds.append(f"BT /F2 12 Tf 0.05 0.25 0.45 rg 36 {y} Td (Area-Wise Breakdown) Tj ET")
    y -= 16
    for a in areas[:8]:
        line = f"- {a['area'] or 'Unspecified'}: Total {a['total']} (Resolved: {a['resolved']})"
        cmds.append(f"BT /F1 9.5 Tf 0.2 0.2 0.2 rg 42 {y} Td ({_pdf_escape(line)}) Tj ET")
        y -= 14

    y -= 14
    cmds.append(f"BT /F2 12 Tf 0.05 0.25 0.45 rg 36 {y} Td (Complaint Records) Tj ET")
    y -= 18

    def draw_table_header(cur_cmds, cur_y):
        cur_cmds.append(f"0.92 0.95 0.98 rg 36 {cur_y - 4} 540 16 re f")
        header = "ID              Category           Status        Priority  Area                 Title"
        cur_cmds.append(f"BT /F2 8.5 Tf 0.1 0.2 0.35 rg 40 {cur_y} Td ({_pdf_escape(header)}) Tj ET")
        return cur_y - 16

    y = draw_table_header(cmds, y)

    for c in complaints:
        if y < 56:
            pages_commands.append("\n".join(cmds))
            cmds = new_page()
            y = 712
            y = draw_table_header(cmds, y)

        cid = _truncate(c.get("complaint_id", ""), 14).ljust(15)
        cat = _truncate("Waste" if c.get("category") == "Waste Management" else "Road", 10).ljust(11)
        st = _truncate(c.get("status", ""), 12).ljust(13)
        pr = _truncate(c.get("priority", ""), 8).ljust(9)
        area = _truncate(c.get("area") or c.get("address", ""), 18).ljust(20)
        title = _truncate(c.get("title", ""), 34)
        row_txt = f"{cid} {cat} {st} {pr} {area} {title}"
        cmds.append(f"BT /F3 8 Tf 0.15 0.15 0.15 rg 40 {y} Td ({_pdf_escape(row_txt)}) Tj ET")
        y -= 13

    pages_commands.append("\n".join(cmds))

    # Assemble PDF objects
    objects = []
    # 1: Catalog, 2: Pages, 3: Font F1 (Helvetica), 4: Font F2 (Helvetica-Bold), 5: Font F3 (Courier)
    page_obj_ids = []
    next_id = 6
    content_entries = []

    for stream_body in pages_commands:
        content_id = next_id
        page_id = next_id + 1
        next_id += 2
        page_obj_ids.append(page_id)
        content_entries.append((content_id, page_id, stream_body.encode("latin-1", errors="replace")))

    objects.append((1, b"<< /Type /Catalog /Pages 2 0 R >>"))
    kids_str = " ".join(f"{pid} 0 R" for pid in page_obj_ids)
    objects.append((2, f"<< /Type /Pages /Kids [{kids_str}] /Count {len(page_obj_ids)} >>".encode("ascii")))
    objects.append((3, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))
    objects.append((4, b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>"))
    objects.append((5, b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>"))

    for content_id, page_id, stream_bytes in content_entries:
        c_obj = (
            f"<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream"
        )
        p_obj = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R >> >> "
            f"/Contents {content_id} 0 R >>"
        ).encode("ascii")
        objects.append((content_id, c_obj))
        objects.append((page_id, p_obj))

    objects.sort(key=lambda item: item[0])

    pdf = bytearray(b"%PDF-1.4\n")
    offsets = {0: 0}
    for obj_id, body in objects:
        offsets[obj_id] = len(pdf)
        pdf.extend(f"{obj_id} 0 obj\n".encode("ascii"))
        pdf.extend(body)
        pdf.extend(b"\nendobj\n")

    xref_pos = len(pdf)
    pdf.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    pdf.extend(b"0000000000 65535 f \n")
    for obj_id in range(1, len(objects) + 1):
        pdf.extend(f"{offsets[obj_id]:010d} 00000 n \n".encode("ascii"))

    pdf.extend(
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii")
    )
    return bytes(pdf)
