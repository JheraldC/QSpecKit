---
name: quantum-synthesize
description: Sintetiza el plan QUBO de P2 con el motor local adaptativo y límites comunes.
---

# P3 · Síntesis

Comprueba cardinalidad, índices y dependencias. BLOCK propaga reglas, busca una semilla factible y forma pares de intercambio independientes. Cada rama explora solo una parte del espacio factible. Si no hay pares aptos quedan las alternativas X y XY. Registra rama, semilla y búsqueda clásica.

Lee la constitución, spec.yaml, plan.json y source.json. Si hay discrepancias vuelve a P2. Conserva el orden de ids y el signo de costes.

Ejecuta una única búsqueda con el intérprete de Python 3.12 del entorno y los límites del perfil, por ejemplo

```
python -IB adaptive/qaoa.py source.json --plan plan.json --shots 8192 --trials 8 --max-p 3 --seconds 240 --width 24 --depth 2000 --two 2500
```

No amplíes límites ni uses archivos de referencia. El motor contrasta el modelo con la formulación pública antes de compilar. Si existe cardinalidad puede omitir su penalización solo en el subespacio de peso fijo preparado para XY. El mezclador convencional conserva la penalización.

Registra la ruta de salida y pasa a quantum-converge incluso si no hay muestra válida. Conserva el modelo presentado, el ejecutado, todos los intentos y la huella del QASM.
