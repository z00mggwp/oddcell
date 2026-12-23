> **Note:** This project is no longer actively developed. The code and releases stay available.

# Odd Cell

[![CI](https://github.com/z00mggwp/oddcell/actions/workflows/ci.yml/badge.svg)](https://github.com/z00mggwp/oddcell/actions/workflows/ci.yml)

One wrong cell in the middle of a column is easy to make and hard to see: someone typed a number over a formula, a copied formula points one row too high, a sum stops before the last line. The sheet shows no error, only a wrong result.

Odd Cell is an extension for **LibreOffice Calc** that finds those cells. Click a line in its list and Calc jumps to the cell.

![Odd Cell next to a sheet, with a list of five cells to look at](docs/window.png)

## What it finds

| In the list | Example |
| --- | --- |
| A different formula | `=D6*1.2`, while the cells above and below use `=D5*(1+$B$14)` |
| A number between formulas | `33.75` typed where all others are calculated |
| SUM leaves out E11 | `=SUM(E2:E10)` in E12, although E11 has a number (also AVERAGE, MIN, MAX and COUNT) |
| A number that is text | `20` stored as text, so SUM ignores it |
| #DIV/0!, #REF! … | Only the cell where the error begins, not all that follow from it |

It compares formulas the way Calc copies them: `=A1*2` next to row 1 and `=A2*2` next to row 2 are the same formula. Subtotals inside a column, and columns that have a pattern of their own, are left alone.

It changes nothing in your file and sends nothing anywhere.

## Install

1. Download `oddcell.oxt` from the [latest release](https://github.com/z00mggwp/oddcell/releases/latest).
2. Double-click it, or add it in LibreOffice under **Tools › Extensions** (older versions: Extension Manager).
3. Restart LibreOffice.

Then open a file and choose **Tools › Add-Ons › Find Odd Cells**. It checks every sheet in the file; when there is more than one sheet, each line starts with the sheet name, and clicking a line switches to that sheet. LibreOffice 7.0 or newer. On Linux you may need the package that runs Python extensions, `libreoffice-script-provider-python` on Debian and Ubuntu.

## What it cannot know

- It looks for cells that differ from their neighbours. When a whole column is wrong in the same way, nothing stands out.
- A cell needs at least four neighbours with the same formula, and at least one on each side. The first and the last cell of a column are not compared.
- A cell that is different on purpose is listed too. The list is for you to look at, not a list of mistakes.
- It checks every sheet in the file, up to two million cells per sheet.

The tests install it in the real LibreOffice on Ubuntu 22.04 and 24.04, open the window, click a line and check where Calc goes. It has not been tried on Windows and macOS yet. If you do, [tell me how it went](https://github.com/z00mggwp/oddcell/issues).

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). A sheet with a mistake that it misses is as welcome as code.

[MIT](LICENSE)
