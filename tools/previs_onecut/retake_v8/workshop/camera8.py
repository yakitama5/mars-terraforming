"""検査時だけ原版の光学キーを読み、露光中のレンズ設定を独立して確認する。"""


class Aperture:
    def __init__(self, shot, overhead=None):
        from rail04 import curves, frame
        self.sample = frame
        self.shot = shot
        if overhead is not None:
            from camera_trace import sample
            self.sample = lambda sc,k:sample(sc,k,423,0)
        self.data = (shot.cam if overhead is None else overhead).data
        assert self.data.dof.use_dof and self.data.dof.focus_object is None
        self.action = self.data.animation_data.action
        paths = {'dof.focus_distance','dof.aperture_fstop'}
        self.controls = [c for c in curves(self.action) if c.data_path in paths]
        assert len(self.controls)==2 and {c.data_path for c in self.controls}==paths

    def mute(self, state):
        for c in self.controls:
            c.mute = state
        self.action.update_tag()
        self.data.update_tag()

    def set(self, k, row, planned):
        camera = row['camera']
        assert camera['focus_m']==planned['original_m'] and camera['fstop']==planned['original_fstop']
        self.mute(True)
        self.data.dof.focus_distance = float(planned['focus_m'])
        self.data.dof.aperture_fstop = float(planned['fstop'])
        self.shot.office.update()
        actual = self.sample(self.shot.sc,k)
        for key in camera.keys()-{'fstop','focus_m'}:
            assert actual[key]==camera[key],(k,key)
        for key in ('fstop','focus_m'):
            assert abs(actual[key]-planned[key]) < 2.e-5,(k,key,actual[key],planned[key])
        row['camera'] = actual
        return actual


def exposure(shot, row, samples=44):
    cy = shot.sc.cycles
    cy.samples = row['samples'] = samples
    cy.adaptive_min_samples = row['min_samples'] = 12
    cy.adaptive_threshold = .027
    row['threshold'] = cy.adaptive_threshold
