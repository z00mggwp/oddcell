"""Uses the installed extension in the real LibreOffice, like a person would. Runs with the Python that knows uno."""
import subprocess
import sys
import time

import uno
from com.sun.star.accessibility.AccessibleRole import LIST, LIST_ITEM as ITEM


ROWS = [("Item", "Pieces", "Price", "Total", "With tax")] + [
    (name, pieces, price, "=B%d*C%d" % (i + 2, i + 2), "=D%d*(1+$B$14)" % (i + 2)) for i, (name, pieces, price) in enumerate(
        [("Coffee", 12, 8.5), ("Tea", 7, 4.2), ("Sugar", 20, 1.1), ("Milk", 30, 0.95), ("Cups", 6, 3.4), ("Spoons", 24, 0.6),
         ("Napkins", 15, 2.25), ("Biscuits", 18, 2.8), ("Filters", 10, 3.1), ("Syrup", 4, 6.75)])]


def connect():
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext("com.sun.star.bridge.UnoUrlResolver", local)
    for _ in range(60):
        try:
            return resolver.resolve("uno:socket,host=127.0.0.1,port=2002;urp;StarOffice.ComponentContext")
        except Exception:
            time.sleep(1)
    sys.exit("LibreOffice does not answer")


ctx = connect()
make = ctx.ServiceManager.createInstanceWithContext
desktop = make("com.sun.star.frame.Desktop", ctx)
doc = desktop.loadComponentFromURL("private:factory/scalc", "_blank", 0, ())
sheet = doc.Sheets.getByIndex(0)
sheet.Name = "Cafe"
for r, row in enumerate(ROWS):
    for c, cell in enumerate(row):
        spot = sheet.getCellByPosition(c, r)
        if isinstance(cell, str):
            spot.setFormula(cell)
        else:
            spot.setValue(cell)
for name, text in (("A12", "Sum"), ("D12", "=SUM(D2:D11)"), ("E12", "=SUM(E2:E10)"), ("A14", "Tax"), ("E6", "=D6*1.2"),
                   ("C15", "=1/0"), ("D15", "=C15+1")):
    sheet.getCellRangeByName(name).setFormula(text)
sheet.getCellRangeByName("B14").setValue(0.2)
sheet.getCellRangeByName("D8").setValue(33.75)
sheet.getCellRangeByName("B4").setString("20")


def dispatch():
    url = uno.createUnoStruct("com.sun.star.util.URL")
    url.Complete = "oddcell:check"
    url = make("com.sun.star.util.URLTransformer", ctx).parseStrict(url)[1]
    frame = doc.CurrentController.Frame
    d = frame.queryDispatch(url, "_self", 0)
    assert d, "LibreOffice does not know the extension"
    d.dispatch(url, ())
    time.sleep(2)


def window():
    """The dialog as an accessible tree, which is also what a screen reader gets"""
    toolkit = make("com.sun.star.awt.Toolkit", ctx)
    for i in range(toolkit.getTopWindowCount()):
        context = toolkit.getTopWindow(i).getAccessibleContext()
        if context.getAccessibleName() == "Odd Cell":
            return context
    sys.exit("The window did not open")


def walk(context):
    yield context
    for i in range(min(200, context.getAccessibleChildCount())):
        child = context.getAccessibleChild(i)
        if child:
            yield from walk(child.getAccessibleContext())



dispatch()
nodes = list(walk(window()))
lines = [n.getAccessibleName() for n in nodes if n.getAccessibleRole() == ITEM]
print("RESULT", [n.getAccessibleName() for n in nodes if n.getAccessibleName()])
expected = ["B4   A number that is text", "C15   #DIV/0!", "D8   A number between formulas", "E6   A different formula", "E12   SUM leaves out E11"]
assert lines == expected, lines

box = next(n for n in nodes if n.getAccessibleRole() == LIST)
box.selectAccessibleChild(2)
time.sleep(1)
print("RESULT selected", doc.CurrentSelection.AbsoluteName)
subprocess.run(["import", "-window", "root", sys.argv[1]], check=False)

# A mistake on a second sheet is found too, and clicking it goes there
doc.Sheets.insertNewByName("Bakery", 1)
bakery = doc.Sheets.getByName("Bakery")
for r in range(5):
    bakery.getCellByPosition(1, r).setValue(r + 2)
    bakery.getCellByPosition(2, r).setValue(3)
    bakery.getCellByPosition(3, r).setFormula("=B%d*C%d" % (r + 1, r + 1))
bakery.getCellByPosition(3, 2).setValue(12)
dispatch()
nodes = list(walk(window()))
lines = [n.getAccessibleName() for n in nodes if n.getAccessibleRole() == ITEM]
assert lines == ["Cafe!" + line for line in expected] + ["Bakery!D3   A number between formulas"], lines
box = next(n for n in nodes if n.getAccessibleRole() == LIST)
box.selectAccessibleChild(len(lines) - 1)
time.sleep(1)
print("RESULT selected", doc.CurrentSelection.AbsoluteName)
assert doc.CurrentController.ActiveSheet.Name == "Bakery"
assert doc.CurrentSelection.AbsoluteName.endswith("$D$3")

sheet.getCellRangeByName("D8").setFormula("=B8*C8")
sheet.getCellRangeByName("E6").setFormula("=D6*(1+$B$14)")
sheet.getCellRangeByName("E12").setFormula("=SUM(E2:E11)")
sheet.getCellRangeByName("B4").setValue(20)
sheet.getCellRangeByName("C15").setFormula("")
sheet.getCellRangeByName("D15").setFormula("")
bakery.getCellByPosition(3, 2).setFormula("=B3*C3")
dispatch()
names = [n.getAccessibleName() for n in walk(window())]
assert any("Nothing odd in this file" in n for n in names), names

# A large sheet
big = doc.Sheets
big.insertNewByName("Big", 2)
other = big.getByName("Big")
n = 20000
area = other.getCellRangeByName("A1:D%d" % n)
area.setFormulaArray(tuple(("1", "2", "=A%d*B%d" % (i, i), "=C%d+1" % i) for i in range(1, n + 1)))
other.getCellRangeByName("C9999").setValue(5)
doc.CurrentController.setActiveSheet(other)
start = time.time()
dispatch()
seconds = time.time() - start - 2
print("RESULT %d cells in %.1f s" % (4 * n, seconds))
assert seconds < 15
assert [m.getAccessibleName() for m in walk(window()) if m.getAccessibleRole() == ITEM] == ["Big!C9999   A number between formulas"]
print("RESULT everything works")
doc.setModified(False)
doc.close(True)
