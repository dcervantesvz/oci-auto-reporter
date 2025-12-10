#!/usr/bin/env python3
from typing import List, Dict, cast
from pathlib import Path
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet


def export_to_excel(
    rows: List[Dict[str, str]],
    headers: List[str],
    output_path: str,
    sheet_name: str = "Reporte",
) -> str:
    """
    Genera un archivo Excel (.xlsx) con los datos proporcionados.

    Args:
        rows: Lista de diccionarios con los datos.
        headers: Lista de encabezados (columnas).
        output_path: Ruta donde se guardará el archivo.
        sheet_name: Nombre de la hoja en Excel.

    Returns:
        Ruta del archivo generado.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    # Usamos cast para indicar al analizador que wb.active es Worksheet
    ws = cast(Worksheet, wb.active)
    ws.title = sheet_name

    # Escribir encabezados
    ws.append(headers)

    # Escribir filas
    for row in rows:
        ws.append([str(row.get(h, "")) for h in headers])

    # Ajustar ancho de columnas
    for idx, col in enumerate(headers, start=1):
        max_len = max(
            [len(str(col))] + [len(str(r.get(col, ""))) for r in rows]
        ) + 2
        ws.column_dimensions[get_column_letter(idx)].width = min(max_len, 60)

    wb.save(output_path)
    return output_path
