"""透過率の測定を旧窓の最後の1枚と重ね、カメラの移動を740まで追う。"""
from pathlib import Path
here=Path(__file__).resolve().parent
original=here.parent/'opacity36/extract.py'
source=original.read_text()
assert source.count('if 697 <= frame <= 731:')==1
source=source.replace('if 697 <= frame <= 731:','if 697 <= frame <= 741:')
source=source.replace('if 716 <= f <= 730:', 'if 716 <= f <= 740:')
source=source.replace('script=sha(Path(__file__)),','script=sha(Path(__file__)),extension=sha(ext),')
# F739以降の戻り煙は密度ゼロで非表示。画面手前の煙だけを通す。
source=source.replace("    assert all(result[k] == bank[k] for k in ('mass', 'hash', 't'))","""    if f<=738:
        assert all(result[k]==bank[k] for k in ('mass','hash','t'))
    else:
        assert result==bank==dict(t=f-366,mass=0.) and shot.reflux.bank.hide_render""")
source=source.replace('    np.testing.assert_allclose(shot.reflux.bank.location,', '    if f<=738:np.testing.assert_allclose(shot.reflux.bank.location,')
source=source.replace("bank_hash=bank['hash']", "bank_hash=bank.get('hash')")
exec(compile(source,str(original),'exec'),dict(__file__=str(original),ext=Path(__file__).resolve(),__name__='__main__'))
