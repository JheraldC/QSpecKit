# QSpecKit · Revisión previa a la congelación · v13

**Decisión recomendada: mantener pendiente la congelación.** El motor, los controles locales y el calendario están preparados. La sesión autenticada independiente sigue sin demostrarse. Ningún flujo sumativo iniciado. Se conservan las decisiones de v12, los cinco indicadores, las dos preguntas, DSRM, FEDS, los seis principios, las cuatro guías, QBugLM, el alcance de QPipe, Qiskit 2.6.3, Aer 0.18.4, BQSKit apagado y los límites 480/90 s con dos entregas como máximo.

## Resultados del 14 de diciembre de 2026

Codex CLI 0.147.0-alpha.6.5 detectado como ejecutable integrado, sin alias codex en PATH. login status indicó Logged in using ChatGPT. Windows PowerShell 5.1.26100.10248 y PowerShell 7 heredaron el entorno restringido. exec --json --ephemeral falló antes de producir eventos. Hay denegaciones de escritura en el directorio temporal de Codex y error 14 de apertura de SQLite. Redirigir temporalmente solo datos de estado y registros a un directorio escribible permitió inicializar SQLite. Continuó el error 5 del servidor interno. La operación exacta restante no se aisló. El servidor de descubrimiento sí funcionó con un perfil limpio sin autenticar. No se copiaron credenciales ni se cambió ninguna protección. Una consola independiente fuera del entorno administrado sigue pendiente.

El listado nativo devolvió las cuatro guías en C y ninguna en el control A. No acredita utilización. Modelo efectivo, reanudación, activaciones, sesiones independientes y tokens reales siguen ND. Se añadieron huella de sesión, modelo declarado por eventos si existe, indicio de lectura y control previo D10. El nombre solicitado no acredita modelo efectivo. El parser suma entrada y salida de un único evento terminal por turno sin agregar caché ni razonamiento otra vez. Faltan datos reales para verificar si los contadores se reinician en resume. Dos controles por reproducción D2 pasaron por el canal. No se ejecutó D10 ni se simularon tokens como observaciones.

La identidad anónima obtuvo 12 denegaciones sobre seis recursos. La cuenta actual pudo abrir para lectura y escritura los ocho recursos históricos verificados por separado, sin modificarlos. Cinco pruebas de firma rechazaron veredictos falsos o reutilizados. La clave Ed25519 se genera en memoria. No se comprobó su inaccesibilidad frente a otro proceso con la misma identidad. La autorización del usuario para crear QSpecParticipante se recibió. La consola carece de elevación, net user devolvió error 5 y AuthorizationManager rechazó el script antes de ejecutarlo. No se creó cuenta ni buzón. El script requiere comprobación en Windows elevado. No compartir el repositorio, credenciales, históricos o clave de firma.

## Calibración independiente

Los siete problemas descartables D3–D9 usan cuatro variables y entre una y seis restricciones de cobertura por pares. Se probaron las cuatro estrategias sobre cada modelo con los cuatro puntos previstos. El verificador completo V0–V5 aprobó cada ganador original. Se filtró el mismo conjunto bajo los cuatro perfiles. No se realizaron cuatro generaciones independientes ni se auditó la semántica de cada candidato descartado.

| Perfil | Candidatos admitidos | Instancias con candidato |
|---|---:|---:|
| R0, ancho 6 | 28/28 | 7/7 |
| R1 original, 4/80/40 | 28/28 | 7/7 |
| R1 moderado, 4/24/16 | 28/28 | 7/7 |
| R1 estricto, 4/16/12 | 12/28 | 4/7 |

Con el estricto pasaron cuatro alternativas en D3 y D4, dos en D6 y D7, ninguna en D5, D8 y D9. El mejor circuito de los tres últimos tuvo profundidad 17. Hay soluciones matemáticas factibles y circuitos válidos bajo R1 original. Agotar estas cuatro estrategias no demuestra imposibilidad general.

**Propuesta pendiente.** Usar 4/24/16 como límite operativo si se aprueba, por su menor holgura y cobertura de los siete casos. Tiene efecto techo observado, igual al original. Mantener el estricto como diagnóstico de sensibilidad separado. No modificar umbrales según resultados A/C. El perfil activo continúa siendo el original. Si se aprueba cambiarlo, actualizar contrato, juez, guías públicas, pruebas y hashes antes de congelar. El diseño de 16 flujos permite describir diferencias emparejadas de método y sensibilidad a reglas dentro de cada familia con tamaño fijo. No separa efectos del tamaño, presión de distintos presupuestos durante generación, hardware ni motores. Comparar dos perfiles como condición de generación requeriría 32 flujos para conservar ambos bloques.

## Procedimiento de validación

1. En Windows PowerShell de 64 bits como administrador, desde la cuenta del investigador, ejecutar una sola vez el script local tras revisarlo. Crea una cuenta estándar inicialmente deshabilitada, configura permisos para los propietarios y el buzón, copia únicamente tres scripts al cliente y habilita la cuenta. No cambia las ACL del repositorio. Si se deniega, detenerse sin relajar la política. La alternativa manual es Configuración > Cuentas > Otros usuarios > Agregar cuenta > No tengo los datos de inicio de sesión > Agregar un usuario sin cuenta Microsoft. Elegir tipo estándar. Si se crea manualmente hay que configurar también las ACL por separado, ya que el script no reutiliza usuarios.

```powershell
Set-Location 'C:\Users\Geral\Documents\Codex\2026-12-12\new-chat\QSpecKit'
.\tools\Setup-Participant.ps1
```

2. En la cuenta nueva, instalar la CLI oficial si falta y Python 3.12. Usar la suscripción ChatGPT, sin claves API. En PowerShell convencional sin privilegios:

```powershell
Set-Location C:\QSpecExchange\client
py -3.12 -IB permissions13.py 'C:\Users\Geral\Documents\Codex\2026-12-12\new-chat\QSpecKit'
if ($LASTEXITCODE -ne 0) { throw 'Aislamiento pendiente' }
codex --version
codex login
codex login status
```

Completar el navegador con ChatGPT. Exigir DENIED en todas las aperturas y autenticación ChatGPT, nunca una clave API. Comprobar también que no sean accesibles las copias previas del proyecto y que el investigador controle los resultados. La carpeta mail es compartida. Vaciarla de resultados de flujos anteriores archivándolos previamente fuera del alcance del participante. No usar un perfil con instrucciones heredadas o memoria de otras ejecuciones.

3. En la cuenta del juez, consola normal. Elegir el modelo real disponible. Primero ensayar D10 con A y luego con C, una vez por condición. Usar un directorio nuevo por turno experimental. El reloj incluye las esperas, por lo que ambas consolas deben estar listas. En una sola PC se pueden mantener dos sesiones de Windows abiertas cambiando de usuario.

```powershell
Set-Location 'C:\Users\Geral\Documents\Codex\2026-12-12\new-chat\QSpecKit'
$py=(Resolve-Path ..\poc312\.venv\Scripts\python.exe).Path
& $py -IB experiments/study.py check
$modelo=Read-Host 'ID exacto del modelo'
$brazo=Read-Host 'A o C'
& $py -IB experiments/preflight.py $brazo "C:\QSpecExchange\mail\D10-$brazo" $modelo
```

4. En la cuenta participante, tras aparecer el PIN del juez, para cada carpeta de prueba o caso autorizado:

```powershell
Set-Location C:\QSpecExchange\client
$id=Read-Host 'D10-A, D10-C o ID aprobado'
$box="C:\QSpecExchange\mail\$id"
git -C $box init -q
py -3.12 -IB client.py $box (Get-Command codex.exe).Source
```

Comprobar en work/D10-A y work/D10-C los recibos sellados, los turnos client-N.json, el cambio de huella entre flujos y su continuidad interna, las acciones de las guías y usage.json. Si no hay fallo, P4 puede cerrar sin invocar la guía de diagnóstico. Verificar la reparación en un control adicional separado, nunca forzarla en los 16 casos. Si la identidad, las activaciones o el consumo no se comprueban, mantener pendiente la congelación.

## Inicio sumativo exclusivo tras autorización definitiva

Con el perfil vigente confirmado, el mismo modelo y los prerrequisitos anteriores cumplidos, en la consola del juez, congelar una vez. No se ejecutaron estos comandos.

```powershell
& $py -IB experiments/study.py freeze $modelo APPROVED
(Get-Content experiments/plan/schedule.json -Raw | ConvertFrom-Json).id
```

Para cada ID en orden, empezando por B1-S1-A, el juez ejecuta el siguiente bloque y el participante repite el paso 4 con ese ID. Registrar el PIN fuera del buzón, verificar la firma, retirar el buzón anterior y abrir una sesión nueva. No mezclar agentes.

```powershell
$id=Read-Host 'Siguiente ID aprobado'
& $py -IB experiments/study.py run $id "C:\QSpecExchange\mail\$id" $modelo
```

Al terminar, ejecutar `& $py -IB experiments/analyze.py results/analysis`. No extraer conclusiones de superioridad de estas comprobaciones.

Fuentes oficiales: [autenticación](https://developers.openai.com/codex/auth/), [ejecución y reanudación](https://developers.openai.com/codex/noninteractive/), [cuentas Windows](https://support.microsoft.com/en-us/windows/manage-user-accounts-in-windows-104dc19f-6430-4b49-6a2b-e4dbd1dcdf32).