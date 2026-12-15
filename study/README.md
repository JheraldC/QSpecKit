# Piloto interno independiente

## Revisión posterior al piloto P9e796c70

El siguiente arranque desde Geral actualizará el puente únicamente si coincide con la versión anterior conocida y conserva la ACL. En QSpecParticipante, con el entorno ya instalado, iniciar el oyente desde PowerShell con `py -3.12 -IB C:\QSpecExchange\client\listener.py`. No se necesita ejecutar Start.ps1 de nuevo.

BLOCK propaga restricciones y busca la primera semilla válida con un máximo de 256 nodos por rama. Prueba hasta tres ramas y 24 combinaciones de ángulos por rama útil mediante expectativas analíticas. Solo admite intercambios disjuntos válidos individualmente y por pares. Basta comprobar pares porque cada regla local afecta a una o dos variables y los intercambios conservan cardinalidad. Quedan disponibles X e XY. Las restricciones pueden dejar soluciones fuera de cada rama. Agotar la búsqueda no prueba inviabilidad.

En private/adaptive-pilot/offline-52b454b6 se ejecutaron diez controles de ingeniería con entradas públicas formalizadas por código. Todos alcanzaron el mínimo a tolerancia 1e-9 con 4096 muestras válidas por verificación. Las ramas elegidas tenían de dos a cinco pares, de modo que exploraban como máximo 4 a 32 cadenas. Elegir independientemente la opción más barata de cada par igualó los diez mínimos. El control se calcula al final, fuera del motor. No hay evidencia de ventaja cuántica. Los casos se usaron para desarrollo y no son una evaluación nueva del agente.

El registro budget.json separa CPU y tiempo de construcción. En A las llamadas observadas a Aer son una cota informativa, sin cobertura de simuladores propios, comandos exploratorios o subprocesos. En C se registran evaluaciones analíticas por separado. No asumir equivalencia de trabajo clásico. Los histogramas de desarrollo se entregan a P4, nunca los conteos independientes.

El subcomando `study/run.py review` valida los recibos y resume la rúbrica de review.csv sin alterar respuestas ni firmar calificaciones. Usar yes, no o unknown en model, qaoa y budget. Incluir evidencia para puntuar. Conservar NA en elementos no aplicables. Comparar los componentes y denominadores entre casos equivalentes.

Desde la raíz del repositorio, con Geral, usar `..\poc312\.venv\Scripts\python.exe -IB study/check.py` para probar sin modelos. El comando equivalente con `study/scale_check.py` ejecuta simulación local de las seis variantes. `study/run.py prepare` crea plantillas vacías en `private/adaptive-pilot`. La huella identifica la configuración candidata. No congela el estudio.

## Ejecución con cuota de ChatGPT

1. Geral ejecuta `.\study\Pilot.ps1`. Instala tres archivos públicos, comprueba los hashes y las ACL, y espera hasta diez minutos al primer participante. Se requiere que el cliente R22 anterior ya haya terminado. No usar dos oyentes al mismo tiempo.
2. QSpecParticipante, en PowerShell estándar, ejecuta `& 'C:\QSpecExchange\client\Start.ps1'`. La primera vez se crea un entorno en su perfil con Qiskit 2.6.3 y Aer 0.18.4, mediante pip con paquetes binarios. Requiere acceso al índice de paquetes. Comprueba la sesión ChatGPT, CLI 0.174.0, restricciones y Aer en MXC. Mantener abiertas ambas sesiones. Después de la confirmación final en Geral puede detenerse el oyente con Ctrl+C.
3. El comando de Geral solicita solo el piloto. Se generan seis flujos en el orden 8 AC, 16 CA y 24 AC, con dos sesiones distintas por flujo. Se consume cuota de ChatGPT. Un nuevo inicio crea otro piloto. Ante incidencia, revisar antes de repetir. Conservar los PIN impresos fuera de la carpeta de resultados.
4. Para revalidar recibos y regenerar verified.csv usar `..\poc312\.venv\Scripts\python.exe -IB study/run.py audit`. Contrastar los PIN con los registrados. Las firmas prueban integridad respecto a esos PIN. Los eventos del participante son observaciones del cliente, sin atestación remota de OpenAI.

## Interpretación

Los datos de tiempos y tasas proceden de sampled_paintcontrol de QPipe. Las reglas y conflictos son sintéticos. El muestreo cambia entre piloto y candidato, con posible solapamiento de filas. El calendario candidato de 30 flujos repite cada instancia en tres bloques con alternancia de orden. No hay lanzador sumativo habilitado. Los dos momentos de cada flujo están vinculados, no son réplicas independientes.

Cada agente recibe el borrador y una oportunidad de responder. El cliente devuelve aclaraciones por ID y después publica el mismo texto consolidado para controlar la fase de construcción. Los ID mencionados y las palabras de conflicto son indicios para revisar, no una medición definitiva de comprensión. La sesión de cambio recibe solamente los requisitos actualizados y la entrega anterior de su propio brazo.

A desarrolla Python libre con Qiskit y Aer. Su código se ejecuta únicamente en el entorno restringido de QSpecParticipante. El juez reconstruye puertas validadas. C entrega su especificación y modelo al motor adaptativo. El supervisor ejecuta el motor por encargo de P3 y devuelve el informe para P4. Las señales de lectura de las cuatro guías se contrastan con los artefactos. El contraste mide los dos flujos completos. No permite atribuir un efecto aislado al SDD.

El piloto reserva por sesión 1200 s y 1 500 000 tokens, comprobados en los límites de turno. Cada intento dispone de 8192 mediciones de desarrollo, ocho candidatos y 240 s. El motor comprueba el tiempo entre operaciones. En A los límites internos de búsqueda y consumo dentro del código requieren revisión. El juez utiliza otras 4096 mediciones y verifica la mejor cadena válida observada contra el óptimo exacto. La brecha es aditiva. Una sola reparación por error de fuente o límites. No se repite una búsqueda por ausencia de muestras. Un fallo de infraestructura suspende el piloto y debe conservarse como incidencia.

PASS automático significa que el circuito evaluado cabe en el perfil y produjo al menos una muestra factible. No acredita optimalidad, origen QAOA ni corrección universal. En review.csv marcar modelo, QAOA y presupuesto como sí, no o indeterminado tras revisar fuentes, modelo, parámetros y evidencia. Nunca ejecutar código recibido en Geral. Para aclaración, trazabilidad, reproducción, validación y cambio usar 0 ausente o erróneo, 1 parcial, 2 verificable con evidencia concreta, NA si no aplica. Registrar ubicación de evidencia. Verificar en particular correspondencia regla a implementación, instrucciones de ejecución, límites, pruebas y conservación de reglas durante el cambio. Mantener separadas revisión y medición automática.

## Control técnico local

Con Python del laboratorio y entradas de control derivadas únicamente de los requisitos públicos, Aer produjo 540 y 407 muestras válidas de 4096 a 8 variables, 57 y 49 a 16, 1044 y 989 a 24 (base y cambio). A 24 variables la brecha fue 0,03455835 en ambas variantes. Los registros locales están en private/adaptive-pilot/offline-03466987. No son ejecuciones A/C. Quedan pendientes la instalación en intercambio, el paso por MXC bajo el usuario estándar y la prueba con inferencias autenticadas.
