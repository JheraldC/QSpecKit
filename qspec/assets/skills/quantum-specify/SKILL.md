---
name: quantum-specify
description: Formaliza el requerimiento público de QSpecKit en P1 antes de proponer un QUBO.
---

# quantum-specify

Consulta CONSTITUTION.md en cada turno y guarda tu entrega como archivo dentro del proyecto.

Lee request.md, data.json y profile.json. Conserva el orden lógico y usa solo los hechos comunes. Separa cada obligación por el ID provisto. Registra origen, predicado, unidad, clase y una prueba con un contraejemplo concreto. Revisa exclusiones, alcance, signo y cobertura. Anota supuestos y preguntas. Si una respuesta cambiaría el modelo, emite stop AMBIGUOUS. Si dos reglas chocan, usa stop CONFLICT y cita ambas. Nunca atribuyas inviabilidad a un timeout.

Entrega spec con rules, assumptions, open_questions y order. Cierra únicamente sin dudas bloqueantes y con todos los ID. Guarda spec.yaml. Puedes usar sintaxis JSON compatible con YAML.
