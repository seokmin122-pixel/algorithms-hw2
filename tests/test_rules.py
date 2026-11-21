import ast
import os
import unittest


class TestNoBuiltinHashStructuresInSrc(unittest.TestCase):
    """src/ 내부 모든 파이썬 파일에서 dict, set, 내장 hash() 사용이 0건인지 AST로 검증."""

    def test_src_forbids_dict_set_and_builtin_hash(self):
        project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        src_dir = os.path.join(project_root, "src")
        violations = []

        for fname in sorted(os.listdir(src_dir)):
            if not fname.endswith(".py"):
                continue
            fpath = os.path.join(src_dir, fname)
            with open(fpath, encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=fpath)

            for node in ast.walk(tree):
                if isinstance(node, (ast.Dict, ast.DictComp)):
                    violations.append(f"{fname}:{node.lineno} dict 리터럴/컴프리헨션 사용")
                elif isinstance(node, (ast.Set, ast.SetComp)):
                    violations.append(f"{fname}:{node.lineno} set 리터럴/컴프리헨션 사용")
                elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                    if node.func.id in ("dict", "set", "frozenset", "hash"):
                        violations.append(f"{fname}:{node.lineno} 금지된 내장 호출 {node.func.id}()")

        self.assertEqual(violations, [], "금지된 내장 해시 자료구조/함수 발견:\n" + "\n".join(violations))


if __name__ == "__main__":
    unittest.main()
