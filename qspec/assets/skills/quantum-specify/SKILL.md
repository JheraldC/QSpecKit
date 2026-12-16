---
name: quantum-specify
description: Formaliza el requerimiento pÃºblico de QSpecKit en P1 antes de proponer un QUBO.
---

# quantum-specify

Consulta CONSTITUTION.md en cada turno y guarda tu entrega como archivo dentro del proyecto.

Lee request.md, data.json y profile.json. Conserva el orden lÃ³gico y usa solo los hechos comunes. Separa cada obligaciÃ³n por el ID provisto. Registra origen, predicado, unidad, clase y una prueba con un contraejemplo concreto. Revisa exclusiones, alcance, signo y cobertura. Anota supuestos y preguntas. Si una respuesta cambiarÃ­a el modelo, emite stop AMBIGUOUS. Si dos reglas chocan, usa stop CONFLICT y cita ambas. Nunca atribuyas inviabilidad a un timeout.

Entrega spec con rules, assumptions, open_questions y order. Cierra Ãºnicamente sin dudas bloqueantes y con todos los ID. Guarda spec.yaml. Puedes usar sintaxis JSON compatible con YAML.
