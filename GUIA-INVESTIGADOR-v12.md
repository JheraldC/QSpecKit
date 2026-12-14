# QSpecKit 12 · Guía del investigador

**Estado**. D2 formativa aprobada en la sesión actual. Protocolo pendiente de congelación. Hay 16 carpetas preparadas y cero ensayos iniciados. Ver [informe](INFORME.md) y [guía de v11](README-v11.md). El proyecto es el del evaluador. Nunca entregar este árbol, sus históricos ni su entorno al agente evaluado.

## Verificar ahora en la computadora original

```powershell
Set-Location 'C:\Users\Geral\Documents\Codex\2026-12-12\new-chat\QSpecKit'
$py = (Resolve-Path ..\poc312\.venv\Scripts\python.exe).Path
& $py -IB tests/verify_all.py
& $py -IB src/verify.py evidence/D2/sealed e58fb77c0513d71f8c696a36a2a17678761f40cf68bccf03628b876eb181080e 79e3be121459fdf1f19e5e26492fb3c0
& $py -IB experiments/study.py check
& $py -IB experiments/usage.py
& $py -IB tests/routes.py
& $py -IB tests/relay.py
```

Los dos últimos controles vuelven a crear informes locales con tiempos nuevos. Para un respaldo extraído en otra PC usa Windows y CPython 3.12.10, ejecuta desde la raíz `py -3.12 -m venv .venv`, define `$py=(Resolve-Path .venv\Scripts\python.exe).Path` y ejecuta `& $py -m pip install -r locks/base.txt -r locks/sign.txt`. Crea work con `New-Item -ItemType Directory -Force work`. Solo el juez necesita Qiskit. Para complementos aislados consulta la guía v11.

## Antes de congelar

Se requieren dos identidades de Windows sin privilegios compartidos. Si una cuenta tiene acceso a todo el repositorio o al proceso del juez, no usarla como participante. En el equipo de prueba no se crearon usuarios ni se modificaron ACL. La cuenta del juez debe ser la única con acceso al proyecto, bibliotecas, resultados e intérprete. En la otra cuenta instala únicamente el cliente de Codex autenticado con ChatGPT y Python. Entrega solo client.py y usage.py desde experiments. Usa un buzón nuevo, fuera de ambos proyectos, compartido únicamente entre esas dos cuentas. Elimina el acceso del participante al buzón previo antes del siguiente flujo. No reutilices un perfil que incluya guías globales, instrucciones del estudio, memoria o sesiones anteriores. Verifica que la cuenta no pueda leer ni escribir los archivos bajo prueba y que el dueño sí pueda hacerlo. No habilites facturación adicional.

En el equipo original se encontró el ejecutable integrado, pero la CLI autenticada no pudo iniciar el servidor bajo el sandbox. En la cuenta de participante, comprueba `codex --version`, `codex login status` y que muestre ChatGPT. Escoge un identificador de modelo realmente disponible. El cliente conserva ese nombre solicitado, esfuerzo medium y la misma conversación dentro de un flujo. Falta verificar en vivo el modelo efectivo, la disponibilidad de resume y la activación, no solo el listado de skills. Repite el control de aislamiento con la identidad final y una carpeta de prueba. 

### Ensayo previo sin consumir un caso

En la consola del juez define las variables. Cambia el directorio compartido por uno previamente autorizado si corresponde. El ejemplo de ruta es de despliegue, no una carpeta creada aquí.

```powershell
$modelo = Read-Host 'ID del modelo de la suscripción'
$intercambio = Read-Host 'Ruta absoluta de una carpeta compartida vacía'
$id = 'D2'
& $py -IB experiments/study.py run $id (Join-Path $intercambio $id) $modelo
```

Al aparecer PIN, anótalo fuera del proyecto. En la otra cuenta, desde la carpeta que contiene solo client.py y usage.py, abre una consola y ejecuta lo siguiente con el mismo buzón. El programa envía datos públicos a Codex por la suscripción. Utiliza una sola sesión por flujo. No se transfieren credenciales al juez. No uses la opción de prueba con resultados guardados para sustituir la sesión limpia.

```powershell
$intercambio = Read-Host 'Ruta absoluta de la carpeta compartida'
$id = 'D2'
$box = Join-Path $intercambio $id
git -C $box init -q
py -3.12 -IB client.py $box (Get-Command codex.exe).Source
```

El ensayo nativo reserva work/native-D2 y exige un destino nuevo. Verifica el recibo en la cuenta del juez con `& $py -IB src/verify.py work/native-D2/sealed CLAVE_PUBLICA ID`. Si falla, conserva las evidencias y detén la preparación. Comprueba en una sesión aparte el listado de las cuatro guías en C y ninguna en A. El descubrimiento no acredita su lectura. Si el primer modelo es correcto, P4 puede terminar directamente en PASS sin un turno diagnóstico. Ningún defecto inducido debe introducirse en D2 ni A/C.

### Solo después de la aprobación explícita y de resolver los pendientes

1. Fija una versión de CLI y un modelo para todos los flujos. El juez ejecuta una sola vez el siguiente bloque. La congelación es un control operativo local. No autentica por sí sola la autorización del investigador.

```powershell
& $py -IB experiments/study.py freeze $modelo APPROVED
$orden = Get-Content experiments/plan/schedule.json -Raw | ConvertFrom-Json
$orden.id
```

2. Para cada ejecución selecciona el siguiente ID del listado. El primero es B1-S1-A. No automatices la secuencia completa. El juez rechaza la ausencia de congelación, las variaciones de huella y el orden incorrecto.

```powershell
$id = Read-Host 'Siguiente ID aprobado'
& $py -IB experiments/study.py run $id (Join-Path $intercambio $id) $modelo
```

3. El participante repite el bloque del cliente sustituyendo D2 por ese ID y usando la nueva carpeta. El reloj incluye las esperas del buzón. Si la CLI falla, se puede alcanzar TIMEOUT. Documenta manualmente toda indisponibilidad y sepárala de fallos de método. No repitas flujos sin registrar incidentes. Comprueba el recibo del juez y su PIN externo. La clave pública de pin.json es una copia operativa, no un anclaje suficiente si alguien controla el directorio.
4. Genera los CSV descriptivos con `& $py -IB experiments/analyze.py results/analysis`. En experiments/templates hay encabezados sin observaciones. El análisis exige resultados firmados. Conserva cada par incompleto como tal. No interpretes valores ND como cero.

## Git

El historial se conserva en el repositorio local. Para consultar su estado usa `git status`, `git log --oneline --graph --all` y `git remote -v`. Solo cuando decidas publicar y hayas revisado la confidencialidad de los archivos históricos, podrás usar `git remote add origin URL_DEL_REPOSITORIO` y `git push -u origin main`. No se ejecutaron estos dos comandos.
