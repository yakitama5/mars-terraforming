"""3フレームのカメラ姿勢(camera→world)と焦点距離を、中央フレーム近傍で2次補間する。"""
import unittest

import numpy as np

# 3x3部の直交性誤差 max|R^T R - I| がこの値以上なら不正とする
ORTHO_TOL = 1e-4
# 最下行 [0, 0, 0, 1] の許容誤差(float32程度の誤差を許す)
BOTTOM_TOL = 1e-6
# 相対回転角が π からこの幅[rad]以内なら、対数が不安定なため不正とする
PI_MARGIN = 1e-2


def _as_float64(value, shape, name):
    """実数配列であること、形状、有限性を検査して float64 に変換する。"""
    try:
        arr = np.asarray(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"{name} を配列に変換できません") from exc
    # 真偽値、複素数、文字列、object は受け付けない
    if arr.dtype.kind not in "fiu":
        raise ValueError(f"{name} は実数でなければなりません")
    if arr.shape != shape:
        raise ValueError(f"{name} の形状は {shape} が必要です: {arr.shape}")
    arr = arr.astype(np.float64)
    if not np.all(np.isfinite(arr)):
        raise ValueError(f"{name} に非有限値が含まれています")
    return arr


def _project_so3(r):
    """検査済みのほぼ直交な行列を、SVDで最も近い回転行列へ射影する。"""
    u, _, vt = np.linalg.svd(r)
    # 入力の行列式が正なので、u @ vt の行列式も +1 になる
    return u @ vt


def _check_rotation(r, name):
    """直交性と行列式の符号を検査し、SO3へ射影して返す。"""
    # 巨大な値によるオーバーフローを避けるため、先に要素の大きさを確認する
    if np.max(np.abs(r)) > 1.1:
        raise ValueError(f"{name} の3x3部が直交行列ではありません")
    if np.max(np.abs(r.T @ r - np.eye(3))) >= ORTHO_TOL:
        raise ValueError(f"{name} の3x3部の直交性誤差が大きすぎます")
    if np.linalg.det(r) <= 0.0:
        raise ValueError(f"{name} の3x3部に反射が含まれています")
    return _project_so3(r)


def _log_so3(r):
    """回転行列を回転ベクトルに変換する。±π近傍は ValueError。"""
    # vee = sin(θ) * 回転軸
    vee = 0.5 * np.array([r[2, 1] - r[1, 2],
                          r[0, 2] - r[2, 0],
                          r[1, 0] - r[0, 1]])
    s = np.linalg.norm(vee)
    c = 0.5 * (np.trace(r) - 1.0)
    # arccos は微小角で桁落ちするため atan2 を使う
    theta = np.arctan2(s, c)
    if theta >= np.pi - PI_MARGIN:
        raise ValueError("隣接フレーム間の回転角が±πに近く、補間が定まりません")
    # 微小角では θ/sin(θ) を級数で評価する(π側は上で除外済み)
    scale = 1.0 + s * s / 6.0 if s < 1e-5 else theta / s
    return scale * vee


def _exp_so3(v):
    """回転ベクトルを回転行列に変換する(ロドリゲスの公式)。"""
    theta = np.linalg.norm(v)
    k = np.array([[0.0, -v[2], v[1]],
                  [v[2], 0.0, -v[0]],
                  [-v[1], v[0], 0.0]])
    # np.sinc(x) = sin(πx)/(πx) なので、θ=0 でも安定に評価できる
    a = np.sinc(theta / np.pi)                      # sin(θ)/θ
    b = 0.5 * np.sinc(theta / (2.0 * np.pi)) ** 2   # (1-cos(θ))/θ^2
    return np.eye(3) + a * k + b * (k @ k)


def interpolate(poses, focal, t):
    """時点 t の姿勢と焦点距離を返す。

    poses : (3,4,4) 前・当該・次フレームの camera→world 行列(列ベクトル規約)
    focal : (3,2)   各フレームの焦点距離[ピクセル]、すべて正
    t     : 当該フレームを0とする時点、-0.5以上0.5以下[フレーム]

    戻り値は (new_pose (4,4), new_focal (2,))、いずれも float64。
    不正な入力には ValueError を送出する。
    """
    poses = _as_float64(poses, (3, 4, 4), "poses")
    focal = _as_float64(focal, (3, 2), "focal")
    t = float(_as_float64(t, (), "t"))

    if not -0.5 <= t <= 0.5:
        raise ValueError("t は -0.5 以上 0.5 以下でなければなりません")
    if np.any(focal <= 0.0):
        raise ValueError("焦点距離は正でなければなりません")
    if np.any(np.abs(poses[:, 3, :] - [0.0, 0.0, 0.0, 1.0]) > BOTTOM_TOL):
        raise ValueError("poses の最下行は [0, 0, 0, 1] でなければなりません")

    r0, r1, r2 = (_check_rotation(poses[i, :3, :3], f"poses[{i}]")
                  for i in range(3))

    # 節点 -1, 0, +1 に対するラグランジュ2次の重み
    w = np.array([0.5 * t * (t - 1.0),
                  (1.0 - t) * (1.0 + t),
                  0.5 * t * (t + 1.0)])

    # 極端に大きな入力のオーバーフローは、直後の有限性検査で検出する
    with np.errstate(over="ignore", invalid="ignore"):
        new_trans = w @ poses[:, :3, 3]
        new_focal = w @ focal
    if not (np.all(np.isfinite(new_trans)) and np.all(np.isfinite(new_focal))):
        raise ValueError("補間結果が非有限になりました")
    # 2次補間は負の重みを持つため、正の入力でも結果が正とは限らない
    if np.any(new_focal <= 0.0):
        raise ValueError("補間した焦点距離が正になりません")

    # M1相対の対数空間で同じ重みを使う(M1自身の対数は0なので項は不要)
    v = w[0] * _log_so3(r1.T @ r0) + w[2] * _log_so3(r1.T @ r2)

    new_pose = np.eye(4)
    new_pose[:3, :3] = _project_so3(r1 @ _exp_so3(v))
    new_pose[:3, 3] = new_trans
    return new_pose, new_focal


# ---------------------------------------------------------------- テスト

def _series_exp(v):
    """実装とは独立な検証用の行列指数関数(テイラー級数)。"""
    x, y, z = v
    k = np.array([[0.0, -z, y], [z, 0.0, -x], [-y, x, 0.0]])
    result, term = np.eye(3), np.eye(3)
    for n in range(1, 40):
        term = term @ k / n
        result = result + term
    return result


def _make_poses(rotations, translations=None):
    """回転と並進のリストから (3,4,4) の姿勢配列を作る。"""
    poses = np.tile(np.eye(4), (3, 1, 1))
    poses[:, :3, :3] = rotations
    if translations is not None:
        poses[:, :3, 3] = translations
    return poses


class InterpolateTest(unittest.TestCase):
    TIMES = (-0.5, -0.2, 0.0, 0.3, 0.5)

    def setUp(self):
        self.base = _series_exp([0.4, -0.7, 0.2])
        self.poses = _make_poses([self.base] * 3)
        self.focal = np.full((3, 2), 1000.0)

    def assert_so3(self, pose):
        """結果が float64 の正常な剛体変換であることを確認する。"""
        r = pose[:3, :3]
        self.assertEqual(pose.dtype, np.float64)
        self.assertEqual(pose.shape, (4, 4))
        np.testing.assert_allclose(r.T @ r, np.eye(3), atol=1e-13)
        self.assertAlmostEqual(np.linalg.det(r), 1.0, places=12)
        np.testing.assert_array_equal(pose[3], [0.0, 0.0, 0.0, 1.0])

    def assert_invalid(self, poses=None, focal=None, t=0.25):
        """ValueError になることを確認する。"""
        with self.assertRaises(ValueError):
            interpolate(self.poses if poses is None else poses,
                        self.focal if focal is None else focal, t)

    def test_multi_axis_rotation(self):
        # 回転ベクトルが αt + βt^2 で変化し、前後で回転軸が異なる場合
        alpha = np.array([0.12, -0.05, 0.08])
        beta = np.array([-0.03, 0.06, 0.04])
        poses = _make_poses([self.base @ _series_exp(alpha * k + beta * k * k)
                             for k in (-1, 0, 1)])
        for t in self.TIMES:
            with self.subTest(t=t):
                pose, _ = interpolate(poses, self.focal, t)
                expected = self.base @ _series_exp(alpha * t + beta * t * t)
                np.testing.assert_allclose(pose[:3, :3], expected, atol=1e-12)
                self.assert_so3(pose)

    def test_constant_angular_velocity(self):
        omega = np.array([0.2, 0.3, -0.1])
        poses = _make_poses([self.base @ _series_exp(k * omega)
                             for k in (-1, 0, 1)])
        for t in self.TIMES:
            with self.subTest(t=t):
                pose, _ = interpolate(poses, self.focal, t)
                np.testing.assert_allclose(
                    pose[:3, :3], self.base @ _series_exp(t * omega),
                    atol=1e-12)
                self.assert_so3(pose)

    def test_quadratic_position_and_focal(self):
        def position(t):
            return np.array([1 + 2 * t - 3 * t * t, -4 + t * t, 5 - 0.5 * t])

        def focal_at(t):
            return np.array([1000 + 20 * t + 8 * t * t,
                             1100 - 10 * t + 4 * t * t])

        poses = _make_poses([self.base] * 3, [position(k) for k in (-1, 0, 1)])
        focal = np.array([focal_at(k) for k in (-1, 0, 1)])
        for t in self.TIMES:
            with self.subTest(t=t):
                pose, new_focal = interpolate(poses, focal, t)
                np.testing.assert_allclose(pose[:3, 3], position(t), atol=1e-12)
                np.testing.assert_allclose(new_focal, focal_at(t), atol=1e-9)
                self.assertEqual(new_focal.dtype, np.float64)
                self.assertEqual(new_focal.shape, (2,))

    def test_tiny_angles(self):
        direction = np.array([1.0, -2.0, 0.5])
        for size in (0.0, 1e-12, 1e-9, 1e-6, 1e-4):
            with self.subTest(size=size):
                omega = size * direction
                poses = _make_poses([_series_exp(k * omega)
                                     for k in (-1, 0, 1)])
                pose, _ = interpolate(poses, self.focal, 0.5)
                np.testing.assert_allclose(
                    pose[:3, :3], _series_exp(0.5 * omega), atol=5e-15)
                self.assert_so3(pose)

    def test_float32_input(self):
        omega = np.array([0.05, -0.02, 0.03])
        poses = _make_poses([self.base @ _series_exp(k * omega)
                             for k in (-1, 0, 1)]).astype(np.float32)
        pose, new_focal = interpolate(
            poses, self.focal.astype(np.float32), np.float32(0.5))
        np.testing.assert_allclose(
            pose[:3, :3], self.base @ _series_exp(0.5 * omega), atol=1e-6)
        self.assert_so3(pose)
        self.assertEqual(new_focal.dtype, np.float64)

    def test_invalid_shape_and_type(self):
        self.assert_invalid(poses=self.poses[:2])
        self.assert_invalid(poses=self.poses[:, :3])
        self.assert_invalid(poses=self.poses.astype(complex))
        self.assert_invalid(focal=np.ones(3))
        self.assert_invalid(focal=[["a", "b"]] * 3)
        self.assert_invalid(t=[0.1])
        self.assert_invalid(t=None)

    def test_invalid_time(self):
        for t in (-0.5001, 0.5001, 1.0, np.nan, np.inf):
            with self.subTest(t=t):
                self.assert_invalid(t=t)

    def test_non_finite(self):
        for value in (np.nan, np.inf, -np.inf):
            with self.subTest(value=value):
                poses, focal = self.poses.copy(), self.focal.copy()
                poses[0, 0, 3] = value
                focal[2, 1] = value
                self.assert_invalid(poses=poses)
                self.assert_invalid(focal=focal)

    def test_invalid_focal(self):
        for value in (0.0, -1.0):
            with self.subTest(value=value):
                focal = self.focal.copy()
                focal[1, 0] = value
                self.assert_invalid(focal=focal)
        # 入力は正でも、補間結果が負になる場合
        self.assert_invalid(focal=[[1000, 1000], [1, 1], [1, 1]], t=0.5)

    def test_invalid_matrix(self):
        # 反射
        poses = self.poses.copy()
        poses[2, :3, 0] *= -1.0
        self.assert_invalid(poses=poses)
        # 直交性誤差が約2e-4なら拒否する
        poses = self.poses.copy()
        poses[0, :3, :3] *= 1.0 + 1e-4
        self.assert_invalid(poses=poses)
        # 直交性誤差が約2e-5なら受け付け、正しい回転へ戻す
        poses = self.poses.copy()
        poses[0, :3, :3] *= 1.0 + 1e-5
        self.assert_so3(interpolate(poses, self.focal, 0.25)[0])
        # 最下行の不正
        poses = self.poses.copy()
        poses[1, 3, 0] = 0.01
        self.assert_invalid(poses=poses)

    def test_near_pi(self):
        axis = np.array([1.0, 2.0, -2.0]) / 3.0
        for angle in (np.pi, -np.pi, np.pi - 1e-3, -np.pi + 1e-3):
            for index in (0, 2):
                with self.subTest(angle=angle, index=index):
                    poses = self.poses.copy()
                    poses[index, :3, :3] = (
                        self.base @ _series_exp(angle * axis))
                    self.assert_invalid(poses=poses)


if __name__ == "__main__":
    unittest.main()
