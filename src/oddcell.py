"""Odd Cell: the window in LibreOffice Calc."""
import unohelper
from com.sun.star.awt import XActionListener, XItemListener, XTopWindowListener
from com.sun.star.frame import XDispatch, XDispatchProvider
from com.sun.star.lang import XInitialization, XServiceInfo

import oddcell_rules as rules

NAME = "io.github.z00mggwp.oddcell.Handler"
ERRORS = {501: "Err:501", 502: "Err:502", 503: "#NUM!", 504: "Err:504", 508: "Err:508", 509: "Err:509", 511: "Err:511",
          519: "#VALUE!", 522: "Err:522 (it needs itself)", 523: "Err:523", 524: "#REF!", 525: "#NAME?", 532: "#DIV/0!", 32767: "#N/A"}
LIMIT = 2000000  # cells
FORMULA_ERRORS = 4


def look_at(sheet):
    """All findings of a sheet"""
    cursor = sheet.createCursor()
    cursor.gotoEndOfUsedArea(False)
    end = cursor.RangeAddress
    if (end.EndRow + 1) * (end.EndColumn + 1) > LIMIT:
        raise ValueError("“%s” is too large: %d rows and %d columns." % (sheet.Name, end.EndRow + 1, end.EndColumn + 1))
    area = sheet.getCellRangeByPosition(0, 0, end.EndColumn, end.EndRow)
    errors = {}
    ranges = area.queryFormulaCells(FORMULA_ERRORS)
    for a in ranges.RangeAddresses:
        for r in range(a.StartRow, a.EndRow + 1):
            for c in range(a.StartColumn, a.EndColumn + 1):
                code = sheet.getCellByPosition(c, r).getError()
                errors[r, c] = ERRORS.get(code, "Err:%d" % code)
    return rules.check(area.getFormulaArray(), area.getDataArray(), errors=errors)


class Window(unohelper.Base, XActionListener, XItemListener, XTopWindowListener):
    """Stays open beside the sheet. One click shows the cell."""
    open = None

    def __init__(self, ctx, frame):
        self.ctx, self.frame, self.found = ctx, frame, []
        make = ctx.ServiceManager.createInstanceWithContext
        model = make("com.sun.star.awt.UnoControlDialogModel", ctx)
        model.Title, model.Width, model.Height, model.Closeable, model.Moveable = "Odd Cell", 230, 190, True, True

        def add(kind, name, x, y, w, h, **more):
            m = model.createInstance("com.sun.star.awt.UnoControl%sModel" % kind)
            m.Name, m.PositionX, m.PositionY, m.Width, m.Height = name, x, y, w, h
            for key, value in more.items():
                setattr(m, key, value)
            model.insertByName(name, m)

        add("FixedText", "summary", 8, 8, 214, 12, FontWeight=150.0)
        add("ListBox", "list", 8, 24, 214, 88, Tabstop=True)
        add("FixedText", "detail", 8, 118, 214, 44, MultiLine=True)
        add("Button", "again", 8, 168, 70, 14, Label="Check again")
        add("Button", "close", 172, 168, 50, 14, Label="Close")
        self.dialog = make("com.sun.star.awt.UnoControlDialog", ctx)
        self.dialog.setModel(model)
        self.dialog.createPeer(make("com.sun.star.awt.Toolkit", ctx), frame.getContainerWindow())
        self.dialog.getControl("list").addItemListener(self)
        for name in ("again", "close"):
            self.dialog.getControl(name).ActionCommand = name
            self.dialog.getControl(name).addActionListener(self)
        self.dialog.addTopWindowListener(self)
        parent = frame.getContainerWindow().getPosSize()
        own = self.dialog.getPosSize()
        self.dialog.setPosSize(max(0, parent.Width - own.Width - 60), 180, 0, 0, 3)
        self.check()
        self.dialog.setVisible(True)

    def check(self):
        sheets = self.frame.getController().getModel().Sheets
        names = sheets.ElementNames
        box = self.dialog.getControl("list")
        box.removeItems(0, box.getItemCount())
        try:
            self.found = []
            for name in names:
                sheet = sheets.getByName(name)
                self.found += [(sheet, f) for f in look_at(sheet)]
        except ValueError as e:
            self.found = []
            return self.say(str(e), "Copy the part that you want to check to a new sheet.")
        box.addItems(tuple("%s%s   %s" % (sheet.Name + "!" if len(names) > 1 else "", rules.address(f.row, f.column), f.title)
                           for sheet, f in self.found), 0)
        n = len(self.found)
        if not n:
            where = "this file" if len(names) > 1 else "“%s”" % names[0]
            return self.say("Nothing odd in %s." % where, "All formulas look like their neighbours.")
        where = "" if len(names) > 1 else " in “%s”" % names[0]
        self.say("%d %s%s" % (n, "cell to look at" if n == 1 else "cells to look at", where),
                 "Click a line to go to the cell.")

    def say(self, summary, detail):
        self.dialog.getControl("summary").setText(summary)
        self.dialog.getControl("detail").setText(detail)

    def show(self, index):
        if 0 <= index < len(self.found):
            sheet, f = self.found[index]
            self.dialog.getControl("detail").setText(f.detail)
            controller = self.frame.getController()
            controller.setActiveSheet(sheet)
            controller.select(sheet.getCellByPosition(f.column, f.row))

    def itemStateChanged(self, event):
        self.show(event.Selected)

    def actionPerformed(self, event):
        if event.ActionCommand == "again":
            self.check()
        else:
            self.close()

    def close(self):
        Window.open = None
        self.dialog.dispose()

    def windowClosing(self, event):
        self.close()

    def windowOpened(self, event): pass
    def windowClosed(self, event): pass
    def windowMinimized(self, event): pass
    def windowNormalized(self, event): pass
    def windowActivated(self, event): pass
    def windowDeactivated(self, event): pass
    def disposing(self, event): pass


class Handler(unohelper.Base, XDispatchProvider, XDispatch, XInitialization, XServiceInfo):
    """LibreOffice asks this for the menu entry"""

    def __init__(self, ctx, *args):
        self.ctx, self.frame = ctx, None

    def initialize(self, args):
        if args:
            self.frame = args[0]

    def queryDispatch(self, url, target, flags):
        return self if url.Protocol == "oddcell:" else None

    def queryDispatches(self, requests):
        return tuple(self.queryDispatch(r.FeatureURL, r.FrameName, r.SearchFlags) for r in requests)

    def dispatch(self, url, args):
        if Window.open:
            Window.open.close()
        Window.open = Window(self.ctx, self.frame)

    def addStatusListener(self, listener, url): pass
    def removeStatusListener(self, listener, url): pass
    def getImplementationName(self): return NAME
    def supportsService(self, name): return name == "com.sun.star.frame.ProtocolHandler"
    def getSupportedServiceNames(self): return ("com.sun.star.frame.ProtocolHandler",)


g_ImplementationHelper = unohelper.ImplementationHelper()
g_ImplementationHelper.addImplementation(Handler, NAME, ("com.sun.star.frame.ProtocolHandler",))
