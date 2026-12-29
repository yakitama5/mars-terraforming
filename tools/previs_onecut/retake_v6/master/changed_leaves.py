import math
import unittest
from fractions import Fraction


def _kind(value, path):
    """値の種別名を返す。不正型・非有限数・文字列以外のキーはValueError。"""
    t = type(value)
    if t is dict:
        for key in value:
            if type(key) is not str:
                raise ValueError(f"文字列以外のキー: path={path!r}, key={key!r}")
        return "dict"
    if t is list:
        return "list"
    if t is bool:
        return "bool"
    if t is int:
        return "number"
    if t is float:
        if not math.isfinite(value):
            raise ValueError(f"非有限数: path={path!r}, value={value!r}")
        return "number"
    if t is str:
        return "str"
    if value is None:
        return "none"
    raise ValueError(f"不正な型: path={path!r}, type={t.__name__}")


def _abs_delta(left, right, path):
    """数値差の絶対値を返す。両方intならint、それ以外はfloat。"""
    if type(left) is int and type(right) is int:
        return abs(left - right)
    try:
        # 巨大なintとfloatの混在でも桁落ちしないよう、厳密に引いてから丸める
        return float(abs(Fraction(left) - Fraction(right)))
    except OverflowError:
        raise ValueError(f"差が有限のfloatで表せない: path={path!r}") from None


def changed_leaves(a, b):
    """二つの辞書を深さ優先で比較し、異なるleafだけをyieldする。

    各要素は (path, left, right, abs_delta) のtuple。pathは辞書キーと
    リスト添字のtupleで、辞書はキーの昇順、リストは添字順に訪問する。

    intとfloatは同じ数値として比較し(1と1.0は等しい)、boolは数値と
    区別する。abs_deltaは両辺が数値のときだけ差の絶対値、他はNone。

    次の場合はValueErrorを送出する。
      - 最上位が辞書でない
      - 辞書のキー集合、またはリストの長さが異なる
      - 容器とスカラー、または辞書とリストの組み合わせ
      - 非有限数、JSON相当でない型、文字列以外のキー(両辺が同一でも)
      - 数値差が有限のfloatで表せない

    ジェネレータなので、例外は呼び出し時ではなく反復中に発生する。
    """
    if type(a) is not dict or type(b) is not dict:
        raise ValueError("最上位は両方とも辞書である必要がある")

    stack = [((), a, b)]
    while stack:
        path, left, right = stack.pop()
        left_kind = _kind(left, path)
        right_kind = _kind(right, path)

        if left_kind in ("dict", "list") or right_kind in ("dict", "list"):
            if left_kind != right_kind:
                raise ValueError(
                    f"構造の不一致: path={path!r}, {left_kind} と {right_kind}"
                )
            if left_kind == "dict":
                if left.keys() != right.keys():
                    raise ValueError(f"キー集合の不一致: path={path!r}")
                keys = sorted(left)
            else:
                if len(left) != len(right):
                    raise ValueError(f"リスト長の不一致: path={path!r}")
                keys = range(len(left))
            # 後入れ先出しなので、逆順に積むと昇順に訪問できる
            for key in reversed(keys):
                stack.append((path + (key,), left[key], right[key]))
        elif left_kind != right_kind:
            yield path, left, right, None
        elif left != right:
            delta = None
            if left_kind == "number":
                delta = _abs_delta(left, right, path)
            yield path, left, right, delta


class ChangedLeavesTest(unittest.TestCase):
    def diff(self, a, b):
        return list(changed_leaves(a, b))

    def assert_invalid(self, a, b):
        with self.assertRaises(ValueError):
            self.diff(a, b)

    def test_equal_ignores_dict_order(self):
        a = {"x": 1, "y": [True, None, "s"], "z": {}}
        b = {"z": {}, "y": [True, None, "s"], "x": 1}
        self.assertEqual(self.diff(a, b), [])

    def test_nested_paths_and_sorted_order(self):
        a = {"b": [1, {"d": 5, "c": 2}], "a": 10}
        b = {"a": 7, "b": [4, {"c": 3, "d": 9}]}
        self.assertEqual(
            self.diff(a, b),
            [
                (("a",), 10, 7, 3),
                (("b", 0), 1, 4, 3),
                (("b", 1, "c"), 2, 3, 1),
                (("b", 1, "d"), 5, 9, 4),
            ],
        )

    def test_list_index_order_is_numeric(self):
        result = self.diff({"v": [0] * 12}, {"v": [1] * 12})
        self.assertEqual([r[0] for r in result], [("v", i) for i in range(12)])

    def test_int_and_float_are_same_kind(self):
        self.assertEqual(self.diff({"x": 1}, {"x": 1.0}), [])
        self.assertEqual(
            self.diff({"x": 1}, {"x": 2.5}), [(("x",), 1, 2.5, 1.5)]
        )

    def test_large_int_and_float_delta(self):
        n = 2**53 + 1
        self.assertEqual(
            self.diff({"x": n}, {"x": float(2**53)}),
            [(("x",), n, float(2**53), 1.0)],
        )

    def test_bool_is_not_number(self):
        result = self.diff({"x": True, "y": 0}, {"x": 1, "y": False})
        self.assertEqual(
            result, [(("x",), True, 1, None), (("y",), 0, False, None)]
        )
        self.assertIs(result[0][1], True)
        self.assertIs(result[1][2], False)

    def test_non_numeric_changes_have_no_delta(self):
        a = {"b": True, "n": None, "s": "old", "t": "1"}
        b = {"b": False, "n": "x", "s": "new", "t": 1}
        self.assertEqual(
            self.diff(a, b),
            [
                (("b",), True, False, None),
                (("n",), None, "x", None),
                (("s",), "old", "new", None),
                (("t",), "1", 1, None),
            ],
        )

    def test_structure_mismatch(self):
        cases = [
            ({"x": 1}, {"y": 1}),
            ({"x": 1}, {"x": 1, "y": 2}),
            ({"x": [1]}, {"x": [1, 2]}),
            ({"x": [1]}, {"x": 1}),
            ({"x": None}, {"x": {}}),
            ({"x": {}}, {"x": []}),
            ([], []),
        ]
        for a, b in cases:
            with self.subTest(a=a, b=b):
                self.assert_invalid(a, b)

    def test_non_finite_even_if_identical(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                self.assert_invalid({"x": value}, {"x": value})
                self.assert_invalid({"x": value}, {"x": "s"})

    def test_invalid_type_even_if_identical(self):
        for value in ((1, 2), {1}, b"x", 1j, object()):
            with self.subTest(value=value):
                self.assert_invalid({"x": value}, {"x": value})
        self.assert_invalid({1: "a"}, {1: "a"})

    def test_unrepresentable_delta(self):
        self.assert_invalid({"x": 1e308}, {"x": -1e308})

    def test_deep_nesting(self):
        a, b = {"k": 0}, {"k": 1}
        for _ in range(3000):
            a, b = {"k": a}, {"k": b}
        self.assertEqual(self.diff(a, b), [(("k",) * 3001, 0, 1, 1)])


if __name__ == "__main__":
    unittest.main()
