# Uso local en Windows x64

Con Python 3.12 y Git, extraer la copia privada en una ruta corta. En PowerShell, desde la raíz de la copia, ejecutar una línea cada vez.

~~~powershell
.\install.ps1
.\qspec.ps1 check
.\qspec.ps1 preview
.\qspec.ps1 replay
~~~

La instalación habitual requiere Internet para pip y los JSON originales. Si falla el acceso a GitHub, trasladar en privado la carpeta private/data del equipo autorizado al mismo destino antes de repetir. Para instalar sin red con el caché de uv ya preparado usar .\install.ps1 -Offline -Cache RUTA_CACHE. Se necesita el intérprete 3.12. La reproducción usa private/replay del equipo de investigación, exportable allí con .\qspec.ps1 export. Mantener la carpeta privada.

Preview sintetiza un control de PaintControl t4–t7. Replay comprueba la firma y las huellas de D10M-C, vuelve a sintetizar y simula sin invocar al agente. Las salidas se crean en work. Para la exposición preparar ambas antes de viajar. Qiskit y Aer funcionan en CPU. Classiq, Qrisp y BQSKit quedan fuera de la instalación mínima.

## Con cuota disponible

El modo vivo requiere Codex CLI 0.174.0 disponible como ejecutable, cuenta ChatGPT autenticada, modelo gpt-6.2-sol y MXC compatible. Usar codex login, elegir ChatGPT y comprobar codex login status. Si check informa LIVE NOT READY utilizar solo preview o replay hasta resolverlo.

~~~powershell
.\qspec.ps1 demo
.\qspec.ps1 normal .\examples\input.json
~~~

Normal toma un requisito y datos estructurados compatibles. Dar cuatro identificadores alfanuméricos distintos, cuatro costes finitos a minimizar, penalización mayor que la suma de magnitudes y reglas por índice desde cero. count fija la cantidad, must obliga, mutex excluye un par, requires expresa implicación y cover exige al menos uno del par. Proporcionar reglas factibles y texto coherente. La referencia evalúa las reglas estructuradas. La cuenta única es para docencia y desarrollo, sin aislamiento científico.

Cada ejecución en vivo puede consumir cuota. El modelo deriva los coeficientes y el controlador gestiona especificación, planificación, síntesis y convergencia. Consultar las salidas de terminal y el directorio sealed de cada ejecución para ver los artefactos.
