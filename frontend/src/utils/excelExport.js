import * as XLSX from 'xlsx';

/**
 * Xuất nhiều bảng dữ liệu thành một file Excel (.xlsx) gồm nhiều sheet.
 * @param {{ name: string, rows: Array<Array<string | number | boolean | null | undefined>> }[]} sheets
 * @param {string} filename
 */
export function exportWorkbookToExcel(sheets, filename) {
  const workbook = XLSX.utils.book_new();
  sheets.forEach(({ name, rows }) => {
    const safeName = String(name || 'Sheet').replace(/[\\/?*[\]:]/g, ' ').trim().slice(0, 31) || 'Sheet';
    const sheetRows = Array.isArray(rows) && rows.length > 0 ? rows : [['Không có dữ liệu']];
    const worksheet = XLSX.utils.aoa_to_sheet(sheetRows);
    XLSX.utils.book_append_sheet(workbook, worksheet, safeName);
  });
  const finalName = filename.endsWith('.xlsx') ? filename : `${filename}.xlsx`;
  XLSX.writeFile(workbook, finalName);
}
