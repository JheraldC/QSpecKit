# QSpecKit · Síntesis adaptativa local

Ejecutar desde la raíz con el entorno de instalación o el entorno 3.12 del laboratorio.

~~~powershell
python -IB adaptive/qaoa.py examples/input.json
~~~

El archivo contiene las decisiones ya formalizadas. El texto por sí solo no es una entrada del optimizador. Se minimiza un vector de costes aditivos con reglas count, must, requires, mutex o cover. Sin count solo se evalúa X. Con count se añade XY con una semilla de cardinalidad fija, mejorada por intercambios que reducen violaciones sin consultar el óptimo. No hay garantía de hallar una semilla que satisfaga todas las reglas. La fase usa Ising diagonal y capas de mezcla con ángulos compartidos. El mezclador XY usa pares vecinos alternos. No se usan variables auxiliares.

Para preparar las cuatro skills de C en una carpeta nueva, con Python 3.12 y dependencias instaladas, usar

~~~powershell
python -IB adaptive/stage.py work/c-nueva
~~~

Abrir la carpeta generada como raíz del agente, suministrar únicamente los requisitos y datos públicos. Esta carpeta es para uso local. No establece una frontera de seguridad. Los modos históricos no se sustituyen. P3 debe indicar --plan plan.json para exigir la comprobación del QUBO. Sin plan, el motor deriva el modelo directamente de las reglas. Las alternativas de penalización y XY se recompilan desde esas reglas.

Presupuesto interno por defecto de 8192 mediciones, hasta ocho candidatos y tres capas, 24 qubits, profundidad 2000 y 2500 puertas de dos qubits. El tiempo de 240 segundos se comprueba entre operaciones, sin interrumpir una llamada a Aer en curso. Son valores técnicos de prueba. Cada búsqueda reserva al menos la mitad de las mediciones para una validación con semilla nueva. Prioriza obtener cinco muestras válidas, luego mejor coste observado y frecuencia de validez. Cinco es una heurística, no una garantía estadística. Se conserva un candidato con menos aciertos si no hay otro. La selección entregada procede exclusivamente del lote final.

Cada carpeta work/adaptive-* conserva input, modelo de origen, modelo del circuito seleccionado, resultados de cada lote e informe. kernel.qasm se entrega sin mediciones. En Qiskit cargar con qasm2.LEGACY_CUSTOM_INSTRUCTIONS, añadir medidas y leer q0 como primer bit lógico. El coste usa la escala del archivo de entrada.

Pruebas internas sin agentes

~~~powershell
python -IB tests/adaptive.py
python -IB internal/check_adaptive.py
~~~

La calibración utiliza PaintControl y restricciones propias. El programa de control calcula la referencia después de la búsqueda. Comprueba dos lotes adicionales de 4096 sobre el circuito fijo fuera del presupuesto de selección. No son repeticiones del agente. No publicar entradas ni referencias privadas.
