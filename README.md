# QSpecKit v1.0.1

QSpecKit guía el desarrollo de circuitos QAOA para problemas de selección binaria. Vincula un requerimiento con su modelo QUBO, sintetiza el circuito mediante Qiskit y comprueba las muestras con Aer. La inicialización desde una CLI y el uso de plantillas se inspiran en [GitHub Spec Kit](https://github.com/github/spec-kit).

[Inicio rápido](#inicio-rápido) · [Ejemplo completo](#ejemplo-completo) · [Agentes](#agentes) · [Método](#método) · [Resultados y alcance](#resultados-y-alcance)

## Inicio rápido

Instala [uv](https://docs.astral.sh/uv/getting-started/installation/) y dispón de Python 3.12 y conexión al índice de paquetes. Extrae el ZIP y abre la terminal en la carpeta que contiene pyproject.toml. Los comandos siguientes se comprobaron en Windows. La secuencia completa de prueba, incluida la primera descarga, se ejecutó en 48 segundos con uv 0.13.6. El tiempo depende del equipo, la disponibilidad de paquetes y la conexión.

```powershell
uvx --python 3.12 --from . qspec --help
uvx --python 3.12 --from . qspec --version
uvx --python 3.12 --from . qspec check
uvx --python 3.12 --from . qspec init mi-proyecto
uvx --python 3.12 --from . qspec demo evidencia-demo
uvx --python 3.12 --from . qspec replay evidencia-demo
```

También puedes inicializar desde una copia publicada con etiqueta:

~~~powershell
uvx --python 3.12 --from git+https://github.com/JheraldC/QSpecKit.git@v1.0.1 qspec init mi-proyecto
~~~

Omite @v1.0.1 para usar la rama predeterminada. Para reproducibilidad, fija la etiqueta.

El directorio de proyecto y los directorios de salida deben ser nuevos. El primer ejemplo elige Alfa y Gamma, con coste 4. Verás 4096 muestras factibles, 4 qubits, profundidad 24 y 16 puertas de dos qubits en el equipo probado. La salida incluye kernel.qasm, los conteos, el informe del motor y validation.json. Para obtener la primera solución basta ejecutar el comando demo.

## Ejemplo completo

El proyecto inicializado contiene una constitución, cuatro skills y los siguientes archivos que sirven como ejemplo y como punto de partida para nuevas entradas.

| Archivo | Contenido |
|---|---|
| examples/request.md | Selecciona dos pruebas de menor coste. Alfa y Beta son incompatibles. |
| examples/spec.yaml | F1 fija la cardinalidad en dos. F2 expresa la exclusión. |
| examples/input.json | Define las variables Alfa, Beta, Gamma y Delta en ese orden y sus costes 1, 2, 3 y 4. |
| examples/plan.json | Expande el coste y la penalización QUBO. |
| examples/profile.json | Declara las semillas y los límites de recursos y de búsqueda. |

El objetivo es minimizar Σcᵢxᵢ. Se añade 11(Σxᵢ−2)² por cardinalidad y 11x₀x₁ por incompatibilidad. Al expandir, la constante es 44, la parte lineal es [−32, −31, −30, −29], el par (0,1) tiene coeficiente 33 y los demás pares 22. El motor contrasta este plan con la fuente, construye el circuito y guarda las mediciones. El validador local revisa cada cadena con los predicados de la fuente, comprueba los recursos y recalcula el coste de la selección. Para este ejemplo, la inspección clásica de los seis pares posibles da un mínimo factible de 4.

Desde la raíz de la distribución ejecuta el ejemplo inicializado:

```powershell
uvx --python 3.12 --from . qspec synthesize mi-proyecto/examples/input.json mi-proyecto/examples/plan.json mi-proyecto/examples/profile.json evidencia-proyecto
uvx --python 3.12 --from . qspec replay evidencia-proyecto
```

Replay verifica la huella de OpenQASM, reproduce los conteos con la semilla registrada y vuelve a comprobar predicados, coste y recursos. Usa las mismas versiones de Qiskit y Aer para exigir igualdad del histograma.

## Las cuatro skills

Las cuatro instrucciones metodológicas se encuentran en [qspec/assets/skills](qspec/assets/skills).
Cada carpeta lleva el nombre de la skill y contiene un archivo `SKILL.md` con el campo `name`
correspondiente. Este formato permite el descubrimiento por los agentes.

| Skill | Archivo |
|---|---|
| quantum-specify | [SKILL.md](qspec/assets/skills/quantum-specify/SKILL.md) |
| quantum-plan | [SKILL.md](qspec/assets/skills/quantum-plan/SKILL.md) |
| quantum-synthesize | [SKILL.md](qspec/assets/skills/quantum-synthesize/SKILL.md) |
| quantum-converge | [SKILL.md](qspec/assets/skills/quantum-converge/SKILL.md) |

El comando `qspec init` instala estas cuatro carpetas tanto en `.agents/skills/`
(Codex) como en `.claude/skills/` (Claude Code). El directorio `adaptive/`
contiene el motor de síntesis y el inicializador.

## Agentes

Para que los comandos de las skills estén disponibles en el PATH del agente, instala la CLI persistentemente desde la carpeta extraída mediante `uv tool install --python 3.12 .`. Si uv indica que falta su directorio de ejecutables en el PATH, sigue las instrucciones que muestra antes de iniciar el agente. Abre Codex dentro de mi-proyecto. La inicialización instala AGENTS.md y .agents/skills. Pídele que aplique las cuatro skills al requerimiento y que muestre los archivos de cada fase. Para un problema nuevo, coloca request.md, data.json y profile.json en la raíz y deriva los artefactos de ese encargo.

Codex 0.177.4 descubrió y habilitó las cuatro skills con su interfaz local, sin inferencias. Las rutas CLAUDE.md y .claude/skills se generan también para Claude Code. Su descubrimiento en ejecución queda pendiente de prueba porque Claude Code no estaba instalado. El flujo local de inicio rápido funciona sin agente.

## Método

Los seis principios son especificación previa, formalización verificable, abstracción de alto nivel, trazabilidad, validación independiente y refinamiento controlado. La constitución describe las obligaciones. En el flujo público la comprobación es local. En la evaluación científica la independencia se implementó con un juez externo.

| Fase | Skill | Producto |
|---|---|---|
| Especificar | quantum-specify | Especificación y aclaraciones |
| Planificar | quantum-plan | Fuente y QUBO |
| Sintetizar | quantum-synthesize | OpenQASM, conteos e informe |
| Converger | quantum-converge | Validación y diagnóstico |

```mermaid
flowchart LR
  R[Requisitos] --> M[Fuente y QUBO]
  M --> S[Síntesis Qiskit]
  S --> Q[OpenQASM y conteos]
  Q --> V[Validación local]
  V -->|Corregir fuente| M
```

## Resultados y alcance

En el estudio de 60 sesiones ambas condiciones tuvieron 30 aprobaciones automáticas finales. QSpecKit necesitó cero reparaciones frente a dos del agente directo, redujo la profundidad en 28 de 30 comparaciones y consumió 14 372 991 tokens frente a 4 980 370. En 24 qubits obtuvo 0/6 óptimos. El óptimo era alcanzable y su probabilidad de salir en 4096 mediciones fue de aproximadamente una entre 1370 millones. El estudio usó simulación local, selección de pruebas y un protocolo específico. La herramienta busca muestras factibles y la mejor solución observada dentro del presupuesto. La calidad depende de la formulación, la preparación y la estrategia de mezcla.

Consulta [CAMBIOS_RESPECTO_AL_ESTUDIO.md](CAMBIOS_RESPECTO_AL_ESTUDIO.md) para identificar el artefacto evaluado y distinguir el juez del estudio de la validación local. [NOTICE.md](NOTICE.md) detalla derechos y atribuciones. [CITATION.cff](CITATION.cff) contiene los metadatos de cita. La obra propia se distribuye bajo licencia MIT. Usa replay con artefactos de una fuente de confianza.


