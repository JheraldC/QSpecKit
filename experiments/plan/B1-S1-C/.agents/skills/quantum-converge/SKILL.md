---
name: quantum-converge
description: Interpreta en P4 la validación externa y aplica QBugFind y QBugFix en la fuente.
---

# quantum-converge

Consulta CONSTITUTION.md en cada turno y sigue el esquema del supervisor.

Consulta el diagnóstico acotado y la fuente entregada. Si el supervisor cierra el caso, no produzcas un veredicto. Si abre una reparación, identifica el primer requisito afectado, tipo de defecto, ubicación, síntoma y evidencia mediante QBugFind. Distingue hechos de hipótesis. Con QBugFix propón la modificación mínima y su regresión en el mismo JSON diagnose. Nunca retoques un QASM ni uses nuevos shots. Vuelve al origen indicado, conserva el intento previo y solicita una síntesis nueva dentro del límite. Un segundo fallo es definitivo.
