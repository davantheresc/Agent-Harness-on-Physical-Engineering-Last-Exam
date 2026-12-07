#!/usr/bin/env python3
"""Project the documented PLE SysML v2 subset to review-only BPMN and SVG."""
import argparse
from collections import Counter, defaultdict
from html import escape
import json
from pathlib import Path
import re
import textwrap
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
ID = r"[A-Za-z][A-Za-z0-9_]*"
NODE = re.compile(r"(action|decide|merge) <(" + ID + r")> '([^']+)';")
EDGE = re.compile(r"first (" + ID + r") then (" + ID + r");")
IF = re.compile(r"if (" + ID + r") then (" + ID + r");")
ELSE = re.compile(r"else (" + ID + r");")
INPUT = re.compile(r"in (" + ID + r") : ScalarValues::Boolean;")
NS = {
    "bpmn": "http://www.omg.org/spec/BPMN/20100524/MODEL",
    "bpmndi": "http://www.omg.org/spec/BPMN/20100524/DI",
    "dc": "http://www.omg.org/spec/DD/20100524/DC",
    "di": "http://www.omg.org/spec/DD/20100524/DI",
    "xsi": "http://www.w3.org/2001/XMLSchema-instance",
}
for prefix, uri in NS.items():
    ET.register_namespace(prefix, uri)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def parse(source):
    sections = list(re.finditer(r"^    action def <(" + ID + r")> '([^']+)' \{\n(.*?)^    \}$", source, re.M | re.S))
    require(len(sections) == len(re.findall(r"^    action def\b", source, re.M)), "Unsupported action definition")
    views = {}
    for section in sections:
        key, title, body = section.groups()
        require(key not in views, f"Duplicate view {key}")
        nodes = {"start": ("startEvent", "Start"), "done": ("endEvent", "End")}
        edges, inputs = [], set()
        lexical_decision = None
        for line in map(str.strip, body.splitlines()):
            if not line or line.startswith("//"):
                continue
            if m := NODE.fullmatch(line):
                kind, eid, label = m.groups()
                require(eid not in nodes, f"Duplicate node {eid}")
                nodes[eid] = (kind, label)
                lexical_decision = eid if kind == "decide" else None
            elif m := IF.fullmatch(line):
                require(lexical_decision is not None, "Place branch immediately after its decision")
                edges.append((lexical_decision, m[2], m[1]))
            elif m := ELSE.fullmatch(line):
                require(lexical_decision is not None, "Place default branch immediately after its decision")
                edges.append((lexical_decision, m[1], "else"))
                lexical_decision = None
            elif m := EDGE.fullmatch(line):
                lexical_decision = None
                edges.append((m[1], m[2], None))
            elif m := INPUT.fullmatch(line):
                lexical_decision = None
                require(m[1] not in inputs, f"Duplicate input {m[1]}")
                inputs.add(m[1])
            else:
                raise ValueError(f"{key}: unsupported SysML projection statement: {line}")
        validate_graph(nodes, edges, inputs)
        views[key] = (title, nodes, edges)
    require(views, "No workflow found")
    return views


def validate_graph(nodes, edges, inputs):
    inc, out = defaultdict(list), defaultdict(list)
    require(len(edges) == len({(a, b) for a, b, _ in edges}), "Duplicate succession")
    for a, b, guard in edges:
        require(a in nodes and b in nodes and a != b, "Invalid succession endpoints")
        require(not guard or (nodes[a][0] == "decide" and guard in inputs | {"else"}),
                "Guards must originate at a decision and name Boolean inputs")
        inc[b].append(a)
        out[a].append((b, guard))
    for n, (kind, _) in nodes.items():
        i, o = len(inc[n]), len(out[n])
        if kind == "decide":
            require(i == 1 and o == 2 and Counter(g == "else" for _, g in out[n])[True] == 1
                    and all(g is not None for _, g in out[n]), f"{n}: use one Boolean branch and an explicit else")
        elif kind == "merge":
            require(i >= 2 and o == 1, f"{n}: merge requires ≥2 incoming and 1 outgoing")
        else:
            require((i, o) == {"startEvent": (0, 1), "endEvent": (1, 0), "action": (1, 1)}[kind],
                    f"{n}: wrong number of incoming or outgoing successions")
    for seed, graph in (("start", {n: [b for b, _ in out[n]] for n in nodes}), ("done", inc)):
        pending, seen = [seed], set()
        while pending:
            n = pending.pop()
            if n not in seen:
                seen.add(n)
                pending.extend(graph[n])
        require(seen == set(nodes), f"Some nodes are unreachable from {seed} (reverse from end)")


def sub(parent, prefix, tag, **attrs):
    return ET.SubElement(parent, f"{{{NS[prefix]}}}{tag}", {k: str(v) for k, v in attrs.items()})


def xy(layout, n):
    lane, y = layout["nodes"][n]
    return 171 + 304 * lane, y


def dimensions(kind):
    return {"action": (218, 49), "decide": (42, 42), "merge": (30, 30)}.get(kind, (30, 30))


def port(nodes, layout, n, direction):
    x, y = xy(layout, n)
    w, h = dimensions(nodes[n][0])
    dx, dy = {"N": (0, -h/2), "S": (0, h/2), "L": (-w/2, 0), "R": (w/2, 0)}[direction]
    return x + dx, y + dy


def routes(nodes, edges, layout):
    require(set(nodes) == set(layout["nodes"]), "Model nodes and layout nodes differ")
    for lane, y in layout["nodes"].values():
        require(0 <= lane < len(layout["lanes"]) and 80 < y < layout["height"]-20, "Invalid node position")
    require(set(layout["links"]) <= {f"{a}>{b}" for a, b, _ in edges}, "Orphan link layout")
    require(set(layout["data"]) | set(layout["sections"]) <= set(nodes), "Unknown layout annotation")
    for a, b, guard in edges:
        x0, y0 = xy(layout, a)
        x1, y1 = xy(layout, b)
        style = layout["links"].get(f"{a}>{b}", {})
        default = ("SN" if y1 > y0 else "NS") if x1 == x0 else ("RL" if x1 > x0 else "LR")
        p0, p1 = style.get("ports", default)
        p, q = port(nodes, layout, a, p0), port(nodes, layout, b, p1)
        via = style.get("via", [])
        if not via and p[0] != q[0] and p[1] != q[1]:
            via = [(q[0], p[1])]
        points = tuple(map(tuple, [p, *via, q]))
        require(all((x == x2) ^ (y == y2) for (x, y), (x2, y2) in zip(points, points[1:])),
                f"Non-orthogonal or zero-length edge {a}>{b}")
        require(not guard or style.get("label"), f"Unlabeled decision branch {a}>{b}")
        yield a, b, guard, points, style.get("label")


def bpmn(key, title, nodes, edges, layout, geometry):
    root = ET.Element(f"{{{NS['bpmn']}}}definitions",
                      id=f"Definitions_{key}", targetNamespace="urn:ple:engineering-workflow")
    proc = sub(root, "bpmn", "process", id=f"Process_{key}", name=title, isExecutable="false")
    lane_set = sub(proc, "bpmn", "laneSet", id="Lanes")
    for i, name in enumerate(layout["lanes"]):
        lane = sub(lane_set, "bpmn", "lane", id=f"Lane_{i}", name=name)
        for n in nodes:
            if layout["nodes"][n][0] == i:
                sub(lane, "bpmn", "flowNodeRef").text = f"Node_{n}"
    sequence = {(a, b): f"Flow_{i}" for i, (a, b, _) in enumerate(edges, 1)}
    for n, (kind, name) in nodes.items():
        tag = {"action": "subProcess" if n in layout["sections"] else "task",
               "decide": "exclusiveGateway", "merge": "exclusiveGateway"}.get(kind, kind)
        attrs = {"id": f"Node_{n}", "name": name}
        if kind == "decide":
            attrs.update(gatewayDirection="Diverging", default=next(sequence[a, b] for a, b, g in edges if a == n and g == "else"))
        if kind == "merge":
            attrs["gatewayDirection"] = "Converging"
        element = sub(proc, "bpmn", tag, **attrs)
        note = layout["data"].get(n, "")
        if n in layout["sections"]:
            note += " See the companion verification-disposition BPMN view for detail."
        if note.strip():
            sub(element, "bpmn", "documentation").text = note.strip()
        for a, b, _ in edges:
            if b == n:
                sub(element, "bpmn", "incoming").text = sequence[a, b]
        for a, b, _ in edges:
            if a == n:
                sub(element, "bpmn", "outgoing").text = sequence[a, b]
    for a, b, guard, _, label in geometry:
        attrs = {"id": sequence[a, b], "sourceRef": f"Node_{a}", "targetRef": f"Node_{b}"}
        if label:
            attrs["name"] = label[0]
        seq = sub(proc, "bpmn", "sequenceFlow", **attrs)
        if guard and guard != "else":
            condition = sub(seq, "bpmn", "conditionExpression", **{f"{{{NS['xsi']}}}type": "bpmn:tFormalExpression"})
            condition.text = guard
    # Vertical lanes; all process behavior is local, no fabricated message flows.
    diagram = sub(root, "bpmndi", "BPMNDiagram", id=f"Diagram_{key}")
    plane = sub(diagram, "bpmndi", "BPMNPlane", id=f"Plane_{key}", bpmnElement=f"Process_{key}")
    for i in range(len(layout["lanes"])):
        shape = sub(plane, "bpmndi", "BPMNShape", id=f"DI_Lane_{i}", bpmnElement=f"Lane_{i}", isHorizontal="false")
        sub(shape, "dc", "Bounds", x=19+304*i, y=57, width=304, height=layout["height"]-71)
    for n, (kind, name) in nodes.items():
        x, y = xy(layout, n)
        w, h = dimensions(kind)
        attrs = {"id": f"DI_Node_{n}", "bpmnElement": f"Node_{n}"}
        if n in layout["sections"]:
            attrs["isExpanded"] = "false"
        if kind in {"decide", "merge"}:
            attrs["isMarkerVisible"] = "true"
        shape = sub(plane, "bpmndi", "BPMNShape", **attrs)
        sub(shape, "dc", "Bounds", x=x-w/2, y=y-h/2, width=w, height=h)
        if kind != "action":
            label = sub(shape, "bpmndi", "BPMNLabel")
            sub(label, "dc", "Bounds", x=x-75, y=y+h/2+3, width=150, height=17)
    for a, b, _, points, label in geometry:
        eid = sequence[a, b]
        edge = sub(plane, "bpmndi", "BPMNEdge", id=f"DI_{eid}", bpmnElement=eid)
        for x, y in points:
            sub(edge, "di", "waypoint", x=x, y=y)
        if label:
            name, x, y = label
            w = max(35, len(name)*7 + 10)
            field = sub(edge, "bpmndi", "BPMNLabel")
            sub(field, "dc", "Bounds", x=x-w/2, y=y-14, width=w, height=18)
    ET.indent(root)
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


def svg(title, nodes, layout, geometry):
    h = layout["height"]
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="950" height="{h}" viewBox="0 0 950 {h}" role="img" aria-labelledby="title desc">
<title id="title">{escape(title)}</title><desc id="desc">{escape(layout["subtitle"])}</desc>
<defs><marker id="arrow" viewBox="0 0 10 10" refX="9.3" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M 0 0 L 10 5 L 0 10 Z" fill="#52708b"/></marker></defs>
<rect width="950" height="{h}" rx="16" fill="#101d30"/>
<g font-family="system-ui, -apple-system, Segoe UI, sans-serif">
<text x="22" y="33" font-size="19" font-weight="700" fill="#f4f8ff">{escape(title)}</text>
<text x="928" y="31" text-anchor="end" font-size="12" fill="#b9cade">{escape(layout["subtitle"])}</text>''']
    palette = (("#edf7ff", "#d5e9fa", "#25527b"),
               ("#f1f8f6", "#d9ede6", "#21594b"),
               ("#f5f2fd", "#e8ddfa", "#504077"))
    for i, name in enumerate(layout["lanes"]):
        x = 19 + i*304
        bg, header, ink = palette[i]
        parts += [f'<rect x="{x}" y="52" width="304" height="{h-69}" rx="9" fill="{bg}"/>',
                  f'<rect x="{x+4}" y="56" width="296" height="29" rx="6" fill="{header}"/>',
                  f'<text x="{x+152}" y="75" text-anchor="middle" font-size="13" font-weight="700" fill="{ink}">{escape(name)}</text>']
    for a, b, guard, pts, label in geometry:
        poly = " ".join(f"{x},{y}" for x, y in pts)
        parts.append(f'<polyline points="{poly}" fill="none" stroke="#52708b" stroke-width="1.8" stroke-linejoin="round" marker-end="url(#arrow)"/>')
        if guard == "else":
            x, y = pts[0]
            x2, y2 = pts[1]
            dx = (x2 > x) - (x2 < x)
            dy = (y2 > y) - (y2 < y)
            x, y = x + 7*dx, y + 7*dy
            parts.append(f'<path d="M {x-4},{y-5} L {x+4},{y+5}" stroke="#52708b" stroke-width="1.8"/>')
        if label:
            name, x, y = label
            w = 7.1*len(name)+12
            parts.append(f'<rect x="{x-w/2}" y="{y-12}" width="{w}" height="17" rx="4" fill="#fff"/>')
            parts.append(f'<text x="{x}" y="{y}" text-anchor="middle" fill="#273f54" font-size="11.2" font-weight="650">{escape(name)}</text>')
    for n, (kind, name) in nodes.items():
        x, y = xy(layout, n)
        w, height = dimensions(kind)
        _, header, ink = palette[layout["nodes"][n][0]]
        if kind == "action":
            parts.append(f'<rect x="{x-w/2}" y="{y-height/2}" width="{w}" height="{height}" rx="9" fill="#fff" stroke="{ink}" stroke-width="1.45"/>')
            lines = textwrap.wrap(name, 29, break_long_words=False)
            extra = n in layout["sections"]
            for i, line in enumerate(lines):
                py = y + 4.7 + 14*(i-(len(lines)-1)/2) - (5 if extra else 0)
                parts.append(f'<text x="{x}" y="{py}" text-anchor="middle" fill="#172f45" font-size="13" font-weight="650">{escape(line)}</text>')
            if extra:
                parts.append(f'<rect x="{x-4.5}" y="{y+11.5}" width="9" height="9" rx="1" fill="{header}" stroke="{ink}"/><path d="M {x-2.5} {y+16} h 5 M {x} {y+13.5} v 5" stroke="{ink}"/>')
        elif kind in {"decide", "merge"}:
            r = w/2
            s = 5 if kind == "merge" else 7
            parts.append(f'<path d="M {x} {y-r} L {x+r} {y} L {x} {y+r} L {x-r} {y} Z" fill="#fff4d9" stroke="#935f1a" stroke-width="1.6"/>')
            parts.append(f'<path d="M {x-s} {y-s} L {x+s} {y+s} M {x+s} {y-s} L {x-s} {y+s}" stroke="#935f1a" stroke-width="1.6"/>')
            if kind == "decide":
                label_w = len(name)*6.8 + 12
                bg = palette[layout["nodes"][n][0]][0]
                parts.append(f'<rect x="{x-label_w/2}" y="{y+r+4}" width="{label_w}" height="16" rx="3" fill="{bg}"/>')
                parts.append(f'<text x="{x}" y="{y+r+16}" text-anchor="middle" font-size="12" fill="#5d421c" font-weight="700">{escape(name)}</text>')
        else:
            stroke = 3.4 if kind == "endEvent" else 1.65
            parts.append(f'<circle cx="{x}" cy="{y}" r="15" fill="#fff" stroke="{ink}" stroke-width="{stroke}"/>')
            parts.append(f'<text x="{x+25}" y="{y+4}" font-size="11" fill="{ink}" font-weight="700">{name}</text>')
    return "\n".join(parts + ["</g></svg>", ""])


def markdown(views, layouts):
    def figure(key, alt, *, open_model=False):
        base = "workflow/diagrams/" + layouts[key]["slug"]
        target = f"{base}.bpmn" if open_model else f"{base}.svg"
        return f"[![{alt}]({base}.svg)]({target})\n\n[Full-size SVG]({base}.svg) · [Editable BPMN]({base}.bpmn)"
    return f"""<!-- Generated by workflow/generate.py; edit the SysML and layout sources. -->
# Systems engineering workflow for the PLE harness

Team review draft · From customer needs and CONOPS to a documented handoff or hold. [Traceability and UAF crosswalk](#traceability-and-uaf-crosswalk)

## {views['lifecycle'][0]}

Start from the brief and its source revisions. Before building, give each hard requirement a measurable pass condition, a check, and a place to record evidence.

{figure('lifecycle', 'Three swimlanes: scope and clarify, baseline and design, verify and validate, then approve handoff or hold.')}

## Traceability and UAF crosswalk

This PLE adaptation of the [OMG UAF architecture guide](https://www.omg.org/spec/UAF/1.3#InformativeDocuments) connects the task brief to the architecture and rollout decisions. The numbered steps are a review order, not mandatory gates. Tailor and revisit them as the evidence changes.

{figure('uafView', 'Ten UAF-inspired steps from scoping and drivers through operations, resources, risks, milestones, and actual evidence.', open_model=True)}

Keep stable IDs across **need → scenario → requirement → design → check → verdict**. For device takeoff, trace the workbook totals to the source drawing revision and a reconciliation check. A passing check is not the same as acceptance for intended use.

[Open the detailed crosswalk](workflow/README.md#what-gets-traced) · [Back to engineering lifecycle](#engineering-lifecycle)

## {views['verificationView'][0]}

{figure('verificationView', 'Check each hard requirement. Repair once if permitted, rerun affected checks, and hold if evidence is not acceptable.')}

**Pilot:** Compare baseline vs. checklist + one bounded repair on the same public device-takeoff and cooling-tower inputs. [Review notes and trace example](workflow/README.md) · [SysML v2 source](workflow/PLEWorkflow.sysml)

**Team review:** David and Reema, where can we insert the checklist with the smallest harness change? Which two device-takeoff checks should run automatically first? Juan will review assumptions, pass conditions and results.
"""


def render():
    views = parse((HERE/"PLEWorkflow.sysml").read_text())
    layouts = json.loads((HERE/"review_layout.json").read_text())
    require(set(layouts) == set(views), "Missing layout/view")
    outputs = {HERE.parent/"SYSTEMS-ENGINEERING-WORKFLOW.md": markdown(views, layouts)}
    for key, (title, nodes, edges) in views.items():
        layout = layouts[key]
        require(set(layout["sections"].values()) <= set(views) - {key}, "Unknown referenced workflow")
        geometry = list(routes(nodes, edges, layout))
        base = HERE/"diagrams"/layout["slug"]
        outputs[base.with_suffix(".bpmn")] = bpmn(key, title, nodes, edges, layout, geometry)
        outputs[base.with_suffix(".svg")] = svg(title, nodes, layout, geometry)
    return outputs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--check", action="store_true", help="Fail if any generated file differs")
    args = ap.parse_args()
    for path, content in render().items():
        data = content.encode("utf-8")
        if args.check:
            require(path.is_file() and path.read_bytes() == data, f"Regenerate {path.name}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)


if __name__ == "__main__":
    main()
