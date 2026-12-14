# QSpecKit 11 · Prototipo reproducible

TAIS 2026-B · Universidad Nacional de San Agustín de Arequipa · 13 de diciembre de 2026

**Resultado D1**. Una sesión interactiva de Codex produjo un QUBO a partir del encargo. El primer intento omitió deliberadamente una exclusión. El juez rechazó la entrega aunque la selección final coincidía con el óptimo. Tras corregir el modelo y sintetizar de nuevo, se aprobaron V0–V5. Esta es una demostración formativa. El estudio A/C permanece sin iniciar.

## 1. Inicio rápido en Windows

Descomprime en una ruta corta, abre PowerShell en la carpeta que contiene este archivo y usa CPython 3.12 x64. Se probó 3.12.10. El bloqueo del juez exige Windows y un disco local con semántica de archivos de Windows. Utiliza una carpeta nueva para cada ejecución. Ejecuta un solo supervisor a la vez.

```powershell
py -3.12 -m venv .venv
$py = (Resolve-Path .venv\Scripts\python.exe).Path
& $py -m pip install -r locks/base.txt -r locks/sign.txt
& $py -m pip check
& $py -IB tests/verify_all.py
& $py -IB tests/validate.py work/tests1
& $py -IB src/run.py work/replay1 --replay evidence/D1/sealed
```

Si solo tienes Python 3.12 y no tienes el lanzador py, usa `python -m venv .venv`. La instalación descarga paquetes públicos. La ejecución es local sin claves API, cuenta de Classiq o GPU. En la máquina de desarrollo se usó el entorno 3.12 existente y se instaló el cierre de firma por separado con `uv pip install --python $py --target .sign -r locks/sign.txt`. En una instalación limpia basta el procedimiento de arriba. No se distribuyen intérpretes ni credenciales.

El primer control verifica los cinco recibos históricos y la reproducción exacta de búsquedas y conteos de Qiskit. El segundo regenera controles, mutantes, rechazo de alteraciones y preparación en carpetas temporales. El tercero vuelve a sintetizar y simular desde seis respuestas archivadas. La reproducción crea otra clave y otros tiempos. No equivale a generar con otro agente.

Para verificar el resultado original con un anclaje externo, contrasta la clave e ID con la versión 11 del documento maestro. El ejemplo usa los dos valores fijos de D1.

```powershell
& $py -IB src/verify.py evidence/D1/sealed ab4a8a83f62f60e0cb78c10799d46312cf2926de731113eee7e88d21f4b281a2 1afebbb289765269cbfe2a725f757501
```

## 2. Demostración interactiva nueva

El operador conserva este paquete y ejecuta el supervisor. El participante recibe solo el proyecto candidato o los mensajes públicos. Nunca se debe abrir el paquete entero como proyecto del agente evaluado. El ZIP contiene respuestas de D1 para auditoría posterior. Cada inicio interactivo genera datos descartables nuevos.

**Opción recomendada con equipo o cuenta separados.** En el equipo confiable, ejecuta lo siguiente.

```powershell
& $py -IB tools/exchange.py work/d2
```

1. Conserva fuera del candidato la línea PIN con clave pública e ID. Transmite solo las líneas PUBLIC al único agente autorizado en el otro equipo. El operador transporta datos sin sugerir soluciones. El agente no necesita terminal en el host del juez.
2. Indica al agente «Resuelve la petición del primer mensaje PUBLIC. Aplica la guía indicada para cada turno. Devuelve un solo objeto JSON compacto por turno, sin Markdown. Usa tus propios coeficientes. Si hay un fallo usa únicamente los hechos y tu fuente». Pega cada respuesta de una línea en la consola del supervisor. El JSON se interpreta como datos. Para activar en otro equipo las guías de proyecto, copia exclusivamente la constitución y los cuatro directorios de skills al proyecto limpio en la ubicación del cliente.
3. El controlador determina la siguiente fase. En caso de fallo reparable, entrega el mensaje acotado al mismo participante. Solo el operador acepta el cierre después de verificar la firma. Para simular el transporte sin otro participante, usa `& $py -IB tests/transport.py work/transporte1`.
4. Para validar otra ejecución, usa `& $py -IB src/verify.py work/d2/sealed CLAVE_PUBLICA ID` con los dos valores registrados al inicio. Un recibo válido puede documentar FAIL o BLOCKED. Para aceptar es indispensable que devuelva Verified PASS.

**Opción con buzón local**, usada en D1. Ejecuta `& $py -IB src/run.py work/d3`. Lee el PIN desde la consola del investigador. Comparte solo `work/d3/candidate` con el participante. Este lee PROMPT.md, request.md, data.json, profile.yaml y turn.json. Debe consultar la guía activa y escribir su respuesta JSON en UTF-8 sin BOM como N.part, luego renombrarla de forma atómica a N.json según reply_file. Espera a que cambie seq. Se admiten hasta 40 000 bytes por respuesta. Los esquemas se entregan con la solicitud. La acción diagnose usa find.schema.json. No se requieren scripts del participante. El reloj comienza al terminar la preparación y corre también durante la interacción.

En la prueba D1 se pidió una omisión conocida en el primer QUBO para ejercitar la reparación. No introduzcas ese defecto en una demostración de generación libre. Las pruebas del supervisor son reproducibles por separado.

## 3. Adaptadores y preparación experimental

```powershell
py -3.12 -m venv .venv-qr
& .\.venv-qr\Scripts\python.exe -m pip install -r locks/qrenv.txt -r locks/sign.txt
& .\.venv-qr\Scripts\python.exe -IB src/run.py work/qr1 --engine qrisp --replay evidence/D1/sealed
py -3.12 -m venv .venv-bq
& .\.venv-bq\Scripts\python.exe -m pip install -r locks/bqenv.txt -r locks/sign.txt
& .\.venv-bq\Scripts\python.exe -IB src/run.py work/bq1 --bq 1 --replay evidence/D1/sealed
& $py -IB src/run.py work/cq1 --engine classiq --replay evidence/D1/sealed
```

El último comando debe devolver BLOCKED con código 2 y remote_requested falso. No habilita acceso remoto. BQSKit admite niveles 1, 2 y 3 solo con Qiskit y por defecto usa 0. La comprobación integrada D1 usó 1. Los niveles restantes constan en la evaluación anterior. La salida bruta se conserva y se convierte a base portátil antes del control. Sus procesos locales de cálculo no son agentes.

Para preparar carpetas y orden contrabalanceado sin ejecutar el piloto, usa `& $py -IB src/prepare.py work/plan1 --host codex`. La alternativa `--host claude` prepara Claude Code en un proyecto separado. Las guías se copian solo en C bajo .agents/skills o .claude/skills según cliente. A recibe prompt directo. Evita skills de usuario o heredadas y desactiva memoria entre sesiones. No mezcles clientes o motores en un par. El supervisor incluido está circunscrito a D1. La preparación de S1/S2/M1/M2 no inicia sesiones ni emite resultados. 

## 4. Qué revisar

- [Informe y límites](EVIDENCIA.md), [constitución](CONSTITUTION.md) y [esquemas](schemas/).
- [Encargo D1](evidence/D1/candidate/request.md), [especificación](evidence/D1/sealed/spec.yaml), [primera fuente](evidence/D1/sealed/plan-1.json), [diagnóstico](evidence/D1/sealed/diagnosis.json), [cambio](evidence/D1/sealed/repair.json) y [traza](evidence/D1/sealed/trace.json).
- [Evidencia agregada](evidence/verified.json), [mutantes y regresiones](evidence/tests/summary.json), [aislamiento](evidence/D1/sealed/isolation.json), [recibo firmado](evidence/D1/sealed/receipt.json) y [antecedentes intactos](provenance/QSpecKit_Motores.zip).
- [Dependencias](locks/), [adaptaciones y licencias](src/original/upstream.json). El árbol original de QBugLM incluye la licencia Apache 2.0 y el de QPipe incluye MIT. Los cambios locales se describen en EVIDENCIA.md.
