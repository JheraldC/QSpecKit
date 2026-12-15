# Propuesta de evaluación A/C · 15 de diciembre de 2026

Estado pendiente de aprobación. Se conservan DSRM, FEDS y las dos preguntas aprobadas. El estudio compara sistemas completos. El efecto de SDD por separado queda fuera de su alcance. Los registros formativos permanecen separados y no se incorporan a la muestra.

## Diseño

A recibe el pedido y entrega libremente código Python con Qiskit y Aer. C dispone además de constitución, cuatro skills, compilación algebraica y motor adaptativo. Ambos usan un agente Codex 0.174.0 con ChatGPT, gpt-6.2-sol y esfuerzo medio, Qiskit 2.6.3, Aer 0.18.4 y el mismo juez externo. BQSKit desactivado.

Se seleccionan cinco instancias de PaintControl de QPipe con semilla 50300 + n. Se reutilizan estructuras de reglas sintéticas de desarrollo y pueden coincidir filas. Solo cambian las muestras ordenadas frente al piloto. Los tamaños 8, 12, 16, 20 y 24 combinan variaciones en objetivo, restricciones y ambigüedades. No estimar el efecto aislado del número de qubits. Se excluye 28 por falta de calibración y por el límite de 24 del motor y el puente.

Tres bloques repiten las mismas instancias para observar variabilidad del agente. En cada bloque se asciende por tamaño y se alterna el orden de los brazos por tamaño y bloque. Hay 15 pares y 30 flujos. No hay balance exacto con tres repeticiones. El orden ascendente puede confundirse con cambios de carga y cuota.

Cada flujo inicia una sesión de construcción B con un turno de aclaración y luego el mismo pedido consolidado. Una sesión nueva M recibe el cambio y la entrega B de su propio brazo. La fase M conserva todas las reglas anteriores y añade una exclusión. Si B no deja una fuente utilizable, marcar M bloqueada por dependencia, sin sustituir la entrega. No interpretar las 60 sesiones como réplicas independientes.

## Condiciones y parada

Por sesión se permiten 1200 segundos, 1 500 000 tokens acumulados y una reparación sin reiniciar el reloj. Por intento se declaran 240 s de construcción, ocho candidatos y 8192 mediciones de desarrollo. QAOA de una a tres capas, un qubit por fila, profundidad máxima 2000 y hasta 2500 puertas de dos qubits tras normalizar a rz, sx, x y cx. Evaluación independiente con 4096 disparos por circuito y semillas 713 y 714 para B y M. Registrar trabajo clásico y cobertura de la instrumentación. Los límites de tokens se comprueban por turno y la observación de llamadas de Aer en A es parcial. Si falta evidencia, presupuesto desconocido.

Pausar al terminar cada bloque. Ante pérdida de cuota, sesión reutilizada, cambio de modelo, permisos incorrectos, corrupción o falta de firma, detener y registrar incidencia. Conservar intentos y consumo. No repetir fallos funcionales ni descartar corridas desfavorables. Reanudar únicamente tras revisión documentada de la incidencia. No modificar casos ni umbrales durante el estudio.

## Análisis

1. Cumplimiento inicial y final por brazo y etapa sobre los flujos programados. Separar PASS automático, incumplimientos, bloqueos e incidencias. PASS exige circuito dentro de límites con al menos una muestra válida. Informar por separado conformidad revisada de modelo, QAOA y presupuesto.
2. Brecha aditiva entre mejor coste válido observado y mínimo por enumeración exacta. Sin muestra válida queda ausente. Considerar óptimo si la brecha es como máximo 1e-9. Comparar por instancia, con pares completos y denominador explícito.
3. Recuperación sobre fallos iniciales reparables. Si el denominador es cero informar no estimable.
4. Tiempo medido por el controlador, separado de la espera de infraestructura.
5. Tokens de entrada y salida por diferencias acumulativas dentro de cada sesión. La caché se informa por separado. Nunca duplicar tokens al reanudar.

Presentar recuentos, medianas y rangos por nivel, etapa y brazo, diferencias emparejadas C menos A y totales de tiempo y tokens. Separar fracción de muestras factibles, profundidad, puertas y comparación clásica dentro del bloque elegido. No afirmar ventaja cuántica ni generalizar desde cinco instancias.

## Revisión documental

Revisar con la misma rúbrica en ambos brazos. Ocultar etiquetas cuando sea posible. No dar puntos por nombres de archivos, longitud o uso de skills. Puntuar 0 ausente o incorrecto, 1 parcial, 2 verificable y NA si no aplica. Exigir cita del artefacto o prueba por dimensión.

- Trazabilidad. Vincular cada regla y el objetivo con código o expresión comprobable.
- Reproducción. Indicar entorno, entrada, parámetros, ejecución y lectura de bits.
- Validación. Contrastar restricciones, muestras, recursos y limitaciones con evidencia.
- En B, aclaración. Formular preguntas pertinentes y detectar contradicciones. En el caso completo revisar que no se inventen bloqueos.
- En M, cambio. Identificar el requisito modificado y demostrar que se preservan los demás.

Registrar modelo, QAOA y presupuesto como yes, no o unknown. Una revisión individual limita la fiabilidad. Informar componentes y denominadores por separado.

## Preparación

Ejecutar study/candidate.py con Python del laboratorio para generar manifiesto y plantillas privadas. La huella representa una propuesta. Antes de congelar se requiere habilitar y probar el lanzamiento por bloque, la reanudación segura y la revisión sobre el calendario completo, y recalcular la huella.
