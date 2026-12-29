# Dear Mars v6　音響キューと原音

G は通し、F は章内の1始まり。開始サンプルは (G−1)×1600。試聴版の時間は [イベント表](audio_cues_v6.json)、素材の加工条件は [キャッシュ台帳](../../assets/v6_retake_assets/sound/sfx_cache/sfx_manifest.json) を参照。

| G | 根拠 | 効果 | 秒 | 原音 |
|---:|---|---|---:|---|
| 1 | S1 F1　master/frames.json・Scene 1 の先頭 | 深宇宙の底鳴り | 12.000 | [vent](#src-vent) |
| 61 | S1 F61　flyby v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大 | イオン推進の残響 | 9.433 | [jet](#src-jet) |
| 61 | S1 F61　flyby v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大 | 船尾の近接通過 | 3.167 | [jet](#src-jet) |
| 156 | S1 F156　pan_peak v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大 | 船影の後退 | 6.833 | [vent](#src-vent) |
| 344 | S1 F344　bridge scene01/timing01.py START 終端接続開始 | 星空から降りる気流 | 16.833 | [vent](#src-vent) |
| 361 | S2 F1　master/frames.json・Scene 2 の先頭 | 上空の風 | 8.300 | [grass](#src-grass) |
| 610 | S2 F250　field v4 scene02/final02/frames field_block 初回非ゼロ | 草原を渡る風 | 19.767 | [grass](#src-grass) |
| 757 | S2 F397　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 757 | S2 F397　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 757 | S2 F397　接近と右前脚の接地 | 潰れる草 | 0.420 | [crush](#src-crush) |
| 797 | S2 F437　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 797 | S2 F437　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 797 | S2 F437　接近と右前脚の接地 | 潰れる草 | 0.420 | [crush](#src-crush) |
| 830 | S2 F470　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 830 | S2 F470　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 830 | S2 F470　接近と右前脚の接地 | 潰れる草 | 0.190 | [crush](#src-crush) |
| 849 | S2 F489　macro scene02/measure04/trajectory.json 合焦距離最小 | 穂先の擦れ | 1.733 | [grass](#src-grass) |
| 849 | S2 F489　macro scene02/measure04/trajectory.json 合焦距離最小 | 迫る地響き | 2.167 | [launch](#src-launch) |
| 858 | S2 F498　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 858 | S2 F498　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 858 | S2 F498　接近と右前脚の接地 | 潰れる草 | 0.420 | [crush](#src-crush) |
| 882 | S2 F522　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 882 | S2 F522　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 882 | S2 F522　接近と右前脚の接地 | 潰れる草 | 0.420 | [crush](#src-crush) |
| 901 | S2 F541　接近と右前脚の接地 | 地面を伝う衝撃 | 0.520 | [thud](#src-thud) |
| 901 | S2 F541　接近と右前脚の接地 | 土の踏圧 | 0.320 | [thud](#src-thud) |
| 901 | S2 F541　接近と右前脚の接地 | 潰れる草 | 0.420 | [crush](#src-crush) |
| 901 | S2 F541　接近と右前脚の接地 | 押し出される土砂 | 0.460 | [gravel](#src-gravel) |
| 906 | S2 F546　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 912 | S2 F552　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 912 | S2 F552　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 914 | S2 F554　under v4 scene02/shot_path.py PATH 接地と追走の間の仰角最大 | 腹の下を抜ける風 | 1.467 | [vent](#src-vent) |
| 914 | S2 F554　under v4 scene02/shot_path.py PATH 接地と追走の間の仰角最大 | 近い鼻息 | 0.760 | [snort](#src-snort) |
| 917 | S2 F557　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 920 | S2 F560　v4 scene02/final02/qa/continuity.json controls.C.contacts F560.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 923 | S2 F563　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 923 | S2 F563　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 923 | S2 F563　v4 scene02/final02/qa/continuity.json controls.A.contacts F563.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 924 | S2 F564　v4 scene02/final02/qa/continuity.json controls.B.contacts F564.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 928 | S2 F568　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 932 | S2 F572　v4 scene02/final02/qa/continuity.json controls.C.contacts F573.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 933 | S2 F573　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 933 | S2 F573　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 933 | S2 F573　v4 scene02/final02/qa/continuity.json controls.A.contacts F574.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 933 | S2 F573　v4 scene02/final02/qa/continuity.json controls.B.contacts F574.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 937 | S2 F577　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 940 | S2 F580　v4 scene02/final02/qa/continuity.json controls.C.contacts F583.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 942 | S2 F582　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 942 | S2 F582　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 942 | S2 F582　v4 scene02/final02/qa/continuity.json controls.A.contacts F585.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 942 | S2 F582　v4 scene02/final02/qa/continuity.json controls.B.contacts F585.25 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 945 | S2 F585　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 949 | S2 F589　v4 scene02/final02/qa/continuity.json controls.C.contacts F594.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 950 | S2 F590　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 950 | S2 F590　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 950 | S2 F590　v4 scene02/final02/qa/continuity.json controls.B.contacts F596.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 952 | S2 F592　v4 scene02/final02/qa/continuity.json controls.A.contacts F598.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 954 | S2 F594　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 956 | S2 F596　v4 scene02/final02/qa/continuity.json controls.C.contacts F604.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 958 | S2 F598　chase scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置 | マンモスの咆哮 | 2.940 | [trumpet](#src-trumpet) |
| 958 | S2 F598　chase scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置 | 咆哮の鼻鳴り | 0.950 | [snort](#src-snort) |
| 959 | S2 F599　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 959 | S2 F599　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 959 | S2 F599　v4 scene02/final02/qa/continuity.json controls.B.contacts F608.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 960 | S2 F600　v4 scene02/final02/qa/continuity.json controls.A.contacts F608.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 962 | S2 F602　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 965 | S2 F605　v4 scene02/final02/qa/continuity.json controls.C.contacts F616.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 967 | S2 F607　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 967 | S2 F607　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 967 | S2 F607　v4 scene02/final02/qa/continuity.json controls.B.contacts F618.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 968 | S2 F608　v4 scene02/final02/qa/continuity.json controls.A.contacts F619.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 971 | S2 F611　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 974 | S2 F614　v4 scene02/final02/qa/continuity.json controls.C.contacts F626.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 976 | S2 F616　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 976 | S2 F616　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 976 | S2 F616　v4 scene02/final02/qa/continuity.json controls.B.contacts F629.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 977 | S2 F617　v4 scene02/final02/qa/continuity.json controls.A.contacts F630.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 979 | S2 F619　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 982 | S2 F622　v4 scene02/final02/qa/continuity.json controls.C.contacts F637.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 984 | S2 F624　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 984 | S2 F624　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 984 | S2 F624　v4 scene02/final02/qa/continuity.json controls.B.contacts F640.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 986 | S2 F626　v4 scene02/final02/qa/continuity.json controls.A.contacts F643.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 988 | S2 F628　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 990 | S2 F630　v4 scene02/final02/qa/continuity.json controls.C.contacts F647.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 992 | S2 F632　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 992 | S2 F632　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 994 | S2 F634　v4 scene02/final02/qa/continuity.json controls.A.contacts F653.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 994 | S2 F634　v4 scene02/final02/qa/continuity.json controls.B.contacts F652.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 996 | S2 F636　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 999 | S2 F639　v4 scene02/final02/qa/continuity.json controls.C.contacts F659.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1001 | S2 F641　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 1001 | S2 F641　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 1002 | S2 F642　v4 scene02/final02/qa/continuity.json controls.B.contacts F663.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1003 | S2 F643　v4 scene02/final02/qa/continuity.json controls.A.contacts F665.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1005 | S2 F645　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 1007 | S2 F647　v4 scene02/final02/qa/continuity.json controls.C.contacts F670.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1009 | S2 F649　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 1009 | S2 F649　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 1010 | S2 F650　v4 scene02/final02/qa/continuity.json controls.B.contacts F674.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1011 | S2 F651　v4 scene02/final02/qa/continuity.json controls.A.contacts F675.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1013 | S2 F653　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 1015 | S2 F655　v4 scene02/final02/qa/continuity.json controls.C.contacts F680.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1018 | S2 F658　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 1018 | S2 F658　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 1018 | S2 F658　v4 scene02/final02/qa/continuity.json controls.B.contacts F684.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1021 | S2 F661　v4 scene02/final02/qa/continuity.json controls.A.contacts F688.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1022 | S2 F662　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 1023 | S2 F663　v4 scene02/final02/qa/continuity.json controls.C.contacts F691.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1026 | S2 F666　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 1026 | S2 F666　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 1028 | S2 F668　v4 scene02/final02/qa/continuity.json controls.B.contacts F697.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1030 | S2 F670　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 1030 | S2 F670　v4 scene02/final02/qa/continuity.json controls.A.contacts F699.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1033 | S2 F673　v4 scene02/final02/qa/continuity.json controls.C.contacts F703.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1035 | S2 F675　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 1035 | S2 F675　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 1036 | S2 F676　v4 scene02/final02/qa/continuity.json controls.B.contacts F707.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1038 | S2 F678　v4 scene02/final02/qa/continuity.json controls.A.contacts F710.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1038 | S2 F678　swing scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置 | 槍の振り抜き | 0.270 | [swish](#src-swish) |
| 1039 | S2 F679　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 1041 | S2 F681　v4 scene02/final02/qa/continuity.json controls.C.contacts F713.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1045 | S2 F685　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 1045 | S2 F685　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 1047 | S2 F687　v4 scene02/final02/qa/continuity.json controls.B.contacts F718.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1048 | S2 F688　v4 scene02/final02/qa/continuity.json controls.A.contacts F720.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1048 | S2 F688　release scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置 | 槍の風切り | 0.180 | [swish](#src-swish) |
| 1048 | S2 F688　release scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置 | 飛翔の尾 | 1.300 | [grass](#src-grass) |
| 1050 | S2 F690　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 1052 | S2 F692　v4 scene02/final02/qa/continuity.json controls.C.contacts F724.0 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1056 | S2 F696　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 1056 | S2 F696　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 1057 | S2 F697　v4 scene02/final02/qa/continuity.json controls.B.contacts F729.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1061 | S2 F701　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 1061 | S2 F701　v4 scene02/final02/qa/continuity.json controls.A.contacts F733.5 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1062 | S2 F702　v4 scene02/final02/qa/continuity.json controls.C.contacts F734.25 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1067 | S2 F707　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.R | 0.360 | [thud](#src-thud) |
| 1067 | S2 F707　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.R | 0.340 | [crush](#src-crush) |
| 1069 | S2 F709　v4 scene02/final02/qa/continuity.json controls.B.contacts F741.5 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1072 | S2 F712　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.L | 0.360 | [thud](#src-thud) |
| 1072 | S2 F712　v4 scene02/final02/qa/continuity.json controls.A.contacts F744.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1074 | S2 F714　v4 scene02/final02/qa/continuity.json controls.C.contacts F746.5 → timing.output | 走者の接地 C | 0.230 | [gravel](#src-gravel) |
| 1078 | S2 F718　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 fore.L | 0.360 | [thud](#src-thud) |
| 1078 | S2 F718　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | 足元の砂塵 fore.L | 0.340 | [crush](#src-crush) |
| 1080 | S2 F720　v4 scene02/final02/qa/continuity.json controls.B.contacts F752.0 → timing.output | 走者の接地 B | 0.230 | [gravel](#src-gravel) |
| 1083 | S2 F723　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output | マンモスの足音 hind.R | 0.360 | [thud](#src-thud) |
| 1083 | S2 F723　v4 scene02/final02/qa/continuity.json controls.A.contacts F755.0 → timing.output | 走者の接地 A | 0.230 | [gravel](#src-gravel) |
| 1087 | S3 F3　land v4 scene03/final01/qa/cast.json 初接地上限から旧章尺を引き四捨五入 | 槍先と土 | 0.450 | [gravel](#src-gravel) |
| 1087 | S3 F3　land v4 scene03/final01/qa/cast.json 初接地上限から旧章尺を引き四捨五入 | 槍の着地 | 0.240 | [thud](#src-thud) |
| 1117 | S3 F33　dusk v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効 | 薄暮に鎮まる風 | 4.300 | [vent](#src-vent) |
| 1203 | S3 F119　calm v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効 | 夜の凪 | 6.067 | [room](#src-room) |
| 1246 | S3 F162　sea v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効 | 夜の寄せ波 | 10.967 | [surf](#src-surf) |
| 1385 | S4 F1　master/frames.json・Scene 4 の先頭 | 窓の向こうの波 | 14.100 | [surf](#src-surf) |
| 1385 | S4 F1　master/frames.json・Scene 4 の先頭 | 工房の室音 | 16.567 | [room](#src-room) |
| 1575 | S4 F191　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output | 定規の滑り | 0.933 | [graphite](#src-graphite) |
| 1603 | S4 F219　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output | 定規の止まり | 0.360 | [ruler](#src-ruler) |
| 1654 | S4 F270　draw v3/drafting.py stroke の始点 → scene04/timing04.py output | 鉛筆の一筆 | 1.267 | [graphite](#src-graphite) |
| 1654 | S4 F270　draw v3/drafting.py stroke の始点 → scene04/timing04.py output | 芯の接触 | 0.120 | [switch](#src-switch) |
| 1716 | S4 F332　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output | 定規の滑り | 1.633 | [graphite](#src-graphite) |
| 1765 | S4 F381　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output | 定規の止まり | 0.360 | [ruler](#src-ruler) |
| 1808 | S4 F424　wire scene04/timing04.py WIRE・LIFT・BUILT | 骨組みの出現 | 1.200 | [metal](#src-metal) |
| 1817 | S4 F433　lift scene04/timing04.py WIRE・LIFT・BUILT | 立ち上がる機体 | 2.557 | [jet](#src-jet) |
| 1882 | S4 F498　built scene04/timing04.py WIRE・LIFT・BUILT | 起立の固定 | 1.260 | [metal](#src-metal) |
| 1882 | S4 F498　built scene04/timing04.py WIRE・LIFT・BUILT | 遠い射場の機械音 | 4.573 | [vent](#src-vent) |
| 1927 | S4 F543　v4 scene05/final01/qa/countdown.json beat=f。初推力の5秒前 | 発射準備信号 5 | 0.132 | [beep](#src-beep) |
| 1927 | S4 F543　v4 scene05/final01/qa/countdown.json beat=f。初推力の5秒前 | 外板と塔腕の作動 | 0.740 | [metal](#src-metal) |
| 1957 | S5 F24　v4 scene05/final01/qa/countdown.json beat=f。初推力の4秒前 | 発射準備信号 4 | 0.132 | [beep](#src-beep) |
| 1957 | S5 F24　v4 scene05/final01/qa/countdown.json beat=f。初推力の4秒前 | 外板と塔腕の作動 | 0.740 | [metal](#src-metal) |
| 1987 | S5 F54　v4 scene05/final01/qa/countdown.json beat=f。初推力の3秒前 | 発射準備信号 3 | 0.132 | [beep](#src-beep) |
| 1987 | S5 F54　v4 scene05/final01/qa/countdown.json beat=f。初推力の3秒前 | 外板と塔腕の作動 | 0.740 | [metal](#src-metal) |
| 2000 | S5 F67　water v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値 | 放水の噴射 | 2.833 | [hose](#src-hose) |
| 2000 | S5 F67　water v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値 | 水の打ち付け | 2.567 | [cascade](#src-cascade) |
| 2017 | S5 F84　v4 scene05/final01/qa/countdown.json beat=f。初推力の2秒前 | 発射準備信号 2 | 0.132 | [beep](#src-beep) |
| 2017 | S5 F84　v4 scene05/final01/qa/countdown.json beat=f。初推力の2秒前 | 高圧の蒸気 | 5.167 | [steam](#src-steam) |
| 2047 | S5 F114　v4 scene05/final01/qa/countdown.json beat=f。初推力の1秒前 | 発射準備信号 1 | 0.132 | [beep](#src-beep) |
| 2077 | S5 F144　ignition v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値 | 点火衝撃 | 0.640 | [thud](#src-thud) |
| 2077 | S5 F144　ignition v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値 | 点火と燃焼 | 3.580 | [crackle](#src-crackle) |
| 2077 | S5 F144　点火・離床・塔通過・煙幕の演出時計 | 点火直後の排気圧 | 7.900 | [launch](#src-launch) |
| 2081 | S5 F148　点火・離床・塔通過・煙幕の演出時計 | 散水の巻き上がり | 7.100 | [hose](#src-hose) |
| 2089 | S5 F156　点火・離床・塔通過・煙幕の演出時計 | 外周エンジンの燃焼 | 7.700 | [jet](#src-jet) |
| 2099 | S5 F166　点火・離床・塔通過・煙幕の演出時計 | 加圧された蒸気 | 6.650 | [steam](#src-steam) |
| 2108 | S5 F175　点火・離床・塔通過・煙幕の演出時計 | 点火からの地響き | 19.100 | [launch](#src-launch) |
| 2111 | S5 F178　点火・離床・塔通過・煙幕の演出時計 | 燃焼の断続音 | 7.410 | [crackle](#src-crackle) |
| 2221 | S5 F288　点火・離床・塔通過・煙幕の演出時計 | 推力確立 | 3.800 | [cascade](#src-cascade) |
| 2221 | S5 F288　点火・離床・塔通過・煙幕の演出時計 | 排気の連続破裂 | 15.333 | [crackle](#src-crackle) |
| 2269 | S5 F336　点火・離床・塔通過・煙幕の演出時計 | レンジゼロの排気圧 | 2.910 | [launch](#src-launch) |
| 2278 | S5 F345　点火・離床・塔通過・煙幕の演出時計 | ホールド解除 | 0.640 | [thud](#src-thud) |
| 2278 | S5 F345　点火・離床・塔通過・煙幕の演出時計 | 離床の轟音 | 13.433 | [cascade](#src-cascade) |
| 2288 | S5 F355　点火・離床・塔通過・煙幕の演出時計 | アンビリカル離脱 | 1.240 | [steam](#src-steam) |
| 2288 | S5 F355　点火・離床・塔通過・煙幕の演出時計 | 噴流の低域 | 13.100 | [launch](#src-launch) |
| 2288 | S5 F355　点火・離床・塔通過・煙幕の演出時計 | 排気の反射 | 13.100 | [crackle](#src-crackle) |
| 2585 | S5 F652　点火・離床・塔通過・煙幕の演出時計 | 煙幕に包まれる噴流 | 3.200 | [cascade](#src-cascade) |
| 2671 | S5 F738　点火・離床・塔通過・煙幕の演出時計 | ヘルメットの吸気へ | 0.610 | [mask](#src-mask) |
| 2681 | S6 F1　master/frames.json・Scene 6 の先頭 | ヘルメットの呼吸 | 14.300 | [mask](#src-mask) |
| 2681 | S6 F1　master/frames.json・Scene 6 の先頭 | 生命維持装置 | 15.833 | [vent](#src-vent) |
| 2774 | S6 F94　impact scene06/native09/contact.json first_frame | 竿が刺さる振動 | 0.420 | [thud](#src-thud) |
| 2892 | S6 F212　radio scene06/biomechanics09/data.json seat.pressure_mm 最初の最大 | 通信のロジャービープ | 0.119 | [beep](#src-beep) |
| 2892 | S6 F212　radio scene06/biomechanics09/data.json seat.pressure_mm 最初の最大 | 通信ノイズ | 0.350 | [radio](#src-radio) |
| 3110 | S7 F70　light v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇 | 操縦席の空調 | 3.267 | [room](#src-room) |
| 3156 | S7 F116　cabin v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇 | 操縦席のスイッチ | 0.170 | [switch](#src-switch) |
| 3156 | S7 F116　cabin v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇 | 計器の応答 | 0.089 | [beep](#src-beep) |
| 3174 | S7 F134　outside master/frames.json 原画の右端6列、RGB平均70超の画素率が機内移行後初めて10%以上 | 船外エンジン | 10.833 | [jet](#src-jet) |
| 3200 | S7 F160　beacon v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇 | 遠ざかる推進音 | 12.467 | [jet](#src-jet) |
| 3208 | S7 F168　window v4 scene07/approach07.py TIMING始点・clockの窓から機体への注視遅れ開始。物理的な窓通過なし | 計器の切替 | 0.140 | [switch](#src-switch) |
| 3225 | S7 F185　follow v4 scene07/approach07.py TIMING始点・clockの窓から機体への注視遅れ開始。物理的な窓通過なし | 火星を望む低い気流 | 12.533 | [vent](#src-vent) |
| 3499 | S7 F459　title v4 scene07/final01/frames state.title[2] 非表示解除 | 題字から暗転へ | 3.400 | [vent](#src-vent) |

## Freesound 原音

v5で確認したCC0高音質プレビュー。使用した録音のみ記載。

| ID | 件数 | 録音 | 投稿者 | 利用条件 |
|---|---:|---|---|---|
| <a id="src-beep"></a>beep | 7 | [Beep Touch.wav](https://freesound.org/people/IndigoRay/sounds/339133/) | IndigoRay | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-cascade"></a>cascade | 4 | [Close Waterfall 5](https://freesound.org/people/Yoyodaman234/sounds/348821/) | Yoyodaman234 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-crackle"></a>crackle | 4 | [hobby rocket blastoff](https://freesound.org/people/reg7783/sounds/730041/) | reg7783 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-crush"></a>crush | 25 | [GRASCrush_Stepping on grass that was burned a while back_KearaP_OWI](https://freesound.org/people/241051/sounds/766324/) | 241051 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-graphite"></a>graphite | 3 | [Pencil - drawing lines](https://freesound.org/people/GeorgeHopkins/sounds/650994/) | GeorgeHopkins | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-grass"></a>grass | 4 | [wind in bushes edited.wav](https://freesound.org/people/mricken1/sounds/380941/) | mricken1 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-gravel"></a>gravel | 56 | [Gravel Footsteps 1](https://freesound.org/people/simonjeffery13/sounds/750797/) | simonjeffery13 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-hose"></a>hose | 2 | [S21-27 Fire hose.wav](https://freesound.org/people/craigsmith/sounds/675571/) | craigsmith | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-jet"></a>jet | 6 | [Jet Engine Start Cart.wav](https://freesound.org/people/C-V/sounds/704945/) | C-V | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-launch"></a>launch | 5 | [Rocket Launch Rumble at Canaveral](https://freesound.org/people/felix.blume/sounds/613855/) | felix.blume | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-mask"></a>mask | 2 | [Masked_Breathing_Loop](https://freesound.org/people/Mediasaur/sounds/788056/) | Mediasaur | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-metal"></a>metal | 5 | [LightRingingClang.mp3](https://freesound.org/people/wilhellboy/sounds/351372/) | wilhellboy | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-radio"></a>radio | 1 | [End radio transmission](https://freesound.org/people/ReadeOnly/sounds/47646/) | ReadeOnly | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-room"></a>room | 3 | [Soft Room Tone](https://freesound.org/people/callmethefoo/sounds/744447/) | callmethefoo | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-ruler"></a>ruler | 2 | [sound of a rule in a desk.wav](https://freesound.org/people/jaeger2801/sounds/559293/) | jaeger2801 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-snort"></a>snort | 2 | [Horse(snort)_3.wav](https://freesound.org/people/o_ciz/sounds/475483/) | o_ciz | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-steam"></a>steam | 3 | [G39-23-Steam Hiss.wav](https://freesound.org/people/craigsmith/sounds/438640/) | craigsmith | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-surf"></a>surf | 2 | [Calm ocean waves](https://freesound.org/people/SamsterBirdies/sounds/578524/) | SamsterBirdies | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-swish"></a>swish | 2 | [swoosh_bamboo_05](https://freesound.org/people/Evan_McLoud/sounds/850168/) | Evan_McLoud | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-switch"></a>switch | 3 | [Flashlight Switch Click](https://freesound.org/people/Ralph0o7/sounds/690300/) | Ralph0o7 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-thud"></a>thud | 55 | [CINDER BLOCK THUD IN GRASS.wav](https://freesound.org/people/djouppi10/sounds/150491/) | djouppi10 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-trumpet"></a>trumpet | 1 | [elephant_trumpeting](https://freesound.org/people/okaywhatever444/sounds/885934/) | okaywhatever444 | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
| <a id="src-vent"></a>vent | 9 | [Wind low frequency gusts vent Saint John 191006.flac](https://freesound.org/people/TRP/sounds/574558/) | TRP | [CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/) |
