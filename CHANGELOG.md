# Changelog

## 0.2.0

- Checks every sheet in the file, not only the sheet that is open. With more than one sheet, each line starts with the sheet name, and clicking a line switches to that sheet. Thanks to dantebo3010

## 0.1.0

First version. Finds, in the sheet that is open in LibreOffice Calc:

- formulas that differ from their neighbours
- typed numbers between formulas
- SUM, AVERAGE, MIN, MAX and COUNT that stop before the last number
- numbers that are stored as text
- the cell where an error begins
