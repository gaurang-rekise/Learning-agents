"""Agent definitions against schemas/agent.schema.json."""
import glob, json, os, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

try:
    import yaml
except ImportError:
    yaml = None


@unittest.skipIf(yaml is None, "pyyaml not installed")
class TestAgents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(REPO, "schemas", "agent.schema.json")) as fh:
            cls.schema = json.load(fh)
        cls.files = sorted(glob.glob(os.path.join(REPO, "agents", "*.yaml")))

    def test_there_are_agents(self):
        self.assertTrue(self.files)

    def test_all_parse_and_carry_required_fields(self):
        """The reduced form (id/name/purpose only) drifted in once already."""
        required = self.schema.get("required", [])
        for path in self.files:
            with self.subTest(agent=os.path.basename(path)):
                with open(path) as fh:
                    doc = yaml.safe_load(fh)
                self.assertIsInstance(doc, dict)
                for key in required:
                    self.assertIn(key, doc)

    def test_all_declare_claude_compatibility(self):
        """install_claude.sh existed while no agent declared claude support."""
        for path in self.files:
            with self.subTest(agent=os.path.basename(path)):
                with open(path) as fh:
                    doc = yaml.safe_load(fh)
                compat = doc.get("model_compatibility") or []
                joined = " ".join(str(c).lower() for c in compat)
                self.assertIn("claude", joined)

    def test_system_prompts_are_not_stubs(self):
        """socratic-tutor once specified five behaviours in 39 words while the
        real technique lived only in session transcripts."""
        for path in self.files:
            with self.subTest(agent=os.path.basename(path)):
                with open(path) as fh:
                    doc = yaml.safe_load(fh)
                self.assertGreater(len(str(doc.get("system_prompt", ""))), 400)


class TestPedagogyReferences(unittest.TestCase):
    def test_every_format_file_is_listed_in_the_registry(self):
        """techniques.md exists to stop a technique being specified and never
        implemented. A format nothing points at is the same failure."""
        fmt_dir = os.path.join(REPO, "pedagogy", "formats")
        with open(os.path.join(REPO, "pedagogy", "techniques.md")) as fh:
            registry = fh.read()
        with open(os.path.join(REPO, "pedagogy", "session-shape.md")) as fh:
            shape = fh.read()
        for name in sorted(os.listdir(fmt_dir)):
            if not name.endswith(".md"):
                continue
            with self.subTest(fmt=name):
                stem = name[:-3]
                self.assertTrue(stem in registry or stem in shape,
                                f"{name} is referenced by neither "
                                "techniques.md nor session-shape.md")

    def test_notes_are_excluded_from_the_checkpoint_write_list(self):
        """An agent writing notes.md destroys the only artifact in the archive
        that is evidence of the learner's own thinking."""
        with open(os.path.join(REPO, "pedagogy", "session-shape.md")) as fh:
            shape = fh.read()
        self.assertIn("not on this list", shape)
        with open(os.path.join(REPO, "agents",
                               "progress-mentor-agent.yaml")) as fh:
            mentor = fh.read()
        self.assertIn("Never write into notes.md", mentor)


if __name__ == "__main__":
    unittest.main()
