"""The installer: it must never destroy a learner's work."""
import glob, os, subprocess, tempfile, unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
INSTALLER = os.path.join(REPO, "install", "install_learning_agents.sh")


def install(target, provider="all", force=False):
    cmd = ["bash", INSTALLER, "--provider", provider, "--target", target]
    if force:
        cmd.append("--force")
    return subprocess.run(cmd, capture_output=True, text=True)


class TestFreshInstall(unittest.TestCase):
    def test_seeds_every_record_the_orchestrator_demands(self):
        """The orchestrator opens with 'you MUST load profile.md'.

        Before records were seeded, a fresh install booted straight into that
        instruction against a directory that had never been created.
        """
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(install(d).returncode, 0)
            for name in ("profile.md", "roadmap.md", "mastery.md", "deck.md",
                         "notes.md", "sessions/_TEMPLATE.md"):
                self.assertTrue(
                    os.path.exists(os.path.join(d, "learner_records", name)),
                    f"missing {name}")

    def test_ships_the_toolchain_the_hooks_depend_on(self):
        with tempfile.TemporaryDirectory() as d:
            install(d)
            for name in ("status.py", "review.py", "srs.py", "records.py"):
                self.assertTrue(os.path.exists(os.path.join(d, "tools", name)))

    def test_does_not_ship_bytecode(self):
        with tempfile.TemporaryDirectory() as d:
            install(d)
            self.assertFalse(os.path.exists(
                os.path.join(d, "tools", "__pycache__")))

    def test_ships_the_method(self):
        with tempfile.TemporaryDirectory() as d:
            install(d)
            pedagogy = os.path.join(d, ".learning-agents", "pedagogy")
            self.assertTrue(os.path.exists(
                os.path.join(pedagogy, "teaching-method.md")))
            self.assertTrue(os.path.exists(
                os.path.join(pedagogy, "techniques.md")))
            self.assertTrue(os.path.exists(
                os.path.join(pedagogy, "formats", "notes.md")))


class TestReinstall(unittest.TestCase):
    MARK = "LEARNER WROTE THIS AND IT MUST SURVIVE"

    def test_force_does_not_overwrite_learner_records(self):
        """--force rewrites generated files. It must never touch records.

        A learner's archive is the only irreplaceable thing in the tree.
        """
        with tempfile.TemporaryDirectory() as d:
            install(d)
            for name in ("profile.md", "notes.md", "mastery.md", "deck.md"):
                path = os.path.join(d, "learner_records", name)
                with open(path, "a") as fh:
                    fh.write(f"\n{self.MARK}\n")
            self.assertEqual(install(d, force=True).returncode, 0)
            for name in ("profile.md", "notes.md", "mastery.md", "deck.md"):
                with open(os.path.join(d, "learner_records", name)) as fh:
                    self.assertIn(self.MARK, fh.read(), f"clobbered {name}")

    def test_reinstall_refreshes_the_toolchain(self):
        """tools/ is code, not a record: fixes must reach existing learners."""
        with tempfile.TemporaryDirectory() as d:
            install(d)
            path = os.path.join(d, "tools", "srs.py")
            with open(path, "w") as fh:
                fh.write("# stale\n")
            install(d)
            with open(path) as fh:
                self.assertIn("MIN_EASE", fh.read())


class TestTemplateSingleSourcing(unittest.TestCase):
    def test_generated_files_come_from_install_templates(self):
        """Both installers once embedded their own copy of every generated
        file, and they drifted apart. The sentinel check meant whichever
        platform ran first silently won forever."""
        with tempfile.TemporaryDirectory() as d:
            install(d)
            for name in ("CLAUDE.md", "AGENTS.md", "GEMINI.md"):
                with open(os.path.join(d, name)) as fh:
                    self.assertIn("learning-agents:generated", fh.readline())

    def test_powershell_installer_reads_the_same_templates(self):
        """pwsh is not available in CI, so this is a static parity check."""
        ps1 = os.path.join(REPO, "install", "install_learning_agents.ps1")
        sh = os.path.join(REPO, "install", "install_learning_agents.sh")
        with open(ps1) as fh:
            ps_text = fh.read()
        with open(sh) as fh:
            sh_text = fh.read()
        for tpl in os.listdir(os.path.join(REPO, "install", "templates")):
            self.assertIn(tpl, ps_text, f"ps1 never references {tpl}")
            self.assertIn(tpl, sh_text, f"sh never references {tpl}")

    def test_every_template_seeded_by_one_is_seeded_by_the_other(self):
        tpl_dir = os.path.join(REPO, "learner_records", "TEMPLATES")
        with open(os.path.join(REPO, "install",
                               "install_learning_agents.ps1")) as fh:
            ps1 = fh.read()
        with open(os.path.join(REPO, "install",
                               "install_learning_agents.sh")) as fh:
            sh = fh.read()
        for name in os.listdir(tpl_dir):
            if name == "README.md":
                continue
            self.assertEqual(name in ps1, name in sh,
                             f"{name} is seeded by only one installer")


class TestSyntax(unittest.TestCase):
    def test_shell_scripts_parse(self):
        scripts = glob.glob(os.path.join(REPO, "install", "*.sh")) + \
                  glob.glob(os.path.join(REPO, ".claude", "hooks", "*.sh"))
        self.assertTrue(scripts)
        for script in scripts:
            r = subprocess.run(["bash", "-n", script],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"{script}: {r.stderr}")


if __name__ == "__main__":
    unittest.main()
