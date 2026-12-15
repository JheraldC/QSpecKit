# R22 · solo en el equipo original

Candidato pendiente de aprobación. No ejecutar los comandos de congelación o inicio mientras falte autorización. Mantener freeze.json y el estudio histórico intactos. Desde la raíz de investigación en Geral preparar y desplegar el cliente público con permisos heredados y comprobados.

~~~powershell
$py=(Resolve-Path '..\poc312\.venv\Scripts\python.exe').Path
& $py -IB kit/study22.py prepare
.\kit\Deploy.ps1
~~~

Cambiar de usuario sin cerrar sesión. Desde QSpecParticipante estándar comprobar permisos, autenticación, historial y lectura de paquetes. Si check termina correctamente, iniciar el servicio una vez.

~~~powershell
Set-Location C:\QSpecExchange\client
py -3.12 -IB .\participant.py check
py -3.12 -IB .\participant.py serve
~~~

Esperar LISTENING R22. Volver a Geral dejando la otra sesión abierta. Verificar la huella aprobada frente a prepare. Únicamente con autorización expresa y cuota disponible ejecutar en Geral.

~~~powershell
& $py -IB kit/study22.py freeze APPROVED-8ee35a46c5c85562099d4463fd9541bf9b942faa0b96c98409d7a90e29cb3362
& $py -IB kit/study22.py start
~~~

En otra terminal de Geral situada en el mismo repositorio, definir $py igual que arriba. Usar cada orden solo cuando corresponda.

~~~powershell
& $py -IB kit/study22.py status
& $py -IB kit/study22.py pause
& $py -IB kit/study22.py continue
& $py -IB kit/study22.py cancel
~~~

Pausa y cancelación respetan el flujo activo. Continue libera la pausa. Tras detenerse el supervisor, usar audit para verificar recibos, integridad y tokens. Para continuar tras cancelación, volver a iniciar serve si terminó y ejecutar resume en Geral. Si el último flujo registró un incidente, revisar el cierre y la causa antes de autorizar el siguiente con resume REVIEWED-ID, sustituyendo ID por el identificador completo, por ejemplo B1-S1-A. Si no existe cierre, recibo verificable o evidencia de aislamiento, detener y revisar manualmente. Nunca borrar buzones ni repetir un FAIL.

~~~powershell
& $py -IB kit/study22.py audit
& $py -IB kit/study22.py resume
~~~

## Diseño y lectura

Bloque 1 S1 AC, S2 CA, M1 CA, M2 AC. Bloque 2 M2 CA, M1 AC, S2 AC, S1 CA. Mismos datos y contrato de entrega, Qiskit, QAOA p=1, cuatro puntos, tres semillas, 512 shots por lote, BQSKit apagado. Máximo 480 s, síntesis 90 s, dos entregas. Solo C usa constitución y cuatro skills. Sesión nueva por flujo y reanudación solo dentro de este. La simulación repetida no aumenta la muestra de agentes.

Archivos privados en private/R22. Consultar candidate.json, plan, results, status.json y flows.csv. Contrastar por par cumplimiento inicial y final, brecha al óptimo entre resultados evaluables, recuperación entre oportunidades de reparación, tiempo y tokens incrementales. Informar denominadores, incidencias y tiempos agotados por separado. No imputar cero por datos ausentes. Para recalibrar exclusivamente controles locales usar Python -IB kit/local.py. Para pruebas sin inferencia usar Python -IB tests/r22.py con private/replay y work presentes. La simulación del calendario no certifica las ACL ni el uso real de las skills.
