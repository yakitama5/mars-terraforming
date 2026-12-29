import unittest
import numpy as np

def project_points(world, proj, xyz, w, h):
    """world: カメラ→ワールド(列ベクトル規約)。depthはローカル-Z方向の距離(後方は負)。"""
    try:
        world, proj, xyz = (np.asarray(a, dtype=float) for a in (world, proj, xyz))
        w, h = float(w), float(h)
    except (TypeError, OverflowError) as e:
        raise ValueError("数値に変換できない入力") from e
    if world.shape != (4, 4) or proj.shape != (4, 4) or xyz.ndim != 2 or xyz.shape[1] != 3:
        raise ValueError("形状は(4,4),(4,4),(N,3)が必要")
    if not all(np.isfinite(a).all() for a in (world, proj, xyz)):
        raise ValueError("非有限値")
    if not (0 < w < np.inf and 0 < h < np.inf):
        raise ValueError("w,hは正の有限値が必要")
    if min(np.linalg.matrix_rank(world), np.linalg.matrix_rank(proj)) < 4:
        raise ValueError("特異行列")
    cam = np.linalg.solve(world, np.c_[xyz, np.ones(len(xyz))].T)
    clip = (proj @ cam).T
    depth, wc = -cam[2], clip[:, 3]
    front = (wc > 1e-9) & (depth > 0)
    inside = front & (np.abs(clip[:, :3]) <= wc[:, None] * (1 + 1e-9)).all(axis=1)
    xy = np.full((len(xyz), 2), np.nan)
    ndc = clip[front, :2] / wc[front, None]
    xy[front] = (ndc * [1, -1] + 1) * [w / 2, h / 2]
    return xy, inside, depth

class ProjectPointsTest(unittest.TestCase):
    # 縦FOV90度, aspect=2, near=1, far=10, 画面200x100
    P = np.array([[.5, 0, 0, 0], [0, 1, 0, 0], [0, 0, -11/9, -20/9], [0, 0, -1, 0]])
    def check(self, pts, xy, inside, depth, world=np.eye(4)):
        a, b, c = project_points(world, self.P, pts, 200, 100)
        np.testing.assert_allclose(a, xy, atol=1e-7)
        np.testing.assert_array_equal(b, inside)
        np.testing.assert_allclose(c, depth, atol=1e-9)
    def test_origin(self):
        self.check([[0, 0, -5], [1, 1, -5]], [[100, 50], [110, 40]], [True] * 2, [5, 5])
    def test_translation(self):
        m = np.eye(4); m[:3, 3] = [1, 2, 3]
        self.check([[1, 2, -2], [2, 2, -2]], [[100, 50], [110, 50]], [True] * 2, [5, 5], m)
    def test_rotation(self):  # Y軸+90度: 前方は-X、右は-Z
        m = np.array([[0, 0, 1, 0], [0, 1, 0, 0], [-1, 0, 0, 0], [0, 0, 0, 1]])
        self.check([[-5, 0, 0], [-5, 0, -1]], [[100, 50], [110, 50]], [True] * 2, [5, 5], m)
    def test_depth_range(self):  # near手前とfar奥は不可視だがxyは有限
        self.check([[0, 0, -.5], [0, 0, -10.1]], [[100, 50]] * 2, [False] * 2, [.5, 10.1])
    def test_behind_and_zero_w(self):
        self.check([[0, 0, 5], [1, 0, 0]], np.full((2, 2), np.nan), [False] * 2, [-5, 0])
    def test_boundary(self):
        self.check([[-10, 5, -5], [10, -5, -5], [0, 0, -1], [0, 0, -10], [10.01, 0, -5]],
                   [[0, 0], [200, 100], [100, 50], [100, 50], [200.1, 50]], [True] * 4 + [False], [5, 5, 1, 10, 5])
    def test_invalid(self):
        I, P, X = np.eye(4), self.P, [[0, 0, -5]]
        for a in [(np.eye(3), P, X, 9, 9), (I, P, [0, 0, -5], 9, 9), (I, P, [[0, np.nan, -5]], 9, 9),
                  (np.full_like(I, np.inf), P, X, 9, 9), (np.zeros((4, 4)), P, X, 9, 9), (I, P * 0, X, 9, 9), (I, P, X, 0, 9)]:
            with self.subTest(args=a), self.assertRaises(ValueError):
                project_points(*a)

if __name__ == "__main__":
    unittest.main()
