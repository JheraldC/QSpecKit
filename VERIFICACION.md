# Verificación de QSpecKit v1.0.0

| Comprobación | Resultado |
|---|---|
| Construcción PEP 517 con setuptools 84.2.1 | Correcta mediante uvx |
| Copia de código limpia, caché y directorio uv propios | Descarga, compilación e instalación correctas |
| uv 0.13.6 y Python 3.12.10 en Windows | Confirmados |
| qspec help, version, check, init, demo, synthesize y replay | Correctos en 48 segundos acumulados, incluida la primera descarga |
| uv tool install y ejecución de qspec desde PATH | Correctos |
| Codex CLI 0.177.4, skills/list en perfil temporal | Cuatro skills locales habilitadas |
| Claude Code | Estructura generada, ejecutable ausente |
| Reproducción de circuito alterado | Rechazo por huella distinta |
| Síntesis con QUBO alterado | Rechazo por inconsistencia del plan |
| Motor y contratos copiados del repositorio | SHA-256 iguales para adaptive/qaoa.py, src/engine.py y src/contract.py |

La primera prueba con los valores de configuración de uv del equipo falló al bloquear el directorio de herramientas bajo el perfil. La comprobación final usó directorios de caché y herramientas bajo la carpeta temporal de verificación, sin reutilizar el entorno virtual del laboratorio. La prueba Codex consultó el descubrimiento local. La inferencia del agente no forma parte del ensayo de distribución. La prueba de uvx usó la ruta local de la distribución. La URL git+https con v1.0.0 depende de publicar el código.

La obra propia se publica bajo MIT. El repositorio de investigación conserva sus archivos originales.


