# QSpecKit

QSpecKit es una metodología que guía a un agente de IA para convertir requisitos en circuitos cuánticos mediante el desarrollo dirigido por especificaciones (SDD).

El proyecto busca evaluar si este enfoque ayuda a generar circuitos que resuelvan el problema planteado y respeten los límites de qubits, profundidad y compuertas de dos qubits.

[Protocolo propuesto](study/PROTOCOL.md) | [Calendario](study/results.csv) | [Revisión](study/review.csv)

Para probar el motor local con Python 3.12 y un entorno virtual activo:

```sh
python -m pip install qiskit==2.6.3 qiskit-aer==0.18.4
python -IB tests/adaptive.py
python -IB adaptive/qaoa.py examples/input.json
```

El generador privado del estudio, el evaluador y las evidencias experimentales quedan fuera de esta distribución.
