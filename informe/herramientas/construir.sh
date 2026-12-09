#!/usr/bin/env bash
# Genera informe/salida/709_ProyectoFinal_Torres_Garcia.docx y .pdf  (ejecutar desde la raíz del proyecto)
set -e
OUT=informe/salida; mkdir -p $OUT
NOMBRE=709_ProyectoFinal_Torres_Garcia
RAIZ="$(wslpath -w "$PWD" 2>/dev/null || pwd)"
D() { docker.exe run --rm -v "$RAIZ:/w" -w /w "$@"; }
D --entrypoint sh pandoc/core:3.5 -c "pandoc -o $OUT/referencia.docx --print-default-data-file reference.docx"
D informe-tools python informe/herramientas/estilos.py referencia $OUT/referencia.docx
D pandoc/core:3.5 informe/01_inicio.md informe/02_diseno.md informe/03_gestion.md \
   --from markdown+pipe_tables+fenced_divs+raw_attribute --resource-path=informe \
   --reference-doc=$OUT/referencia.docx -o $OUT/$NOMBRE.docx
D informe-tools python informe/herramientas/estilos.py final $OUT/$NOMBRE.docx
D informe-tools /usr/bin/python3 informe/herramientas/uno_pdf.py $OUT/$NOMBRE.docx $OUT/$NOMBRE.pdf
