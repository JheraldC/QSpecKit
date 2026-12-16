"""Validate public circuits against binary predicates and resource limits."""
from math import fsum, isclose


def feasible(bits, rules):
    for kind, i, *args in rules:
        if kind == "count":
            ok = sum(bits) == i
        elif kind == "must":
            ok = bits[i] == 1
        else:
            j, = args
            if kind == "mutex":
                ok = not (bits[i] and bits[j])
            elif kind == "requires":
                ok = not bits[i] or bits[j]
            elif kind == "cover":
                ok = bits[i] or bits[j]
            else:
                raise ValueError(f"Unknown rule {kind}")
        if not ok:
            return False
    return True


def validate(circuit, counts, source, report):
    ids = source["ids"]
    final = report["final"]
    caps = report["budgets"]["caps"]
    resources = dict(width=circuit.num_qubits, depth=circuit.depth(),
                     two=sum(len(item.qubits) == 2 for item in circuit.data))
    if circuit.num_clbits or resources["width"] != len(ids):
        raise ValueError("Circuit must be unmeasured and use one qubit per variable")
    if any(resources[k] > caps[k] for k in caps):
        raise ValueError("Quantum resource limit exceeded")
    good = {}
    for label, count in counts.items():
        bits = tuple(map(int, reversed(label)))
        if feasible(bits, source["rules"]):
            good[bits] = count
    if not good or sum(good.values()) != final["valid"]:
        raise ValueError("Feasible sample count disagrees with report")
    cost = lambda bits: fsum(x * weight for x, weight in zip(bits, source["cost"]))
    selected = tuple(map(int, final["bits"]))
    if selected not in good or not isclose(cost(selected), min(map(cost, good)), abs_tol=1e-12):
        raise ValueError("Reported selection is not a best feasible measured sample")
    if not isclose(cost(selected), final["objective"], abs_tol=1e-12):
        raise ValueError("Objective disagrees with report")
    if report["selected_ids"] != [name for name, flag in zip(ids, selected) if flag]:
        raise ValueError("Selected IDs disagree with bit order")
    return dict(samples=sum(counts.values()), feasible=sum(good.values()),
                resources=resources, selected=report["selected_ids"], cost=cost(selected))

