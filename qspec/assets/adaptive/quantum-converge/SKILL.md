---
name: quantum-converge
description: Diagnostica el informe de la bÃºsqueda adaptativa y comprueba la entrega hÃ­brida en P4.
---

# P4 Â· Convergencia

Comprueba counts-*.json mediante un resumen local. Contrasta frecuencias, restricciones, coste y mejor muestra del lote final con el informe. Para BLOCK compara con la semilla de la rama ganadora y registra cuÃ¡ntos pares varÃ­an. Separa trabajo clÃ¡sico y simulaciÃ³n. En mantenimiento identifica la regla cambiada y la evidencia de regresiÃ³n.

El motor ya refinÃ³ los parÃ¡metros mediante mediciones. No repitas la bÃºsqueda para escoger una corrida mÃ¡s favorable.

Ejecuta qspec replay evidence y revisa report.json. Compara el consumo con budgets, las restricciones originales con selected_ids y los recursos del circuito final con el perfil. Distingue semilla clÃ¡sica y muestras de validaciÃ³n. Verifica la huella de kernel.qasm y conserva counts, source.json y model.json. Las cadenas del simulador se invierten para obtener el orden lÃ³gico.

- FEASIBLE acredita una selecciÃ³n observada. La optimalidad necesita evidencia independiente.
- NO_FEASIBLE_SAMPLE indica que faltaron muestras vÃ¡lidas. No declares el problema inviable.
- RESOURCE_LIMIT indica agotamiento de los candidatos ensayados bajo los lÃ­mites.
- TIME_LIMIT obliga a detenerse. No reinicies el reloj.
- Ante una discrepancia de P2 documenta el defecto, evidencia, regla afectada y regresiÃ³n. Solo corrige la fuente si el perfil aÃºn autoriza reparaciÃ³n y queda presupuesto. Nunca edites el QASM.

Entrega un resumen verificable y anota el resultado de la validación local.
