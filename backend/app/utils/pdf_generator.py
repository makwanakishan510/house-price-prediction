# pyright: reportMissingImports=false
# pyright: reportMissingModuleSource=false
# pyright: reportGeneralTypeIssues=false
"""
PDF Generator for House Price Prediction System
Implements Section 3.4 (Report Design) using ReportLab
Produces professional PDF documents for all 6 system reports.
"""

import io
from datetime import datetime, timezone
from reportlab.lib.pagesizes import letter, A4, landscape, portrait
from reportlab.lib import colors
from reportlab.pdfgen import canvas
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether, HRFlowable
)
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch

# ----------------------------------------------------------------------
# Color Palette (Matching HousePredict 2.0 Design System)
# ----------------------------------------------------------------------
PRIMARY_COLOR = colors.HexColor("#0284C7")      # Cyan Primary
NAVY_DARK = colors.HexColor("#0B192C")          # Dark Navy
TEXT_MAIN = colors.HexColor("#0F172A")          # Main Text
TEXT_MUTED = colors.HexColor("#475569")         # Muted Slate
BORDER_COLOR = colors.HexColor("#CBD5E1")       # Border Slate
BG_LIGHT = colors.HexColor("#F8FAFC")           # Light Background
BG_TINT = colors.HexColor("#E0F2FE")            # Light Cyan Tint
SUCCESS_COLOR = colors.HexColor("#059669")      # Green
AMBER_COLOR = colors.HexColor("#D97706")        # Amber

def format_inr(val):
    """Format numeric value into Indian Rupee style currency string (e.g. ₹65,00,000)"""
    if val is None or val == "":
        return "N/A"
    try:
        num = float(val)
    except (ValueError, TypeError):
        return str(val)

    is_neg = num < 0
    num = abs(num)
    cents = f"{num:.2f}".split('.')[1]
    whole = int(num)
    s = str(whole)

    if len(s) <= 3:
        formatted = s
    else:
        last3 = s[-3:]
        remaining = s[:-3]
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        formatted = ",".join(groups) + "," + last3

    if cents != "00":
        formatted += f".{cents}"
    sign = "-" if is_neg else ""
    return f"₹{sign}{formatted}"

def format_report_date(dt_val):
    """Format dates consistently for report tables"""
    if not dt_val:
        return "N/A"
    if isinstance(dt_val, str):
        # Truncate time if isoformat or long string
        if "T" in dt_val:
            dt_val = dt_val.split("T")[0]
        elif " " in dt_val:
            dt_val = dt_val.split(" ")[0]
        try:
            parsed = datetime.strptime(dt_val, "%Y-%m-%d")
            return parsed.strftime("%d-%m-%Y")
        except Exception:
            return dt_val
    if hasattr(dt_val, "strftime"):
        return dt_val.strftime("%d-%m-%Y")
    return str(dt_val)


class NumberedCanvas(canvas.Canvas):
    """
    Two-pass canvas to dynamically inject 'Page X of Y' on all pages
    along with running header and footer.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count):
        self.saveState()
        width = self._pagesize[0]
        height = self._pagesize[1]
        
        # Bottom footer line
        self.setStrokeColor(BORDER_COLOR)
        self.setLineWidth(0.6)
        self.line(36, 36, width - 36, 36)

        # Footer Left: System identity
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(PRIMARY_COLOR)
        self.drawString(36, 24, "HOUSE PREDICT 2.0")
        self.setFont("Helvetica", 8)
        self.setFillColor(TEXT_MUTED)
        self.drawString(135, 24, "• House Price Prediction System • Section 3.4 Official Report")

        # Footer Right: Page X of Y
        page_str = f"Page {self._pageNumber} of {page_count}"
        self.drawRightString(width - 36, 24, page_str)

        self.restoreState()


class ReportPDFBuilder:
    """
    Builds professional PDF reports matching Section 3.4 of the project documentation.
    """
    def __init__(self, report_title, report_id, generated_by="System Administrator", orientation="landscape"):
        self.report_title = report_title
        self.report_id = report_id
        self.generated_by = generated_by
        self.orientation = orientation
        self.buffer = io.BytesIO()
        
        if orientation == "portrait":
            self.pagesize = portrait(letter)
            self.usable_width = 8.5 * inch - 72  # 540 pt
        else:
            self.pagesize = landscape(letter)
            self.usable_width = 11.0 * inch - 72  # 720 pt

        self.styles = getSampleStyleSheet()
        self._setup_custom_styles()

    def _setup_custom_styles(self):
        self.styles.add(ParagraphStyle(
            'ReportSystemName',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=11,
            leading=13,
            textColor=PRIMARY_COLOR,
            textTransform='uppercase',
            spaceAfter=2
        ))
        self.styles.add(ParagraphStyle(
            'ReportHeaderTitle',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=19,
            leading=23,
            textColor=NAVY_DARK,
            spaceAfter=4
        ))
        self.styles.add(ParagraphStyle(
            'ReportMetaLabel',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=TEXT_MUTED
        ))
        self.styles.add(ParagraphStyle(
            'ReportMetaValue',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            textColor=TEXT_MAIN
        ))
        self.styles.add(ParagraphStyle(
            'TableHeader',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8,
            leading=10,
            textColor=colors.white,
            alignment=1  # Centered
        ))
        self.styles.add(ParagraphStyle(
            'TableCell',
            parent=self.styles['Normal'],
            fontName='Helvetica',
            fontSize=7.5,
            leading=9.5,
            textColor=TEXT_MAIN
        ))
        self.styles.add(ParagraphStyle(
            'TableCellBold',
            parent=self.styles['TableCell'],
            fontName='Helvetica-Bold',
            textColor=NAVY_DARK
        ))
        self.styles.add(ParagraphStyle(
            'TableCellCenter',
            parent=self.styles['TableCell'],
            alignment=1
        ))
        self.styles.add(ParagraphStyle(
            'TableCellRight',
            parent=self.styles['TableCell'],
            alignment=2
        ))
        self.styles.add(ParagraphStyle(
            'SummaryKey',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11,
            textColor=NAVY_DARK
        ))
        self.styles.add(ParagraphStyle(
            'SummaryVal',
            parent=self.styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=12,
            textColor=PRIMARY_COLOR
        ))

    def _build_header_flowable(self, subtitle=None, filters_desc=None):
        """Build top banner block with system name, report title, and metadata grid"""
        now_str = datetime.now(timezone.utc).strftime("%d-%b-%Y %H:%M:%S UTC")
        
        header_table_data = [
            [
                Paragraph("HOUSE PRICE PREDICTION SYSTEM", self.styles['ReportSystemName']),
                Paragraph(f"<b>Report ID:</b> {self.report_id}", self.styles['ReportMetaValue'])
            ],
            [
                Paragraph(self.report_title, self.styles['ReportHeaderTitle']),
                Paragraph(f"<b>Generated:</b> {now_str}", self.styles['ReportMetaValue'])
            ],
            [
                Paragraph(subtitle or "Official Dynamic System Report • Section 3.4 Report Design", self.styles['ReportMetaLabel']),
                Paragraph(f"<b>Generated By:</b> {self.generated_by}", self.styles['ReportMetaValue'])
            ]
        ]
        if filters_desc:
            header_table_data.append([
                Paragraph(f"<b>Active Filters:</b> {filters_desc}", self.styles['ReportMetaLabel']),
                Paragraph("<b>Classification:</b> Operational System Report", self.styles['ReportMetaValue'])
            ])

        col_w1 = self.usable_width * 0.65
        col_w2 = self.usable_width * 0.35
        header_table = Table(header_table_data, colWidths=[col_w1, col_w2])
        header_table.setStyle(TableStyle([
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ('TOPPADDING', (0, 0), (-1, -1), 1),
            ('LEFTPADDING', (0, 0), (-1, -1), 0),
            ('RIGHTPADDING', (0, 0), (-1, -1), 0),
        ]))
        return header_table

    def _build_summary_cards(self, summary_items):
        """
        Build a horizontal card table for key summary metrics
        summary_items: list of (label, value) tuples
        """
        if not summary_items:
            return None

        n = len(summary_items)
        col_w = self.usable_width / n
        labels_row = [Paragraph(item[0], self.styles['SummaryKey']) for item in summary_items]
        vals_row = [Paragraph(str(item[1]), self.styles['SummaryVal']) for item in summary_items]
        
        table = Table([labels_row, vals_row], colWidths=[col_w] * n)
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, -1), BG_LIGHT),
            ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ('TOPPADDING', (0, 0), (-1, -1), 5),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ]))
        return table

    def generate_table_report(self, headers, rows_data, col_widths, summary_items=None, subtitle=None, filters_desc=None):
        """
        Assemble and build the full document.
        headers: list of column header titles
        rows_data: list of row lists (strings or Paragraphs)
        col_widths: list of column widths in points
        """
        doc = SimpleDocTemplate(
            self.buffer,
            pagesize=self.pagesize,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=48
        )
        story = []

        # Header Block
        story.append(self._build_header_flowable(subtitle=subtitle, filters_desc=filters_desc))
        story.append(Spacer(1, 8))
        story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY_COLOR, spaceBefore=2, spaceAfter=8))

        # Summary Bar
        if summary_items:
            cards = self._build_summary_cards(summary_items)
            if cards:
                story.append(cards)
                story.append(Spacer(1, 10))

        # Data Table
        table_rows = []
        # Header row
        header_cells = [Paragraph(f"<b>{h}</b>", self.styles['TableHeader']) for h in headers]
        table_rows.append(header_cells)

        if not rows_data:
            empty_p = Paragraph("<i>No records found matching the specified report criteria.</i>", self.styles['TableCellCenter'])
            table_rows.append([empty_p] + [""] * (len(headers) - 1))
            t = Table(table_rows, colWidths=col_widths, repeatRows=1)
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
                ('SPAN', (0, 1), (-1, 1)),
                ('ALIGN', (0, 1), (-1, 1), 'CENTER'),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
                ('TOPPADDING', (0, 1), (-1, 1), 16),
                ('BOTTOMPADDING', (0, 1), (-1, 1), 16),
            ]))
        else:
            for row in rows_data:
                formatted_row = []
                for idx, cell in enumerate(row):
                    if isinstance(cell, Paragraph):
                        formatted_row.append(cell)
                    else:
                        # Auto format cells
                        s = str(cell) if cell is not None else "N/A"
                        # Right align numbers and prices
                        if s.startswith("₹") or (s.replace(".", "", 1).replace(",", "").isdigit() and len(s) > 3):
                            formatted_row.append(Paragraph(s, self.styles['TableCellRight']))
                        elif s in ("Available", "Active", "Successful"):
                            formatted_row.append(Paragraph(f"<font color='#059669'><b>{s}</b></font>", self.styles['TableCellCenter']))
                        elif s in ("Pending", "Token Paid"):
                            formatted_row.append(Paragraph(f"<font color='#D97706'><b>{s}</b></font>", self.styles['TableCellCenter']))
                        elif s in ("Sold", "Failed"):
                            formatted_row.append(Paragraph(f"<font color='#DC2626'><b>{s}</b></font>", self.styles['TableCellCenter']))
                        else:
                            formatted_row.append(Paragraph(s, self.styles['TableCell']))
                table_rows.append(formatted_row)

            t = Table(table_rows, colWidths=col_widths, repeatRows=1)
            t_style = [
                ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, 0), 5),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 5),
                ('TOPPADDING', (0, 1), (-1, -1), 4),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
                ('LEFTPADDING', (0, 0), (-1, -1), 4),
                ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ]
            # Alternating row colors
            for r in range(1, len(table_rows)):
                if r % 2 == 0:
                    t_style.append(('BACKGROUND', (0, r), (-1, r), BG_LIGHT))
                else:
                    t_style.append(('BACKGROUND', (0, r), (-1, r), colors.white))
            t.setStyle(TableStyle(t_style))

        story.append(t)
        doc.build(story, canvasmaker=NumberedCanvas)
        self.buffer.seek(0)
        return self.buffer.getvalue()

    def generate_summary_report(self, summary_metrics, category_distribution=None, filters_desc=None):
        """
        Specialized layout for Report 6 (Admin Summary Report - Table 3.17)
        """
        doc = SimpleDocTemplate(
            self.buffer,
            pagesize=self.pagesize,
            leftMargin=40,
            rightMargin=40,
            topMargin=36,
            bottomMargin=48
        )
        story = []

        # Header Block
        story.append(self._build_header_flowable(
            subtitle="Executive KPI & Platform Operational Summary • Section 3.4.6 Table 3.17",
            filters_desc=filters_desc
        ))
        story.append(Spacer(1, 10))
        story.append(HRFlowable(width="100%", thickness=1.5, color=PRIMARY_COLOR, spaceBefore=2, spaceAfter=12))

        # Main 7 Documented Metrics Table (Table 3.17)
        section_heading = Paragraph("<b>Core Platform System Metrics (Section 3.4.6 Table 3.17)</b>", self.styles['ReportHeaderTitle'])
        story.append(section_heading)
        story.append(Spacer(1, 6))

        table_data = [
            [
                Paragraph("<b>Report Item</b>", self.styles['TableHeader']),
                Paragraph("<b>Information Shown / Description</b>", self.styles['TableHeader']),
                Paragraph("<b>Metric Count / Value</b>", self.styles['TableHeader'])
            ]
        ]
        
        # summary_metrics: list of dicts with keys: item, info, value
        for m in summary_metrics:
            table_data.append([
                Paragraph(f"<b>{m['item']}</b>", self.styles['TableCellBold']),
                Paragraph(m['info'], self.styles['TableCell']),
                Paragraph(f"<b>{m['value']}</b>", self.styles['TableCellCenter'])
            ])

        col_w = [140, 260, 140] if self.orientation == "portrait" else [180, 360, 180]
        summary_table = Table(table_data, colWidths=col_w)
        s_style = [
            ('BACKGROUND', (0, 0), (-1, 0), PRIMARY_COLOR),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('RIGHTPADDING', (0, 0), (-1, -1), 8),
            ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
            ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
        ]
        for r in range(1, len(table_data)):
            if r % 2 == 0:
                s_style.append(('BACKGROUND', (0, r), (-1, r), BG_LIGHT))
            else:
                s_style.append(('BACKGROUND', (0, r), (-1, r), colors.white))
        summary_table.setStyle(TableStyle(s_style))
        story.append(summary_table)
        story.append(Spacer(1, 18))

        # Additional Category breakdown if available
        if category_distribution:
            cat_heading = Paragraph("<b>Property Inventory Distribution by Category</b>", self.styles['ReportHeaderTitle'])
            story.append(cat_heading)
            story.append(Spacer(1, 6))

            cat_table_data = [
                [
                    Paragraph("<b>Category Name</b>", self.styles['TableHeader']),
                    Paragraph("<b>Total Listings</b>", self.styles['TableHeader']),
                    Paragraph("<b>Available</b>", self.styles['TableHeader']),
                    Paragraph("<b>Token Paid / Sold</b>", self.styles['TableHeader'])
                ]
            ]
            for c in category_distribution:
                cat_table_data.append([
                    Paragraph(f"<b>{c['name']}</b>", self.styles['TableCellBold']),
                    Paragraph(str(c['total']), self.styles['TableCellCenter']),
                    Paragraph(str(c['available']), self.styles['TableCellCenter']),
                    Paragraph(str(c['booked_sold']), self.styles['TableCellCenter'])
                ])
            cat_col_w = [220, 105, 105, 110] if self.orientation == "portrait" else [300, 140, 140, 140]
            cat_table = Table(cat_table_data, colWidths=cat_col_w)
            c_style = [
                ('BACKGROUND', (0, 0), (-1, 0), NAVY_DARK),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 5),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
                ('LEFTPADDING', (0, 0), (-1, -1), 8),
                ('RIGHTPADDING', (0, 0), (-1, -1), 8),
                ('BOX', (0, 0), (-1, -1), 1, BORDER_COLOR),
                ('INNERGRID', (0, 0), (-1, -1), 0.5, BORDER_COLOR),
            ]
            for r in range(1, len(cat_table_data)):
                if r % 2 == 0:
                    c_style.append(('BACKGROUND', (0, r), (-1, r), BG_LIGHT))
                else:
                    c_style.append(('BACKGROUND', (0, r), (-1, r), colors.white))
            cat_table.setStyle(TableStyle(c_style))
            story.append(cat_table)

        doc.build(story, canvasmaker=NumberedCanvas)
        self.buffer.seek(0)
        return self.buffer.getvalue()
