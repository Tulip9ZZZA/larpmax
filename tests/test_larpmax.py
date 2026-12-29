#!/usr/bin/env python3
"""Seam tests for larpmax scripts (standard library unittest only)."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run_cmd(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        args,
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )


class TestLarpmaxSeams(unittest.TestCase):
    def test_builtin_self_tests(self) -> None:
        cmds = [
            [sys.executable, "scripts/repo_mapper.py", "--self-test"],
            [sys.executable, "scripts/ssml_export.py", "--self-test"],
            [sys.executable, "scripts/verify_citations.py", "--self-test"],
            [sys.executable, "scripts/larpmax.py", "--self-test"],
            [sys.executable, "scripts/vo_pauses.py", "--self-test"],
            ["node", "scripts/render.mjs", "--self-test"],
            ["node", "scripts/deslop_scan.mjs", "--self-test"],
        ]
        for cmd in cmds:
            res = run_cmd(cmd)
            self.assertEqual(
                res.returncode,
                0,
                f"Self-test failed for {' '.join(cmd)}:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}",
            )

    def test_template_and_demo_pass_deslop(self) -> None:
        for rel in ("templates/module-player.html", "examples/demo-module/scene.html"):
            res = run_cmd(["node", "scripts/deslop_scan.mjs", rel])
            self.assertEqual(
                res.returncode,
                0,
                f"{rel} failed deslop_scan:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}",
            )

    def test_cli_verify_on_demo_and_external(self) -> None:
        res_demo = run_cmd([
            sys.executable,
            "scripts/larpmax.py",
            "verify",
            "examples/demo-module",
            "--eval-feynman",
        ])
        self.assertEqual(res_demo.returncode, 0, res_demo.stdout + res_demo.stderr)

        res_ext = run_cmd([
            sys.executable,
            "scripts/larpmax.py",
            "verify",
            "examples/external-motion-craft",
        ])
        self.assertEqual(res_ext.returncode, 0, res_ext.stdout + res_ext.stderr)

        res_sd = run_cmd([
            sys.executable,
            "scripts/larpmax.py",
            "verify",
            "examples/safedupes-level1-paper",
        ])
        self.assertEqual(res_sd.returncode, 0, res_sd.stdout + res_sd.stderr)

        res_lab = run_cmd([
            sys.executable,
            "scripts/verify_citations.py",
            "--truth",
            "examples/safedupes-level1-paper/module_truth.json",
            "--files",
            "examples/safedupes-level1-paper/study-lab.html",
        ])
        self.assertEqual(res_lab.returncode, 0, res_lab.stdout + res_lab.stderr)

    def test_repo_mapper_class_methods_and_citation_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            truth_path = Path(tmp) / "truth.json"
            res = run_cmd([sys.executable, "scripts/repo_mapper.py", str(ROOT), "--out", str(truth_path)])
            self.assertEqual(res.returncode, 0, res.stderr)
            truth = json.loads(truth_path.read_text(encoding="utf-8"))
            all_anchors = [s["anchor"] for f in truth["files"] for s in f["symbols"]]
            # Verify Python class methods are emitted as ClassName.method
            method_anchor = next((a for a in all_anchors if "TestLarpmaxSeams.test_builtin_self_tests" in a), None)
            self.assertIsNotNone(method_anchor, f"Missing class method anchor in {all_anchors[:10]}")

            sample_doc = Path(tmp) / "doc.md"
            sample_doc.write_text(f"Grounded in `{method_anchor}`.\n", encoding="utf-8")
            vres = run_cmd([
                sys.executable,
                "scripts/verify_citations.py",
                "--truth",
                str(truth_path),
                "--files",
                str(sample_doc),
            ])
            self.assertEqual(vres.returncode, 0, vres.stdout + vres.stderr)
            pres = run_cmd([sys.executable, "scripts/larpmax.py", "plan", str(truth_path)])
            self.assertEqual(pres.returncode, 0, pres.stdout + pres.stderr)
            self.assertIn("[Level 1]", pres.stdout)

    def test_no_em_or_en_dashes_in_docs(self) -> None:
        targets = [
            ROOT / "SKILL.md",
            *(ROOT / "styles").glob("*.md"),
            *(ROOT / "references").glob("*.md"),
        ]
        if (ROOT / "README.md").exists():
            targets.append(ROOT / "README.md")
        for path in targets:
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("\u2014", text, f"Em dash found in {path.relative_to(ROOT)}")
            self.assertNotIn("\u2013", text, f"En dash found in {path.relative_to(ROOT)}")


if __name__ == "__main__":
    unittest.main()
