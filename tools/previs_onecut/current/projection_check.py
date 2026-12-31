"""再撮影で変えてはいけないカメラと露光条件を元の撮影票と比較する。"""

def pose_equal(old, new):
    import numpy as np
    fields = ('camera_world', 'projection', 'lens_mm', 'focus_m', 'fstop', 'exposure_ev', 'shift')
    errors = {field: float(np.max(np.abs(np.asarray(old[field]) - np.asarray(new[field])))) for field in fields}
    if max(errors.values()) >= .00015:
        raise AssertionError(f'新解像度で画角またはカメラが変化: {errors}')
    return errors
