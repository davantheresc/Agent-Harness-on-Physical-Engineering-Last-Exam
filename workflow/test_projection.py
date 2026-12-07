"""Contract checks for the two review views; not a SysML language validator."""
import unittest
import xml.etree.ElementTree as ET
from generate import HERE, NS, parse, render


class ProjectionTests(unittest.TestCase):
    def setUp(self):
        self.source = (HERE/'PLEWorkflow.sysml').read_text()

    def test_generated_files_are_current(self):
        for path, expected in render().items():
            self.assertEqual(path.read_bytes(), expected.encode(), path.name)

    def test_duplicate_edge_fails(self):
        s = self.source.replace("first start then frameNeed;", "first start then frameNeed;\n        first start then frameNeed;", 1)
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            parse(s)

    def test_unsupported_statement_fails(self):
        with self.assertRaisesRegex(ValueError, "unsupported"):
            parse(self.source.replace("first start then frameNeed;", "fork sample;"))

    def test_release_and_repair_routing(self):
        views = parse(self.source)
        overview, verification = (set(views[key][2]) for key in ("lifecycle", "verificationView"))
        self.assertEqual({a for a, b, _ in overview if b == 'handoff'}, {"releaseGate"})
        self.assertIn(('releaseGate', 'handoff', 'releaseAccepted'), overview)
        self.assertIn(('releaseGate', 'hold', 'else'), overview)
        self.assertIn(('ready', 'clarify', 'else'), overview)
        self.assertIn(('clarify', 'baselineMerge', None), overview)
        self.assertIn(('pass', 'retry', 'else'), verification)
        self.assertIn(('retry', 'repair', 'canRepair'), verification)
        self.assertIn(('retry', 'issueMerge', 'else'), verification)
        self.assertIn(('repair', 'runMerge', None), verification)
        self.assertIn(('judgment', 'issueMerge', 'else'), verification)

    def test_uaf_step_order_and_round_trip_links(self):
        _, nodes, edges = parse(self.source)["uafView"]
        expected = ["start", "scope", "drivers", "capabilityPlan", "ops",
                    "serviceModel", "resources", "people", "resilience",
                    "portfolio", "instances", "done"]
        self.assertEqual(list(nodes)[2:], expected[1:-1])
        self.assertEqual(edges, [(a, b, None) for a, b in zip(expected, expected[1:])])
        page = (HERE.parent/"SYSTEMS-ENGINEERING-WORKFLOW.md").read_text()
        notes = (HERE/"README.md").read_text()
        self.assertIn("(#traceability-and-uaf-crosswalk)", page)
        self.assertIn("## Traceability and UAF crosswalk", page)
        self.assertIn("(workflow/diagrams/uaf-architecture-workflow.svg)]"
                      "(workflow/diagrams/uaf-architecture-workflow.bpmn)", page)
        self.assertIn("(../SYSTEMS-ENGINEERING-WORKFLOW.md#traceability-and-uaf-crosswalk)", notes)

    def test_semantic_references_and_di_geometry(self):
        for path in sorted((HERE/'diagrams').glob('*.bpmn')):
            root = ET.parse(path).getroot()
            process = root.find("bpmn:process", NS)
            self.assertEqual(process.get('isExecutable'), 'false')
            ids = {e.get("id") for e in process.iter() if e.get("id")}
            flows = {e.get("id"): e for e in process.findall("bpmn:sequenceFlow", NS)}
            plane = root.find('bpmndi:BPMNDiagram/bpmndi:BPMNPlane', NS)
            for s in plane:
                self.assertIn(s.get("bpmnElement"), ids)
            self.assertEqual({e.get("bpmnElement") for e in plane.findall("bpmndi:BPMNEdge", NS)}, set(flows))
            for f in flows.values():
                self.assertIn(f.get("sourceRef"), ids)
                self.assertIn(f.get("targetRef"), ids)
            for g in process.findall("bpmn:exclusiveGateway", NS):
                if g.get("gatewayDirection") == "Diverging":
                    default = flows[g.get("default")]
                    self.assertEqual(default.get("sourceRef"), g.get("id"))
                    self.assertIsNone(default.find("bpmn:conditionExpression", NS))


if __name__ == '__main__':
    unittest.main()
