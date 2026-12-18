---
name: quantum-converge
description: Diagnostica el informe de la búsqueda adaptativa y comprueba la entrega híbrida en P4.
---

# P4 · Convergencia

Comprueba counts-*.json mediante un resumen local. Contrasta frecuencias, restricciones, coste y mejor muestra del lote final con el informe. Para BLOCK compara con la semilla de la rama ganadora y registra cuántos pares varían. Separa trabajo clásico y simulación. En mantenimiento identifica la regla cambiada y la evidencia de regresión.

El motor ya refinó los parámetros mediante mediciones. No repitas la búsqueda para escoger una corrida más favorable.

Ejecuta qspec replay evidence y revisa report.json. Compara el consumo con budgets, las restricciones originales con selected_ids y los recursos del circuito final con el perfil. Distingue semilla clásica y muestras de validación. Verifica la huella de kernel.qasm y conserva counts, source.json y model.json. Las cadenas del simulador se invierten para obtener el orden lógico.

- FEASIBLE acredita una selección observada. La optimalidad necesita evidencia independiente.
- NO_FEASIBLE_SAMPLE indica que faltaron muestras válidas. No declares el problema inviable.
- RESOURCE_LIMIT indica agotamiento de los candidatos ensayados bajo los límites.
- TIME_LIMIT obliga a detenerse. No reinicies el reloj.
- Ante una discrepancia de P2 documenta el defecto, evidencia, regla afectada y regresión. Solo corrige la fuente si el perfil aún autoriza reparación y queda presupuesto. Nunca edites el QASM.

Entrega un resumen verificable y anota el resultado de la validación local.
