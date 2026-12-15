"""Turn-specific refinements of the public C schemas. No judge inputs."""
def spec_errors(spec, variables, requirements):
    errors = []
    if spec.order != variables:
        errors.append("order debe coincidir exactamente con data.json.ids")
    if sorted(r.id for r in spec.rules) != sorted(requirements):
        errors.append("rules[].id debe cubrir cada ID del turno una sola vez")
    return errors


def public_turn(msg, variables, previous):
    action = msg["action"]
    if action == "spec":
        fields = {
            "order": {"const": variables, "description": "Variables binarias en el orden de data.json.ids."},
            "rules": {"description": "Un elemento por requisito. Usa los ids del turno en rules[].id."}
        }
    elif action == "diagnose":
        diagnostic = dict(msg["diagnostic"])
        failed = diagnostic["failed"]
        fields = {
            "rule": {"enum": msg["ids"], "description": "ID del requisito afectado."},
            "evidence": {"type": "array", "minItems": 1, "items": {"enum": failed},
                         "description": "Solo códigos literales de diagnostic.failed. Explica en symptom y cause."}
        }
        if failed == ["SPEC"]:
            diagnostic["fields"] = spec_errors(previous, variables, msg["ids"])
            msg = dict(msg, adaptation="QBugFind y QBugFix en P1. Localiza el campo indicado, explica el defecto y propone su corrección y prueba de regresión. Aún no hay modelo ni circuito.")
        msg = dict(msg, diagnostic=diagnostic)
    else:
        return msg
    return dict(msg, response_constraints={"type": "object", "properties": fields})


class ContractTurns:
    """Bind exactly the public packet passed to the exchange to the signed receipt."""
    def bootstrap(self):
        super().bootstrap()
        if self.a.arm != "C":
            return
        from pathlib import Path
        self.trusted["tools/contracts18.py"] = self.v.lock(Path(__file__))
        send = self.a.exchange
        if not send:
            raise ValueError("v18 requires an exchange")

        def exchange(supervisor, msg):
            packet = public_turn(msg, self.c["ids"], self.messages[-1] if self.messages else None)
            self.record(f"public-turn-{msg['seq']}.json", packet)
            return send(supervisor, packet)
        self.a.exchange = exchange

    def ask(self, action, feedback=None):
        result = super().ask(action, feedback)
        if self.a.arm == "C" and action == "diagnose" and result:
            errors = []
            if result.rule not in self.refs:
                errors.append("rule must be a requirement ID")
            if not set(result.evidence) <= set(feedback["failed"]):
                errors.append("evidence must contain only diagnostic.failed codes")
            if errors:
                self.record(f"invalid-diagnosis-{len(self.messages)}.json", errors)
                raise ValueError(" | ".join(errors))
        return result
