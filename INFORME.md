# QSpecKit · Validación formativa y protocolo pendiente

## Alcance aprobado

OE3. Implementar un prototipo de QSpecKit mediante una arquitectura de motores de síntesis automática intercambiables y herramientas de simulación cuántica local.

Se mantienen título, problema, objetivo general, dos preguntas originales, DSRM, evaluación FEDS, seis principios, SDD inspirado en Spec Kit, agente único, cuatro skills, QBugLM y reutilización limitada de QPipe. El ensayo compara A directo y C guiado. Python 3.12.10, Qiskit 2.6.3, Aer 0.18.4, OpenQASM 2, Qrisp 0.6.3 opcional, BQSKit 1.2.1 apagado y Classiq 1.39.1 pendiente de autorización remota. Los complementos de firma no alteraron el entorno base.

## Evidencia

D2 utiliza dos coberturas y una dependencia en cuatro variables. Costes E,F,G,H de 3,1,4,5. Se debe elegir al menos una prueba por pareja EF y GH. E requiere G. Tras una interrupción antes del modelo se reutilizó la especificación inicial del mismo encargo. El Codex de la conversación derivó y entregó en vivo el QUBO desde los datos públicos sin consultar la tabla oculta ni el óptimo. Se conservó la primera solución, sin inyección de errores. El reloj del recorrido reiniciado marcó 22,656 s, incluida síntesis de 1,547 s. No mide una generación completa en sesión limpia. Consumo de tokens ND.

D2 pasó V0–V5 al primer intento. La selección lógica 0110 tuvo coste 5 y brecha 0. Máximos de 4 qubits, profundidad 14, 41 puertas y 6 de dos qubits. Fidelidad mínima 0,9999999999999993 y TVD máxima 5,04 × 10⁻¹⁶. Cuatro puntos, 6144 mediciones con tres semillas. El agente no recibió el resultado del oráculo para construir la solución. Ver evidence/D2/sealed. El PIN de auditoría es `e58fb77c0513d71f8c696a36a2a17678761f40cf68bccf03628b876eb181080e 79e3be121459fdf1f19e5e26492fb3c0`.

Los controles separados de reports/routes.json ejercitan retornos por orden de variables incorrecto (P1), constante alterada (P2) y rechazo simulado de recursos (P3). Los tres regeneraron dependientes y terminaron en PASS. P3 prueba el enrutamiento, no un desbordamiento físico real. reports/relay.json contiene dos reproducciones de D2 por el canal de mensajes con fuente idéntica. No son ejecuciones sumativas. Se verificaron además cinco firmas históricas y la coincidencia de D1 con su reproducción.

## Límites de confianza

La prueba de Windows con identidad anónima temporal negó lectura y apertura para modificación en seis recursos históricos, 12 denegaciones. El propietario pudo abrir los seis en ambos modos al terminar los bloqueos. No se cambió ninguna cuenta. Las aperturas no escribieron datos. Se mantienen bloqueo en vivo, SHA-256, controles de firma Ed25519 y clave efímera en memoria. Se rechazaron las cinco falsificaciones de contexto y firma. No se ensayó lectura de memoria ni se demostró que el proceso real de Codex bajo la misma identidad esté aislado. El óptimo está en reference.json, los resultados históricos incluyen verdict.json y receipt.json. No hay resultados experimentales anteriores que proteger aún. El usuario de evaluación debe quedar separado del participante por permisos del sistema y mantener protegido el intérprete. Falta el ensayo bajo dos cuentas operativas. Los archivos de telemetría recibidos del cliente no se autentican en origen. La firma protege lo registrado por el juez.

Codex CLI 0.147.0-alpha.6.5 indicó sesión ChatGPT. El servidor local con perfil vacío devolvió las cuatro guías habilitadas de proyecto y cero en un control vacío. El intento autenticado exec --ephemeral --json falló al inicializar el servidor por permisos de escritura y estado. El perfil limpio no estaba autenticado. No se copiaron credenciales. No se acreditan activación nativa, conversación CLI limpia, telemetría real o ejecución Claude Code, cuyo ejecutable no estaba disponible. El cliente debe comprobarse en la cuenta final. Un perfil limpio y la opción read-only por sí solos no garantizan confidencialidad.

## Cinco indicadores

1. I1. Porcentaje PASS inicial y final sobre todos los iniciados. Desglosar bloqueo, timeout y fallo. Registrar aparte incidentes técnicos.
2. I2. Brecha f(x)−f* solo para entregas finales aprobadas, reportando denominador y fallos. La utilidad se minimiza con signo negativo, equivalente a u*−u(x).
3. I3. Fracción de FAIL iniciales recuperados. NA sin fallos. Se informa cuántas transiciones de reparación se abrieron.
4. I4. Tiempo monotónico completo desde puesta a disposición del encargo hasta cierre de evaluación, incluidas esperas y reparación. Arranque de entorno y firma final quedan fuera. Medianas y rangos.
5. I5. Tokens por flujo y por turno, medianas y rangos sobre observaciones disponibles. En Codex sumar input_tokens y output_tokens de turn.completed una vez por turno, con cached_input_tokens y reasoning_output_tokens como desgloses. Claude usa un result terminal por llamada y suma también creación y lectura de caché si disponibles. No sumar eventos parciales ni totales de modelo superpuestos. Si falta una medición obligatoria se marca null. El parser pasó pruebas de formato con datos de control. Falta confirmar si la CLI efectiva acumula al reanudar y contrastar la telemetría real. Los tokens no estiman saldo ni cuota.

Las diferencias emparejadas son C menos A. Métricas cuánticas, masas, trazas y causas son diagnóstico. Análisis descriptivo exploratorio, sin atribución de superioridad ni extrapolación a hardware.

## Calibración y autorización

D0 y D1 tuvieron máximos 4/17/12 y D2 4/14/6 para ancho, profundidad y puertas de dos qubits. Los tres cumplen R0 y R1. Hay riesgo de techo. El tamaño permanece en cuatro variables y cambia la complejidad funcional. Las dos cotas se comprueban sobre un mismo artefacto seleccionado para R1. Propuesta pendiente de aprobación, mantener R0 y R1 actuales y declarar el techo. Si se requiere discriminación, ensayar únicamente en calibración descartable un límite de profundidad 16 antes de congelar. No se aplicó este cambio al estudio.

Los 16 directorios en experiments/plan corresponden a ocho pares en dos bloques de orden inverso. A y C comparten requisitos, datos, semillas, motor, perfil, evaluador y límites de 480 s, 90 s por síntesis y dos entregas. Solo C recibe constitución y cuatro guías. No se ha congelado el protocolo. No se ha iniciado ningún caso. No se tocó el IEEE ni se consumió saldo de API.

## Fuentes técnicas

[Codex exec](https://developers.openai.com/codex/noninteractive/), [Claude Code](https://code.claude.com/docs/en/headless), [registro de uso](https://code.claude.com/docs/en/agent-sdk/cost-tracking), [Windows](https://learn.microsoft.com/en-us/windows/win32/api/securitybaseapi/nf-securitybaseapi-impersonateanonymoustoken).