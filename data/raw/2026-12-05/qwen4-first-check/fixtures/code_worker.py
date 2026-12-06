"""Run the trusted test suite against a restricted, in-memory patch."""

import builtins
from pathlib import Path
import resource
import runpy
import sys
import types
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from graders import SAFE_BUILTIN_NAMES, check_code


def main():
    candidate = Path(sys.argv[1])
    source = candidate.read_text(encoding="utf-8")
    tree = check_code(source)
    resource.setrlimit(resource.RLIMIT_CPU, (2, 3))
    resource.setrlimit(resource.RLIMIT_AS, (192 * 1024**2, 192 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    module = types.ModuleType("windows")
    module.__dict__["__builtins__"] = {name: getattr(builtins, name) for name in SAFE_BUILTIN_NAMES}
    exec(compile(tree, "windows.py", "exec"), module.__dict__)
    sys.modules["windows"] = module
    namespace = runpy.run_path(str(candidate.with_name("test_windows.py")))
    holdout = runpy.run_path(str(candidate.with_name("hidden_tests.py")))
    suite = unittest.TestSuite(
        unittest.defaultTestLoader.loadTestsFromTestCase(case)
        for case in (namespace["MergeWindowsTest"], holdout["HeldOutWindowsTest"])
    )
    expected = suite.countTestCases()
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    verified = expected > 0 and result.testsRun == expected and not result.skipped and result.wasSuccessful()
    return 0 if verified else 1


if __name__ == "__main__":
    sys.exit(main())
