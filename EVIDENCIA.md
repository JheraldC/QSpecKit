# Evidencia formativa · D1

## Lectura del resultado

La instancia aleatoria D1 exige elegir dos pruebas de L, N, R y T con costes 2, 6, 3 y 4. L y T son incompatibles. El participante recibió el encargo, datos, convenciones y límites. El juez privado calcula los 16 costes directamente por conjuntos. No parte de los términos del agente. La referencia con amplitudes NumPy y el óptimo no viajan en los mensajes. La información siguiente se publica después del cierre.

Al expandir 20(Σx−2)² se obtiene 80 de constante, −60 por variable y 40 por par. El objetivo aporta los cuatro costes. El término LT debe incorporar además 20 por la exclusión. La primera entrega mantuvo deliberadamente 40 para LT. Tras el diagnóstico, Codex cambió solo ese coeficiente a 60 y volvió a solicitar síntesis.

| Medida | Intento inicial | Tras la corrección |
|---|---:|---:|
| Costes discordantes de 16 | 4 | 0 |
| Diferencias QUBO a Ising del propio modelo | 0 | 0 |
| Puntos semánticos correctos de 4 | 1 | 4 |
| Fidelidad mínima | 0,303667 | 0,9999999999999991 |
| TVD exacta máxima | 0,257668 | 5,11 × 10⁻¹⁶ |
| Qubits / profundidad / puertas de dos qubits | 4 / 17 / 12 | 4 / 17 / 12 |
| Punto elegido, índice desde cero | 1 | 0 |
| Selección observada | 1010 | 1010 |
| Coste original / brecha | 5 / 0 | 5 / 0 |
| Resultado | FAIL en V2, V3 y V5 | PASS en V0–V5 |

La lógica de filtrado de factibilidad evitó seleccionar el par prohibido incluso con la fuente incorrecta. El juez detectó diferencias en las medias. Una selección óptima aislada habría ocultado el fallo. El punto final ganador fue el control uniforme (0,0), con masa factible ideal 5/16 y masa óptima 1/16. No hay evidencia de ventaja cuántica ni de superioridad del método. El fallo se conocía de antemano. Este ensayo verifica el circuito de reparación y no mide capacidad espontánea de diagnóstico.

## Recorrido y protocolo

El agente fue Codex de la sesión interactiva. Leyó explícitamente las cuatro guías y entregó seis objetos por buzón. El controlador llama al juez sin aceptar un campo de aprobación del candidato. El ciclo fue P1 → P2 → P3 → P4 → P2 → P3 → P4 → PASS. La ejecución duró 59,172 s según el reloj del controlador, incluidas síntesis de 1,547 y 2,454 s con arranque de trabajador. Se excluye el arranque del supervisor. Los tokens y el ID fino del modelo quedan ND. No se invocó la API de OpenAI ni se lanzó otro agente. Tampoco se acreditó el autodescubrimiento nativo en una CLI limpia o la ejecución real en Claude Code.

Cada intento usó una plantilla QAOA p=1, cuatro estrategias derivadas y cuatro ligaduras por estrategia. El controlador exige R1 en el peor punto antes de elegir por profundidad, puertas de dos qubits, puertas totales e ID. R0 se informa sobre la misma entrega. El juez repite el conteo. Para el intento correcto las estrategias serial-L0 y serial-L2 tuvieron profundidad 23 y las matching-L0 y matching-L2 tuvieron 17. En todas se contaron 50 puertas totales, 12 de dos qubits y 4 qubits en el peor punto. Se eligió matching-L0. Se cuentan operaciones tras normalización, con conectividad completa, base rz/sx/x/cx, nivel 1 y semilla 17.

Los puntos (γ,β) son (0,0), (0,07, −0,23), (0,13, 0,31) y (0,21, −0,41) en radianes. El consumidor reimporta OpenQASM 2 y añade mediciones en copia. Son 512 shots con cada semilla 17, 29 y 43 por punto. Los 6144 shots por intento no son réplicas de un agente. El juez comprueba el estado ideal, incluidos efectos de fase, con fidelidad mínima 1−10⁻⁸ y TVD máxima 10⁻⁶. Umbrales aplicados a probabilidades exactas. El redondeo de coma flotante puede producir fidelidades unas unidades de precisión por encima de 1. Se conserva el dato crudo. No se admite cambiar el mapa ni introducir auxiliares en este kernel de cuatro variables.

| Recorrido | Estado final | Profundidad máxima | Tiempo de segunda síntesis con arranque |
|---|---|---:|---:|
| D1 interactivo con Qiskit | PASS | 17 | 2,454 s |
| Reproducción Qiskit | PASS | 17 | 1,500 s |
| Reproducción Qrisp | PASS | 23 | 11,031 s |
| Reproducción Qiskit y BQSKit L1 | PASS | 17 | 16,328 s |
| Classiq 1.39.1 | BLOCKED tras preparar Qmod | ND | ND |

Se contrastaron los QASM por hash y los lotes de Aer de ambos intentos Qiskit con la repetición técnica. Coincidieron. Los tiempos son observaciones de esta máquina. No son un estudio de rendimiento. Se conserva el entorno base y dos copias separadas para complementos. El cierre de firma independiente incluye cryptography, cffi y pycparser. La configuración recomendada es Qiskit 2.6.3 y Aer 0.18.4, Qrisp 0.6.3 opcional y BQSKit 1.2.1 apagado. No hubo envío a Classiq.

## Implementación y separación de funciones

| Módulo | Responsabilidad y procedencia |
|---|---|
| controller.py | Máquina previa reutilizada. El supervisor run.py gobierna reloj, admisión, reintento y cierre. Las 17 pruebas incluyen rechazo de eventos prematuros y de un tercer intento. |
| cases.py, forms.py, prepare.py | Esquemas Pydantic cerrados, entrada pública, orden y carpetas. JSON es también la sintaxis usada en los dos YAML. La consistencia semántica de la narrativa la revisa el agente. La validación automática comprueba estructura, referencias, dependencias y artefactos efectivos. |
| contract.py, engine.py, adapters.py | Puerto y motor de D0. SparsePauliOp y qaoa_ansatz proporcionan síntesis. El transpilador descompone y optimiza. La selección con límites es propia. En Qrisp se conserva el factor de escala de la evaluación formativa. |
| compile_job.py y qmod_probe.py | Integración BQSKit en vivo con caché por hash dentro de un intento y comprobación de mapa. Qmod solo local. |
| consumer_job.py, consumer.py, judge.py | Consumidor limpio y juez de D0 ampliados a predicados de cobertura por pares, implicación, incompatibilidad, tamaño y obligatoriedad. Implementaciones independientes, enumeración exhaustiva y comprobación de los valores de Ising incluido el desplazamiento. |
| guidance.py, tests/validate.py | Prompts structured de Find/Fix adaptados a modelo fuente y regresión. El mismo Codex interpreta ambos. QBugGen se usa en controles previos y QBugCheck en las comparaciones de estado y distribución. No se instala el framework completo. |
| guard.py, verify.py, tools/exchange.py | Control de acceso, firma efímera, verificación y canal opcional de mensajes. El segundo equipo no necesita el proyecto del juez. |

Pruebas de calidad. Las cuatro mutaciones Bell produjeron dos aceptaciones equivalentes y dos rechazos. Se detectó el cambio de fase y se confirmó el orden asimétrico. Se rechazaron cinco eliminaciones de puerta en D1-p1 frente a la referencia independiente. La batería de siete negativos adicionales incluye intento de PASS, clave duplicada, campo inyectado, selección prohibida, alteración posterior al cierre, manifiesto inconsistente y ciclo. Se ensayó el canal del operador con seis mensajes en procesos distintos del mismo equipo y un transcript de D1. El transporte no añade un agente.

## Modelo de confianza y límites

El operador confiable inicia el proceso y anota clave pública e ID antes de recibir entregas. El buzón admite exclusivamente datos, nunca código, rutas de salida ni órdenes del juez. Windows mantiene manejadores de archivo que niegan escritura o acceso completo según el artefacto. Un proceso de prueba independiente obtuvo PermissionError en las 18 aperturas prohibidas registradas en isolation.json. Se comprueban por separado cinco falsificaciones de firma o contexto. El cierre firma hashes de fuentes, perfil, referencia, respuestas, circuitos, muestras y decisiones. Una modificación posterior se detecta al verificar contra el anclaje previo. No se distribuye clave privada.

El bloqueo dura mientras está abierto cada archivo. No hace inmutable el disco después del cierre. No demuestra protección ante modificación del intérprete, administrador, depurador, sustitución previa del supervisor, carreras en archivos temporales ni compromiso de memoria bajo la misma cuenta. No se debe confiar en una clave extraída únicamente de un recibo que entregue el candidato. Para el piloto usa equipos o cuentas aislados sin acceso del agente al sistema del evaluador y el modo de intercambio de consola. Falta probar esa separación física o de identidades reales. Los ganchos de Python limitan la red en los trabajadores y no constituyen un cortafuegos del sistema.

Una corrida previa se interrumpió por rechazo automático asociado a telemetría externa de la terminal. Quedó excluida. Se configuró exclusión de telemetría y bloqueo de eventos de red externos de Python. No se certifica el tráfico del host completo. Un inicio simultáneo de otro supervisor recibió acceso denegado sobre judge.py. Las reproducciones finales se hicieron en serie. No se alteraron límites. El controlador modela estados de inviabilidad y retorno a fases previas. En el flujo D1 solo se admiten entradas factibles generadas y se vuelve a P2 por errores de coste. No se certifica la resolución automática de requerimientos arbitrarios.

## Procedencia

[QBugLM](https://github.com/qachub/qbuglm/tree/68f282b95d991f5802bddfceb2d1b7f3b1ea884b) bajo Apache 2.0. El original permanece intacto en vendor. sources.py omite la descarga del dataset en la regresión y genera una copia temporal con anotación adelantada entre comillas en MutationManifest.load para Python 3.12. [QPipe](https://github.com/marvintao/QSE_workflow_artifact/tree/9458114c1d7e0f9b3559292136c3bb38a13471a9) bajo MIT se limita a patrones, casos, convención matemática y evidencia anterior de lectura de datos. No se adoptan backend, agentes o juez. [Spec Kit](https://github.com/github/spec-kit/tree/425e9b14305d3e19547f36b9371c849c96fe6a74) fundamenta el proceso SDD.

Documentación técnica de [Codex](https://developers.openai.com/codex/skills/), [Claude Code](https://code.claude.com/docs/en/skills), [CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew) y [Ed25519](https://cryptography.io/en/latest/hazmat/primitives/asymmetric/ed25519/). Las pruebas ejecutadas se encuentran en evidence. Los ZIP previos permanecen anidados sin alteraciones. No reutilizar sus modelos resueltos para producir las respuestas de los participantes.
