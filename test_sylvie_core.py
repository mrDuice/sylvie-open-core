import tempfile
import unittest
from pathlib import Path
from sylvie_core import Ledger

class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "ledger.sqlite"
        self.ledger = Ledger(self.path)
        self.plan = self.ledger.draft("teaching", "Prepare a lesson", ["Outline", "Verify"])

    def test_no_tasks_before_approval(self):
        self.assertEqual(self.ledger.tasks("teaching"), [])
        self.assertEqual(len(self.ledger.drafts("teaching")), 1)

    def test_wrong_revision(self):
        with self.assertRaises(ValueError):
            self.ledger.approve("teaching", self.plan.id, "wrong")
        self.assertEqual(self.ledger.tasks("teaching"), [])
        self.assertEqual(len(self.ledger.drafts("teaching")), 1)

    def test_workspace_isolation(self):
        self.assertEqual(self.ledger.drafts("personal"), [])
        with self.assertRaises(ValueError):
            self.ledger.approve("personal", self.plan.id, self.plan.revision)
        ids = self.ledger.approve("teaching", self.plan.id, self.plan.revision)
        self.assertEqual(self.ledger.tasks("personal"), [])
        with self.assertRaises(ValueError):
            self.ledger.complete("personal", ids[0])

    def test_approval_is_single_use(self):
        ids = self.ledger.approve("teaching", self.plan.id, self.plan.revision)
        self.assertEqual(len(ids), 2)
        with self.assertRaises(ValueError):
            self.ledger.approve("teaching", self.plan.id, self.plan.revision)
        self.assertEqual(len(self.ledger.tasks("teaching")), 2)

    def test_dependency_order(self):
        a, b = self.ledger.approve("teaching", self.plan.id, self.plan.revision)
        with self.assertRaises(ValueError):
            self.ledger.complete("teaching", b)
        self.assertTrue(self.ledger.complete("teaching", a))
        self.assertFalse(self.ledger.complete("teaching", a))
        self.assertTrue(self.ledger.complete("teaching", b))

    def test_persistence(self):
        self.assertEqual(Ledger(self.path).drafts("teaching")[0], self.plan)

    def test_validation(self):
        for steps in [[], ["A", "a"], ["/shell"], ["line\nbreak"], ["x"*161]]:
            with self.subTest(steps=steps), self.assertRaises(ValueError):
                self.ledger.draft("teaching", "Invalid", steps)

    def test_audit_isolation(self):
        self.ledger.approve("teaching", self.plan.id, self.plan.revision)
        self.assertEqual([r["action"] for r in self.ledger.events("teaching")], ["drafted", "approved"])
        self.assertEqual(self.ledger.events("personal"), [])

if __name__ == "__main__":
    unittest.main()
