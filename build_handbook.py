"""Build the bundled A4 edition with Python and ReportLab (Windows or Linux)."""
from functools import lru_cache
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Flowable, Paragraph, Table, TableStyle

from guide import PDF, PRACTICE, SOURCES, TITLE, blocks, public_guide

W, H = A4
MARGIN, TOP, FLOOR = 52, H - 65, 58
WIDTH = W - 2 * MARGIN
INK, TEXT, MUTED, ORANGE, LIGHT, WHITE = map(
    HexColor, ("#152640", "#24354C", "#526682", "#E6541F", "#EEF3FA", "#FFFFFF")
)


def fonts():
    windows = Path("C:/Windows/Fonts")
    if windows.exists():
        names = [windows / f for f in ("segoeui.ttf", "segoeuib.ttf", "seguisym.ttf")]
    else:
        directory = Path("/usr/share/fonts/truetype/dejavu")
        names = [directory / f for f in ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf")]
    for name, file in zip(("Body", "Strong", "Symbolic"), names):
        pdfmetrics.registerFont(TTFont(name, str(file)))


def paragraph(value, size=11.6, bold=False, color=TEXT, leading=None, **options):
    text = escape(value)
    for symbol in "∧∨⊕":
        text = text.replace(symbol, '<font name="Symbolic">' + symbol + '</font>')
    style = ParagraphStyle(
        "book", fontName="Strong" if bold else "Body", fontSize=size,
        leading=leading or size * 1.41, textColor=color, **options,
    )
    return Paragraph(text, style)


def table(rows):
    # Allocate extra width to text columns while leaving binary columns compact.
    weights = [max(5, max(map(len, col)) ** 0.8 * 2) for col in zip(*rows)]
    widths = [WIDTH * w / sum(weights) for w in weights]
    cells = [
        [paragraph(v, 10.4, i == 0, WHITE if i == 0 else INK, alignment=1) for v in row]
        for i, row in enumerate(rows)
    ]
    return Table(cells, colWidths=widths, style=TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [LIGHT, HexColor("#F9FAFC")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))


def label(c, x, y, text, size=10, color=INK, bold=False, align="left"):
    c.setFont("Strong" if bold else "Body", size)
    c.setFillColor(color)
    {"left": c.drawString, "center": c.drawCentredString, "right": c.drawRightString}[align](x, y, text)


class SignalPath(Flowable):
    """Three stages of the worked example for each chapter."""
    def __init__(self, stages):
        super().__init__()
        self.stages = stages
        self.width = WIDTH
        self.height = 63

    def draw(self):
        c = self.canv
        size = (WIDTH - 60) / 3
        for i, (name, value) in enumerate(self.stages):
            x = i * (size + 30)
            c.setFillColor(LIGHT if i < 2 else INK)
            c.roundRect(x, 2, size, 56, 7, fill=1, stroke=0)
            label(c, x+size/2, 39, name, 9.5, MUTED if i < 2 else WHITE, align="center")
            label(c, x+size/2, 15, value, 13, INK if i < 2 else WHITE, True, "center")
            if i:
                c.setLineWidth(1.7)
                c.setStrokeColor(ORANGE)
                c.lines([(x-24, 30, x-6, 30), (x-11, 35, x-6, 30), (x-11, 25, x-6, 30)])


PATHS = {
    "Как процессор распознаёт сигнал": [("Передатчик", "0,4 В"), ("Помеха", "+0,3 В"), ("Приёмник", "0,7 В  →  0")],
    "Отрицательные числа в регистре": [("Число 5", "0101"), ("Инверсия", "1010"), ("Прибавляем 1", "1011")],
    "Как получить сигнал разрешения записи": [("Запрос и готовность", "W = R = 1"), ("Нет остановки", "H = 0"), ("Запись", "E = 1")],
    "Реализация ИЛИ через И-НЕ": [("Входы", "A = 0,  B = 1"), ("После инверсии", "1  и  0"), ("И-НЕ", "Y = 1")],
    "Трассировка сложения": [("Операнды", "0111  +  0011"), ("Сумматор", "1010"), ("Флаги", "C = 0,  V = 1")],
    "Сколько времени есть у сигнала": [("Регистр-источник", "2 нс"), ("Логика", "+7 нс"), ("Установка", "+1 нс")],
    "Регистры учебного процессора": [("Регистр A", "0101"), ("АЛУ", "+ 0001"), ("Новый A", "0110")],
    "Практикум. Выполнение программы": [("Загрузка", "A = 1101"), ("Прибавляем 5", "A = 0010"), ("Запись", "RAM[6] = 0010")],
}


def chapter_items(chapter):
    n = chapter["position"]
    yield "title", paragraph(f'{n:02}   {chapter["title"]}', 22, True, INK, leading=27), 8
    for kind, value in blocks(chapter["content"]):
        if kind in ("heading", "subheading"):
            yield kind, paragraph(value, 15.4 if kind == "heading" else 13.2, True, INK), 6
            if value in PATHS:
                yield "path", SignalPath(PATHS[value]), 8
        elif kind == "formula":
            yield kind, paragraph(value, 12.5, True, INK, alignment=1), 9
        elif kind == "table":
            yield kind, table(value), 9
        elif kind == "solution":
            yield kind, paragraph(value, 10.8, color=MUTED, leftIndent=12), 9
        else:
            yield kind, paragraph(value), 7
    yield "heading", paragraph("Практикум для самопроверки", 15.4, True, ORANGE), 6
    for i, question in enumerate(PRACTICE[n], 1):
        content = f'{n}.{i}   {question["prompt"]}'
        if question["options"]:
            content += "  " + "   /   ".join(question["options"])
        yield "task", paragraph(content, 11.3), 9


def paginate(items):
    """Balance intact paragraphs on A4, favouring breaks before a new section."""
    items = list(items)
    heights = [obj.wrap(WIDTH, H)[1] + gap for _, obj, gap in items]
    capacity = TOP - FLOOR
    headers = ("title", "heading", "subheading", "path")

    @lru_cache(None)
    def best(i):
        if i == len(items):
            return 0, []
        used = 0
        choices = []
        for j in range(i, len(items)):
            used += heights[j]
            if used > capacity:
                break
            if items[j][0] in headers:
                continue
            cost, tails = best(j + 1)
            gap = capacity - used
            if j + 1 < len(items) and items[j+1][0] not in headers:
                cost += 24000 if items[j+1][0] in ("solution", "task") else 3700
            choices.append((cost + gap**2 + 600000, [j+1] + tails))
        return min(choices) if choices else (float("inf"), [])

    cost, ends = best(0)
    if cost == float("inf"):
        raise ValueError("Block does not fit on A4")
    start = 0
    for end in ends:
        yield items[start:end]
        start = end


def page_frame(c, section):
    page = c.getPageNumber()
    label(c, MARGIN, H-39, "СхемаLab", 11.5, INK, True)
    label(c, W-MARGIN, H-39, section, 9.5, MUTED, align="right")
    c.setStrokeColor(HexColor("#D4DFEB"))
    c.setLineWidth(.8)
    c.lines([(MARGIN, H-49, W-MARGIN, H-49), (MARGIN, 46, W-MARGIN, 46)])
    label(c, MARGIN, 28, TITLE, 9, MUTED)
    label(c, W-MARGIN, 28, f"{page:02}", 10, ORANGE, True, "right")


def render(c, section, items):
    page_frame(c, section)
    y = TOP
    for kind, obj, gap in items:
        y -= obj.wrap(WIDTH, H)[1]
        obj.drawOn(c, MARGIN, y)
        if kind == "solution":
            c.setStrokeColor(ORANGE)
            c.setLineWidth(1.6)
            c.line(MARGIN, y, MARGIN, y + obj.height)
        y -= gap
    assert y >= FLOOR - 0.01
    c.showPage()


def cover(c):
    c.setFillColor(INK)
    c.rect(0, 0, W, H, fill=1, stroke=0)
    label(c, MARGIN, H-80, "СхемаLab", 18, WHITE, True)
    label(c, MARGIN, H-184, "ЭЛЕКТРОННОЕ УЧЕБНОЕ ПОСОБИЕ", 12, HexColor("#FF9161"), True)
    for i, line in enumerate(("Схемотехника", "вычислительных", "систем")):
        label(c, MARGIN, H-250-59*i, line, 47, WHITE, True)
    label(c, MARGIN, H-430, "От логических уровней до выполнения программы", 16, WHITE)
    for i in range(8):
        x, y = MARGIN+14+i*58, 122+i*17
        c.setStrokeColor(ORANGE if i % 3 == 0 else HexColor("#6688B2"))
        c.setLineWidth(2)
        c.lines([(x,y, x,y+54), (x,y+54, x+60,y+114), (x+60,y+114, W,y+114)])
        c.circle(x,y,5,fill=0)
        label(c, x, y-28, "10101101"[i], 12, WHITE, True, "center")
    c.showPage()


def contents(c, chapters, starts):
    page_frame(c, "Содержание")
    label(c, MARGIN, H-105, "Содержание", 28, INK, True)
    intro = paragraph("Читайте главы по порядку или выберите нужную тему. В конце каждой главы есть три задания. Сначала решите их самостоятельно, затем сверьтесь с разбором в конце пособия. Нажмите на строку ниже, чтобы перейти к разделу.", 12)
    intro.wrap(WIDTH, H)
    intro.drawOn(c, MARGIN, H-127-intro.height)
    for n, chapter in enumerate(chapters, 1):
        y = H-246-(n-1)*52
        label(c, MARGIN, y, f"{n:02}", 12, ORANGE, True)
        label(c, MARGIN+33, y, chapter, 12, INK, True)
        label(c, W-MARGIN, y, str(starts[n-1]), 12, MUTED, align="right")
        c.line(MARGIN, y-15, W-MARGIN, y-15)
        c.linkRect("", f"part{n}", (MARGIN, y-15, W-MARGIN, y+20), thickness=0)
    c.showPage()


def solutions():
    for n, tasks in PRACTICE.items():
        yield "heading", paragraph(f"Глава {n:02}", 15, True, INK), 6
        for i, question in enumerate(tasks, 1):
            yield "text", paragraph(f'{n}.{i}   {question["answer"]}. {question["solution"]}', 11.3), 8


def references(c):
    page_frame(c, "Литература")
    label(c, MARGIN, H-106, "Материалы для углубления", 24, INK, True)
    for i, (name, url) in enumerate(SOURCES):
        y = H-160-i*68
        label(c, MARGIN, y, name, 12, INK, True)
        label(c, MARGIN, y-20, url, 9, MUTED)
        c.linkURL(url, (MARGIN, y-26, W-MARGIN, y+15), relative=0)
    label(c, MARGIN, H-535, "Обозначения учебного процессора", 17, INK, True)
    legend = table([
        ["Поле", "Смысл"],
        ["PC", "Адрес следующей выборки или текущей команды"],
        ["IR", "Байт выбранной команды"],
        ["A", "Четырёхбитный аккумулятор"],
        ["RAM[n]", "Слово данных по адресу n"],
        ["C, V", "Перенос и знаковое переполнение"],
        ["N, Z", "Старший бит и признак нулевого результата"],
    ])
    _, height = legend.wrap(WIDTH, H)
    legend.drawOn(c, MARGIN, H-552-height)
    c.showPage()


def build():
    fonts()
    chapters = list(public_guide().values())
    pages = [list(paginate(chapter_items(chapter))) for chapter in chapters]
    pages.append(list(paginate(solutions())))
    starts = [3]
    for group in pages:
        starts.append(starts[-1] + len(group))
    titles = [item["title"] for item in chapters] + ["Ответы к практикуму", "Литература и обозначения"]
    PDF.parent.mkdir(exist_ok=True, parents=True)
    c = Canvas(str(PDF), pagesize=A4, invariant=1)
    c.setTitle(TITLE)
    c.setAuthor("СхемаLab")
    cover(c)
    contents(c, titles, starts)
    for n, title in enumerate(titles, 1):
        c.bookmarkPage(f"part{n}")
        c.addOutlineEntry(title, f"part{n}")
        if n == len(titles):
            references(c)
        else:
            for page in pages[n-1]:
                render(c, title, page)
    c.save()
    print(f"{PDF.name}: {starts[-1]} A4 pages, {starts[-2]-3} chapter pages")


if __name__ == "__main__":
    build()
