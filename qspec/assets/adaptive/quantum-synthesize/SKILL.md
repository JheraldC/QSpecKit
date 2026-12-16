---
name: quantum-synthesize
description: Sintetiza el plan QUBO de P2 con el motor local adaptativo y lÃ­mites comunes.
---

# P3 Â· SÃ­ntesis

Comprueba cardinalidad, Ã­ndices y dependencias. BLOCK propaga reglas, busca una semilla factible y forma pares de intercambio independientes. Cada rama explora solo una parte del espacio factible. Si no hay pares aptos quedan las alternativas X y XY. Registra rama, semilla y bÃºsqueda clÃ¡sica.

Lee la constituciÃ³n, spec.yaml, plan.json y source.json. Si hay discrepancias vuelve a P2. Conserva el orden de ids y el signo de costes.

Ejecuta una Ãºnica bÃºsqueda con el intÃ©rprete de Python 3.12 del entorno y los lÃ­mites del perfil, por ejemplo

```
qspec synthesize source.json plan.json profile.json evidence
```

No amplÃ­es lÃ­mites ni uses archivos de referencia. El motor contrasta el modelo con la formulaciÃ³n pÃºblica antes de compilar. Si existe cardinalidad puede omitir su penalizaciÃ³n solo en el subespacio de peso fijo preparado para XY. El mezclador convencional conserva la penalizaciÃ³n.

Registra la ruta de salida y pasa a quantum-converge incluso si no hay muestra vÃ¡lida. Conserva el modelo presentado, el ejecutado, todos los intentos y la huella del QASM.
