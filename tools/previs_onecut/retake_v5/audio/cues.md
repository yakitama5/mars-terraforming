# Dear Mars v5　効果音の配置と原音

Gは通し、Fは章内の1始まり。各開始サンプルは (G−1)×1600。持続時間、フェード、定位は音響演出。加工方法は [台帳](sfx_cache/sfx_manifest.json) の edit と trim_samples に記録。

|番号|G|音|秒|加工音 → 原音|時刻根拠|
|---:|---:|---|---:|---|---|
|1|1|深宇宙の底鳴り|12.000|`v5_vent_55f895128d` → [vent](#src-vent)|S1 F1　master/frames.json・Scene 1 の先頭|
|2|61|イオン推進の残響|9.433|`v5_jet_59e1ad88c8` → [jet](#src-jet)|S1 F61　flyby v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大|
|3|61|船尾の近接通過|3.167|`v5_jet_9a0071b31b` → [jet](#src-jet)|S1 F61　flyby v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大|
|4|156|船影の後退|6.833|`v5_vent_c242c65602` → [vent](#src-vent)|S1 F156　pan_peak v4 scene01/final01/camera.json 船体初出の次の整数コマ、パン速度最大|
|5|344|星空から降りる気流|16.833|`v5_vent_a4081fee91` → [vent](#src-vent)|S1 F344　bridge scene01/timing01.py START 終端接続開始|
|6|361|上空の風|8.300|`v5_grass_54c1d08694` → [grass](#src-grass)|S2 F1　master/frames.json・Scene 2 の先頭|
|7|610|草原を渡る風|19.767|`v5_grass_bcb3a319b3` → [grass](#src-grass)|S2 F250　field v4 scene02/final02/frames field_block 初回非ゼロ|
|8|849|穂先の擦れ|1.733|`v5_grass_9c2af35883` → [grass](#src-grass)|S2 F489　macro scene02/measure04/trajectory.json 合焦距離最小|
|9|849|迫る地響き|2.167|`v5_launch_c3bd922cb3` → [launch](#src-launch)|S2 F489　macro scene02/measure04/trajectory.json 合焦距離最小|
|10|901|穂を踏み潰す|0.750|`v5_crush_d84e3c6073` → [crush](#src-crush)|S2 F541　strike scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|11|901|前脚の衝撃|0.700|`v5_thud_ad2f0c64f6` → [thud](#src-thud)|S2 F541　strike scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|12|906|マンモスの足音 hind.L|0.360|`v5_thud_d15708b3aa` → [thud](#src-thud)|S2 F546　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|13|912|マンモスの足音 fore.L|0.360|`v5_thud_4ebb061673` → [thud](#src-thud)|S2 F552　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|14|912|足元の砂塵 fore.L|0.340|`v5_crush_c6adb76ea1` → [crush](#src-crush)|S2 F552　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|15|914|腹の下を抜ける風|1.467|`v5_vent_d345f9adff` → [vent](#src-vent)|S2 F554　under v4 scene02/shot_path.py PATH 接地と追走の間の仰角最大|
|16|914|近い鼻息|0.760|`v5_snort_73eaacc8a5` → [snort](#src-snort)|S2 F554　under v4 scene02/shot_path.py PATH 接地と追走の間の仰角最大|
|17|917|マンモスの足音 hind.R|0.360|`v5_thud_ef40af94f5` → [thud](#src-thud)|S2 F557　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|18|920|走者の接地 C|0.230|`v5_gravel_a613e3b0b6` → [gravel](#src-gravel)|S2 F560　v4 scene02/final02/qa/continuity.json controls.C.contacts F560.5 → timing.output|
|19|923|マンモスの足音 fore.R|0.360|`v5_thud_f3b98aebd1` → [thud](#src-thud)|S2 F563　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|20|923|足元の砂塵 fore.R|0.340|`v5_crush_11ebc75828` → [crush](#src-crush)|S2 F563　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|21|923|走者の接地 A|0.230|`v5_gravel_7f69fa0457` → [gravel](#src-gravel)|S2 F563　v4 scene02/final02/qa/continuity.json controls.A.contacts F563.0 → timing.output|
|22|924|走者の接地 B|0.230|`v5_gravel_13e514aabe` → [gravel](#src-gravel)|S2 F564　v4 scene02/final02/qa/continuity.json controls.B.contacts F564.0 → timing.output|
|23|928|マンモスの足音 hind.L|0.360|`v5_thud_869416946a` → [thud](#src-thud)|S2 F568　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|24|932|走者の接地 C|0.230|`v5_gravel_81c930b81d` → [gravel](#src-gravel)|S2 F572　v4 scene02/final02/qa/continuity.json controls.C.contacts F573.0 → timing.output|
|25|933|マンモスの足音 fore.L|0.360|`v5_thud_95e4113e3a` → [thud](#src-thud)|S2 F573　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|26|933|足元の砂塵 fore.L|0.340|`v5_crush_d57c218814` → [crush](#src-crush)|S2 F573　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|27|933|走者の接地 A|0.230|`v5_gravel_d0464d2ce4` → [gravel](#src-gravel)|S2 F573　v4 scene02/final02/qa/continuity.json controls.A.contacts F574.5 → timing.output|
|28|933|走者の接地 B|0.230|`v5_gravel_612419d08f` → [gravel](#src-gravel)|S2 F573　v4 scene02/final02/qa/continuity.json controls.B.contacts F574.5 → timing.output|
|29|937|マンモスの足音 hind.R|0.360|`v5_thud_471af02ec7` → [thud](#src-thud)|S2 F577　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|30|940|走者の接地 C|0.230|`v5_gravel_6a2613bda1` → [gravel](#src-gravel)|S2 F580　v4 scene02/final02/qa/continuity.json controls.C.contacts F583.0 → timing.output|
|31|942|マンモスの足音 fore.R|0.360|`v5_thud_3e9076a591` → [thud](#src-thud)|S2 F582　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|32|942|足元の砂塵 fore.R|0.340|`v5_crush_edbc135d9b` → [crush](#src-crush)|S2 F582　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|33|942|走者の接地 A|0.230|`v5_gravel_37edacc957` → [gravel](#src-gravel)|S2 F582　v4 scene02/final02/qa/continuity.json controls.A.contacts F585.0 → timing.output|
|34|942|走者の接地 B|0.230|`v5_gravel_ad656c3cdf` → [gravel](#src-gravel)|S2 F582　v4 scene02/final02/qa/continuity.json controls.B.contacts F585.25 → timing.output|
|35|945|マンモスの足音 hind.L|0.360|`v5_thud_10bdd30fbf` → [thud](#src-thud)|S2 F585　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|36|949|走者の接地 C|0.230|`v5_gravel_5851d6c658` → [gravel](#src-gravel)|S2 F589　v4 scene02/final02/qa/continuity.json controls.C.contacts F594.0 → timing.output|
|37|950|マンモスの足音 fore.L|0.360|`v5_thud_c04c1d97e4` → [thud](#src-thud)|S2 F590　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|38|950|足元の砂塵 fore.L|0.340|`v5_crush_50fd3cc67a` → [crush](#src-crush)|S2 F590　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|39|950|走者の接地 B|0.230|`v5_gravel_5743f46920` → [gravel](#src-gravel)|S2 F590　v4 scene02/final02/qa/continuity.json controls.B.contacts F596.0 → timing.output|
|40|952|走者の接地 A|0.230|`v5_gravel_ea80750ba4` → [gravel](#src-gravel)|S2 F592　v4 scene02/final02/qa/continuity.json controls.A.contacts F598.0 → timing.output|
|41|954|マンモスの足音 hind.R|0.360|`v5_thud_cf2393f677` → [thud](#src-thud)|S2 F594　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|42|956|走者の接地 C|0.230|`v5_gravel_ef03b0a693` → [gravel](#src-gravel)|S2 F596　v4 scene02/final02/qa/continuity.json controls.C.contacts F604.0 → timing.output|
|43|958|マンモスの咆哮|2.940|`v5_trumpet_a4fcd5cb37` → [trumpet](#src-trumpet)|S2 F598　chase scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|44|958|咆哮の鼻鳴り|0.950|`v5_snort_74d22cc865` → [snort](#src-snort)|S2 F598　chase scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|45|959|マンモスの足音 fore.R|0.360|`v5_thud_94285ec7a5` → [thud](#src-thud)|S2 F599　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|46|959|足元の砂塵 fore.R|0.340|`v5_crush_39ff2b6ec8` → [crush](#src-crush)|S2 F599　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|47|959|走者の接地 B|0.230|`v5_gravel_3abc7c31c1` → [gravel](#src-gravel)|S2 F599　v4 scene02/final02/qa/continuity.json controls.B.contacts F608.0 → timing.output|
|48|960|走者の接地 A|0.230|`v5_gravel_4ac5a3e08e` → [gravel](#src-gravel)|S2 F600　v4 scene02/final02/qa/continuity.json controls.A.contacts F608.5 → timing.output|
|49|962|マンモスの足音 hind.L|0.360|`v5_thud_d15708b3aa` → [thud](#src-thud)|S2 F602　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|50|965|走者の接地 C|0.230|`v5_gravel_0dd51eca8e` → [gravel](#src-gravel)|S2 F605　v4 scene02/final02/qa/continuity.json controls.C.contacts F616.0 → timing.output|
|51|967|マンモスの足音 fore.L|0.360|`v5_thud_4ebb061673` → [thud](#src-thud)|S2 F607　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|52|967|足元の砂塵 fore.L|0.340|`v5_crush_c6adb76ea1` → [crush](#src-crush)|S2 F607　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|53|967|走者の接地 B|0.230|`v5_gravel_f3aa100304` → [gravel](#src-gravel)|S2 F607　v4 scene02/final02/qa/continuity.json controls.B.contacts F618.5 → timing.output|
|54|968|走者の接地 A|0.230|`v5_gravel_7df497dbae` → [gravel](#src-gravel)|S2 F608　v4 scene02/final02/qa/continuity.json controls.A.contacts F619.5 → timing.output|
|55|971|マンモスの足音 hind.R|0.360|`v5_thud_ef40af94f5` → [thud](#src-thud)|S2 F611　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|56|974|走者の接地 C|0.230|`v5_gravel_021bed2bc7` → [gravel](#src-gravel)|S2 F614　v4 scene02/final02/qa/continuity.json controls.C.contacts F626.5 → timing.output|
|57|976|マンモスの足音 fore.R|0.360|`v5_thud_f3b98aebd1` → [thud](#src-thud)|S2 F616　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|58|976|足元の砂塵 fore.R|0.340|`v5_crush_11ebc75828` → [crush](#src-crush)|S2 F616　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|59|976|走者の接地 B|0.230|`v5_gravel_3b217dac83` → [gravel](#src-gravel)|S2 F616　v4 scene02/final02/qa/continuity.json controls.B.contacts F629.5 → timing.output|
|60|977|走者の接地 A|0.230|`v5_gravel_a613e3b0b6` → [gravel](#src-gravel)|S2 F617　v4 scene02/final02/qa/continuity.json controls.A.contacts F630.5 → timing.output|
|61|979|マンモスの足音 hind.L|0.360|`v5_thud_869416946a` → [thud](#src-thud)|S2 F619　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|62|982|走者の接地 C|0.230|`v5_gravel_77434fc93b` → [gravel](#src-gravel)|S2 F622　v4 scene02/final02/qa/continuity.json controls.C.contacts F637.0 → timing.output|
|63|984|マンモスの足音 fore.L|0.360|`v5_thud_95e4113e3a` → [thud](#src-thud)|S2 F624　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|64|984|足元の砂塵 fore.L|0.340|`v5_crush_d57c218814` → [crush](#src-crush)|S2 F624　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|65|984|走者の接地 B|0.230|`v5_gravel_66cc882613` → [gravel](#src-gravel)|S2 F624　v4 scene02/final02/qa/continuity.json controls.B.contacts F640.0 → timing.output|
|66|986|走者の接地 A|0.230|`v5_gravel_81c930b81d` → [gravel](#src-gravel)|S2 F626　v4 scene02/final02/qa/continuity.json controls.A.contacts F643.0 → timing.output|
|67|988|マンモスの足音 hind.R|0.360|`v5_thud_471af02ec7` → [thud](#src-thud)|S2 F628　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|68|990|走者の接地 C|0.230|`v5_gravel_ced90063d1` → [gravel](#src-gravel)|S2 F630　v4 scene02/final02/qa/continuity.json controls.C.contacts F647.5 → timing.output|
|69|992|マンモスの足音 fore.R|0.360|`v5_thud_3e9076a591` → [thud](#src-thud)|S2 F632　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|70|992|足元の砂塵 fore.R|0.340|`v5_crush_edbc135d9b` → [crush](#src-crush)|S2 F632　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|71|994|走者の接地 A|0.230|`v5_gravel_6a2613bda1` → [gravel](#src-gravel)|S2 F634　v4 scene02/final02/qa/continuity.json controls.A.contacts F653.5 → timing.output|
|72|994|走者の接地 B|0.230|`v5_gravel_c48bc3ef56` → [gravel](#src-gravel)|S2 F634　v4 scene02/final02/qa/continuity.json controls.B.contacts F652.5 → timing.output|
|73|996|マンモスの足音 hind.L|0.360|`v5_thud_10bdd30fbf` → [thud](#src-thud)|S2 F636　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|74|999|走者の接地 C|0.230|`v5_gravel_ff7552f24c` → [gravel](#src-gravel)|S2 F639　v4 scene02/final02/qa/continuity.json controls.C.contacts F659.5 → timing.output|
|75|1001|マンモスの足音 fore.L|0.360|`v5_thud_c04c1d97e4` → [thud](#src-thud)|S2 F641　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|76|1001|足元の砂塵 fore.L|0.340|`v5_crush_50fd3cc67a` → [crush](#src-crush)|S2 F641　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|77|1002|走者の接地 B|0.230|`v5_gravel_fd3ae5c51c` → [gravel](#src-gravel)|S2 F642　v4 scene02/final02/qa/continuity.json controls.B.contacts F663.0 → timing.output|
|78|1003|走者の接地 A|0.230|`v5_gravel_5851d6c658` → [gravel](#src-gravel)|S2 F643　v4 scene02/final02/qa/continuity.json controls.A.contacts F665.0 → timing.output|
|79|1005|マンモスの足音 hind.R|0.360|`v5_thud_cf2393f677` → [thud](#src-thud)|S2 F645　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|80|1007|走者の接地 C|0.230|`v5_gravel_11e302eccc` → [gravel](#src-gravel)|S2 F647　v4 scene02/final02/qa/continuity.json controls.C.contacts F670.0 → timing.output|
|81|1009|マンモスの足音 fore.R|0.360|`v5_thud_94285ec7a5` → [thud](#src-thud)|S2 F649　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|82|1009|足元の砂塵 fore.R|0.340|`v5_crush_39ff2b6ec8` → [crush](#src-crush)|S2 F649　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|83|1010|走者の接地 B|0.230|`v5_gravel_57388ebd0d` → [gravel](#src-gravel)|S2 F650　v4 scene02/final02/qa/continuity.json controls.B.contacts F674.0 → timing.output|
|84|1011|走者の接地 A|0.230|`v5_gravel_ef03b0a693` → [gravel](#src-gravel)|S2 F651　v4 scene02/final02/qa/continuity.json controls.A.contacts F675.5 → timing.output|
|85|1013|マンモスの足音 hind.L|0.360|`v5_thud_d15708b3aa` → [thud](#src-thud)|S2 F653　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|86|1015|走者の接地 C|0.230|`v5_gravel_2be7120476` → [gravel](#src-gravel)|S2 F655　v4 scene02/final02/qa/continuity.json controls.C.contacts F680.5 → timing.output|
|87|1018|マンモスの足音 fore.L|0.360|`v5_thud_4ebb061673` → [thud](#src-thud)|S2 F658　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|88|1018|足元の砂塵 fore.L|0.340|`v5_crush_c6adb76ea1` → [crush](#src-crush)|S2 F658　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|89|1018|走者の接地 B|0.230|`v5_gravel_198591a467` → [gravel](#src-gravel)|S2 F658　v4 scene02/final02/qa/continuity.json controls.B.contacts F684.5 → timing.output|
|90|1021|走者の接地 A|0.230|`v5_gravel_0dd51eca8e` → [gravel](#src-gravel)|S2 F661　v4 scene02/final02/qa/continuity.json controls.A.contacts F688.0 → timing.output|
|91|1022|マンモスの足音 hind.R|0.360|`v5_thud_ef40af94f5` → [thud](#src-thud)|S2 F662　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|92|1023|走者の接地 C|0.230|`v5_gravel_13e514aabe` → [gravel](#src-gravel)|S2 F663　v4 scene02/final02/qa/continuity.json controls.C.contacts F691.0 → timing.output|
|93|1026|マンモスの足音 fore.R|0.360|`v5_thud_f3b98aebd1` → [thud](#src-thud)|S2 F666　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|94|1026|足元の砂塵 fore.R|0.340|`v5_crush_11ebc75828` → [crush](#src-crush)|S2 F666　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|95|1028|走者の接地 B|0.230|`v5_gravel_7f69fa0457` → [gravel](#src-gravel)|S2 F668　v4 scene02/final02/qa/continuity.json controls.B.contacts F697.0 → timing.output|
|96|1030|マンモスの足音 hind.L|0.360|`v5_thud_869416946a` → [thud](#src-thud)|S2 F670　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|97|1030|走者の接地 A|0.230|`v5_gravel_021bed2bc7` → [gravel](#src-gravel)|S2 F670　v4 scene02/final02/qa/continuity.json controls.A.contacts F699.0 → timing.output|
|98|1033|走者の接地 C|0.230|`v5_gravel_612419d08f` → [gravel](#src-gravel)|S2 F673　v4 scene02/final02/qa/continuity.json controls.C.contacts F703.0 → timing.output|
|99|1035|マンモスの足音 fore.L|0.360|`v5_thud_95e4113e3a` → [thud](#src-thud)|S2 F675　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|100|1035|足元の砂塵 fore.L|0.340|`v5_crush_d57c218814` → [crush](#src-crush)|S2 F675　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|101|1036|走者の接地 B|0.230|`v5_gravel_d0464d2ce4` → [gravel](#src-gravel)|S2 F676　v4 scene02/final02/qa/continuity.json controls.B.contacts F707.5 → timing.output|
|102|1038|走者の接地 A|0.230|`v5_gravel_77434fc93b` → [gravel](#src-gravel)|S2 F678　v4 scene02/final02/qa/continuity.json controls.A.contacts F710.0 → timing.output|
|103|1038|槍の振り抜き|0.270|`v5_swish_5844e8add3` → [swish](#src-swish)|S2 F678　swing scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|104|1039|マンモスの足音 hind.R|0.360|`v5_thud_471af02ec7` → [thud](#src-thud)|S2 F679　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|105|1041|走者の接地 C|0.230|`v5_gravel_ad656c3cdf` → [gravel](#src-gravel)|S2 F681　v4 scene02/final02/qa/continuity.json controls.C.contacts F713.0 → timing.output|
|106|1045|マンモスの足音 fore.R|0.360|`v5_thud_3e9076a591` → [thud](#src-thud)|S2 F685　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|107|1045|足元の砂塵 fore.R|0.340|`v5_crush_edbc135d9b` → [crush](#src-crush)|S2 F685　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|108|1047|走者の接地 B|0.230|`v5_gravel_37edacc957` → [gravel](#src-gravel)|S2 F687　v4 scene02/final02/qa/continuity.json controls.B.contacts F718.5 → timing.output|
|109|1048|走者の接地 A|0.230|`v5_gravel_ced90063d1` → [gravel](#src-gravel)|S2 F688　v4 scene02/final02/qa/continuity.json controls.A.contacts F720.5 → timing.output|
|110|1048|槍の風切り|0.180|`v5_swish_769b9c944c` → [swish](#src-swish)|S2 F688　release scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|111|1048|飛翔の尾|1.300|`v5_grass_793a268fcd` → [grass](#src-grass)|S2 F688　release scene02/timing.py STRIKE・RELEASE・SWING・TPSをoutputで再配置|
|112|1050|マンモスの足音 hind.L|0.360|`v5_thud_10bdd30fbf` → [thud](#src-thud)|S2 F690　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|113|1052|走者の接地 C|0.230|`v5_gravel_5743f46920` → [gravel](#src-gravel)|S2 F692　v4 scene02/final02/qa/continuity.json controls.C.contacts F724.0 → timing.output|
|114|1056|マンモスの足音 fore.L|0.360|`v5_thud_c04c1d97e4` → [thud](#src-thud)|S2 F696　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|115|1056|足元の砂塵 fore.L|0.340|`v5_crush_50fd3cc67a` → [crush](#src-crush)|S2 F696　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|116|1057|走者の接地 B|0.230|`v5_gravel_ea80750ba4` → [gravel](#src-gravel)|S2 F697　v4 scene02/final02/qa/continuity.json controls.B.contacts F729.0 → timing.output|
|117|1061|マンモスの足音 hind.R|0.360|`v5_thud_cf2393f677` → [thud](#src-thud)|S2 F701　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|118|1061|走者の接地 A|0.230|`v5_gravel_ff7552f24c` → [gravel](#src-gravel)|S2 F701　v4 scene02/final02/qa/continuity.json controls.A.contacts F733.5 → timing.output|
|119|1062|走者の接地 C|0.230|`v5_gravel_3abc7c31c1` → [gravel](#src-gravel)|S2 F702　v4 scene02/final02/qa/continuity.json controls.C.contacts F734.25 → timing.output|
|120|1067|マンモスの足音 fore.R|0.360|`v5_thud_94285ec7a5` → [thud](#src-thud)|S2 F707　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|121|1067|足元の砂塵 fore.R|0.340|`v5_crush_39ff2b6ec8` → [crush](#src-crush)|S2 F707　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|122|1069|走者の接地 B|0.230|`v5_gravel_4ac5a3e08e` → [gravel](#src-gravel)|S2 F709　v4 scene02/final02/qa/continuity.json controls.B.contacts F741.5 → timing.output|
|123|1072|マンモスの足音 hind.L|0.360|`v5_thud_d15708b3aa` → [thud](#src-thud)|S2 F712　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|124|1072|走者の接地 A|0.230|`v5_gravel_11e302eccc` → [gravel](#src-gravel)|S2 F712　v4 scene02/final02/qa/continuity.json controls.A.contacts F744.0 → timing.output|
|125|1074|走者の接地 C|0.230|`v5_gravel_f3aa100304` → [gravel](#src-gravel)|S2 F714　v4 scene02/final02/qa/continuity.json controls.C.contacts F746.5 → timing.output|
|126|1078|マンモスの足音 fore.L|0.360|`v5_thud_4ebb061673` → [thud](#src-thud)|S2 F718　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|127|1078|足元の砂塵 fore.L|0.340|`v5_crush_c6adb76ea1` → [crush](#src-crush)|S2 F718　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|128|1080|走者の接地 B|0.230|`v5_gravel_7df497dbae` → [gravel](#src-gravel)|S2 F720　v4 scene02/final02/qa/continuity.json controls.B.contacts F752.0 → timing.output|
|129|1083|マンモスの足音 hind.R|0.360|`v5_thud_ef40af94f5` → [thud](#src-thud)|S2 F723　v4 scene02/donor.py STRIKEと四肢のSTARTS・PERIOD → timing.output|
|130|1083|走者の接地 A|0.230|`v5_gravel_2be7120476` → [gravel](#src-gravel)|S2 F723　v4 scene02/final02/qa/continuity.json controls.A.contacts F755.0 → timing.output|
|131|1087|槍先と土|0.450|`v5_gravel_d6dd8e0a2b` → [gravel](#src-gravel)|S3 F3　land v4 scene03/final01/qa/cast.json 初接地上限から旧章尺を引き四捨五入|
|132|1087|槍の着地|0.240|`v5_thud_031311e661` → [thud](#src-thud)|S3 F3　land v4 scene03/final01/qa/cast.json 初接地上限から旧章尺を引き四捨五入|
|133|1117|薄暮に鎮まる風|4.300|`v5_vent_21f0f4d43f` → [vent](#src-vent)|S3 F33　dusk v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効|
|134|1203|夜の凪|6.067|`v5_room_33016376a9` → [room](#src-room)|S3 F119　calm v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効|
|135|1246|夜の寄せ波|10.967|`v5_surf_d0135f3e19` → [surf](#src-surf)|S3 F162　sea v4 scene03/final01/frames sky.night初回正値、ground初回無効、sea初回有効|
|136|1385|窓の向こうの波|14.100|`v5_surf_d8fbfd3578` → [surf](#src-surf)|S4 F1　master/frames.json・Scene 4 の先頭|
|137|1385|工房の室音|16.567|`v5_room_7f7ac0c573` → [room](#src-room)|S4 F1　master/frames.json・Scene 4 の先頭|
|138|1575|定規の滑り|0.933|`v5_graphite_aa8fad5ab1` → [graphite](#src-graphite)|S4 F191　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output|
|139|1603|定規の止まり|0.360|`v5_ruler_282fb65d86` → [ruler](#src-ruler)|S4 F219　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output|
|140|1654|鉛筆の一筆|1.267|`v5_graphite_3407292392` → [graphite](#src-graphite)|S4 F270　draw v3/drafting.py stroke の始点 → scene04/timing04.py output|
|141|1654|芯の接触|0.120|`v5_switch_de265e12a0` → [switch](#src-switch)|S4 F270　draw v3/drafting.py stroke の始点 → scene04/timing04.py output|
|142|1716|定規の滑り|1.633|`v5_graphite_f2d7c834be` → [graphite](#src-graphite)|S4 F332　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output|
|143|1765|定規の止まり|0.360|`v5_ruler_d2f7249489` → [ruler](#src-ruler)|S4 F381　v3/drafting.py ruler 位置曲線の始終点 → scene04/timing04.py output|
|144|1808|骨組みの出現|1.200|`v5_metal_b1b1c15695` → [metal](#src-metal)|S4 F424　wire scene04/timing04.py WIRE・LIFT・BUILT|
|145|1817|立ち上がる機体|2.167|`v5_jet_5a9bfcb383` → [jet](#src-jet)|S4 F433　lift scene04/timing04.py WIRE・LIFT・BUILT|
|146|1882|起立の固定|1.260|`v5_metal_e346c4055e` → [metal](#src-metal)|S4 F498　built scene04/timing04.py WIRE・LIFT・BUILT|
|147|1882|遠い射場の機械音|3.933|`v5_vent_eb5a586d98` → [vent](#src-vent)|S4 F498　built scene04/timing04.py WIRE・LIFT・BUILT|
|148|1927|発射準備信号 5|0.132|`v5_beep_05ce50066d` → [beep](#src-beep)|S4 F543　v4 scene05/final01/qa/countdown.json beat=f。初推力の5秒前|
|149|1927|外板と塔腕の作動|0.740|`v5_metal_8fad04628c` → [metal](#src-metal)|S4 F543　v4 scene05/final01/qa/countdown.json beat=f。初推力の5秒前|
|150|1957|発射準備信号 4|0.132|`v5_beep_05ce50066d` → [beep](#src-beep)|S5 F24　v4 scene05/final01/qa/countdown.json beat=f。初推力の4秒前|
|151|1957|外板と塔腕の作動|0.740|`v5_metal_dc1a8e3382` → [metal](#src-metal)|S5 F24　v4 scene05/final01/qa/countdown.json beat=f。初推力の4秒前|
|152|1987|発射準備信号 3|0.132|`v5_beep_05ce50066d` → [beep](#src-beep)|S5 F54　v4 scene05/final01/qa/countdown.json beat=f。初推力の3秒前|
|153|1987|外板と塔腕の作動|0.740|`v5_metal_4a31dbe123` → [metal](#src-metal)|S5 F54　v4 scene05/final01/qa/countdown.json beat=f。初推力の3秒前|
|154|2000|放水の噴射|2.833|`v5_hose_e43ade244e` → [hose](#src-hose)|S5 F67　water v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|155|2000|水の打ち付け|2.567|`v5_cascade_c4624f6690` → [cascade](#src-cascade)|S5 F67　water v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|156|2017|発射準備信号 2|0.132|`v5_beep_05ce50066d` → [beep](#src-beep)|S5 F84　v4 scene05/final01/qa/countdown.json beat=f。初推力の2秒前|
|157|2017|高圧の蒸気|5.167|`v5_steam_2717ee7b32` → [steam](#src-steam)|S5 F84　v4 scene05/final01/qa/countdown.json beat=f。初推力の2秒前|
|158|2047|発射準備信号 1|0.132|`v5_beep_05ce50066d` → [beep](#src-beep)|S5 F114　v4 scene05/final01/qa/countdown.json beat=f。初推力の1秒前|
|159|2077|点火衝撃|0.640|`v5_thud_2bb50e879c` → [thud](#src-thud)|S5 F144　ignition v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|160|2077|点火と燃焼|3.580|`v5_crackle_21c25e0e54` → [crackle](#src-crackle)|S5 F144　ignition v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|161|2077|ロケットの重低音|4.000|`v5_launch_ad9fd892f0` → [launch](#src-launch)|S5 F144　ignition v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|162|2085|離床の轟音|3.733|`v5_jet_53b046f4e2` → [jet](#src-jet)|S5 F152　liftoff v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|163|2172|煙幕に包まれる噴流|0.833|`v5_cascade_8907dde07b` → [cascade](#src-cascade)|S5 F239　smoke v4 scene05/final01/frames vfx.pressure・thrust・height・front.mass 各初回正値|
|164|2197|ヘルメットの呼吸|14.300|`v5_mask_251419ce74` → [mask](#src-mask)|S6 F1　master/frames.json・Scene 6 の先頭|
|165|2197|生命維持装置|15.833|`v5_vent_53278ceccf` → [vent](#src-vent)|S6 F1　master/frames.json・Scene 6 の先頭|
|166|2290|竿が刺さる振動|0.420|`v5_thud_181462d80c` → [thud](#src-thud)|S6 F94　impact scene06/native09/contact.json first_frame|
|167|2408|通信のロジャービープ|0.119|`v5_beep_315b616a9e` → [beep](#src-beep)|S6 F212　radio scene06/biomechanics09/data.json seat.pressure_mm 最初の最大|
|168|2408|通信ノイズ|0.350|`v5_radio_4c4dab3b06` → [radio](#src-radio)|S6 F212　radio scene06/biomechanics09/data.json seat.pressure_mm 最初の最大|
|169|2626|操縦席の空調|3.267|`v5_room_16aa8d95cd` → [room](#src-room)|S7 F70　light v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇|
|170|2672|操縦席のスイッチ|0.170|`v5_switch_62ccb8a234` → [switch](#src-switch)|S7 F116　cabin v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇|
|171|2672|計器の応答|0.089|`v5_beep_d2487e7400` → [beep](#src-beep)|S7 F116　cabin v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇|
|172|2690|船外エンジン|10.833|`v5_jet_16f2dab6d7` → [jet](#src-jet)|S7 F134　outside master/frames.json 原画の右端6列、RGB平均70超の画素率が機内移行後初めて10%以上|
|173|2716|遠ざかる推進音|12.467|`v5_jet_5f00e30eb9` → [jet](#src-jet)|S7 F160　beacon v4 scene07/final01/qa/actual.json weight初回正値・初回1・船外でのstrobe_aft上昇|
|174|2724|計器の切替|0.140|`v5_switch_03152f3255` → [switch](#src-switch)|S7 F168　window v4 scene07/approach07.py TIMING始点・clockの窓から機体への注視遅れ開始。物理的な窓通過なし|
|175|2741|火星を望む低い気流|12.533|`v5_vent_832f029862` → [vent](#src-vent)|S7 F185　follow v4 scene07/approach07.py TIMING始点・clockの窓から機体への注視遅れ開始。物理的な窓通過なし|
|176|3015|題字から暗転へ|3.400|`v5_vent_77edc52b27` → [vent](#src-vent)|S7 F459　title v4 scene07/final01/frames state.title[2] 非表示解除|

## 原音

使用回数0は調達済みの比較候補。全てFreesoundの高音質プレビューから取得。

|素材|回数|作品|投稿者|ライセンス|
|---|---:|---|---|---|
|<a id="src-grass"></a>grass|4|[wind in bushes edited.wav](https://freesound.org/people/mricken1/sounds/380941/)|mricken1|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-trumpet"></a>trumpet|1|[elephant_trumpeting](https://freesound.org/people/okaywhatever444/sounds/885934/)|okaywhatever444|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-snort"></a>snort|2|[Horse(snort)_3.wav](https://freesound.org/people/o_ciz/sounds/475483/)|o_ciz|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-shore"></a>shore|0|[Gentle Ocean Waves Loop](https://freesound.org/people/kkenny101/sounds/852826/)|kkenny101|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-graphite"></a>graphite|3|[Pencil - drawing lines](https://freesound.org/people/GeorgeHopkins/sounds/650994/)|GeorgeHopkins|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-breath"></a>breath|0|[A fumigator breathing wearing a mask, exhales and inhales, with village atmosphere, rooster at times](https://freesound.org/people/felix.blume/sounds/638876/)|felix.blume|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-gravel"></a>gravel|55|[Gravel Footsteps 1](https://freesound.org/people/simonjeffery13/sounds/750797/)|simonjeffery13|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-steam"></a>steam|1|[G39-23-Steam Hiss.wav](https://freesound.org/people/craigsmith/sounds/438640/)|craigsmith|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-launch"></a>launch|2|[Rocket Launch Rumble at Canaveral](https://freesound.org/people/felix.blume/sounds/613855/)|felix.blume|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-swish"></a>swish|2|[swoosh_bamboo_05](https://freesound.org/people/Evan_McLoud/sounds/850168/)|Evan_McLoud|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-ruler"></a>ruler|2|[sound of a rule in a desk.wav](https://freesound.org/people/jaeger2801/sounds/559293/)|jaeger2801|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-beep"></a>beep|7|[Beep Touch.wav](https://freesound.org/people/IndigoRay/sounds/339133/)|IndigoRay|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-thud"></a>thud|43|[CINDER BLOCK THUD IN GRASS.wav](https://freesound.org/people/djouppi10/sounds/150491/)|djouppi10|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-metal"></a>metal|5|[LightRingingClang.mp3](https://freesound.org/people/wilhellboy/sounds/351372/)|wilhellboy|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-crush"></a>crush|20|[GRASCrush_Stepping on grass that was burned a while back_KearaP_OWI](https://freesound.org/people/241051/sounds/766324/)|241051|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-radio"></a>radio|1|[End radio transmission](https://freesound.org/people/ReadeOnly/sounds/47646/)|ReadeOnly|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-jet"></a>jet|6|[Jet Engine Start Cart.wav](https://freesound.org/people/C-V/sounds/704945/)|C-V|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-room"></a>room|3|[Soft Room Tone](https://freesound.org/people/callmethefoo/sounds/744447/)|callmethefoo|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-vent"></a>vent|9|[Wind low frequency gusts vent Saint John 191006.flac](https://freesound.org/people/TRP/sounds/574558/)|TRP|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-switch"></a>switch|3|[Flashlight Switch Click](https://freesound.org/people/Ralph0o7/sounds/690300/)|Ralph0o7|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-mask"></a>mask|1|[Masked_Breathing_Loop](https://freesound.org/people/Mediasaur/sounds/788056/)|Mediasaur|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-surf"></a>surf|2|[Calm ocean waves](https://freesound.org/people/SamsterBirdies/sounds/578524/)|SamsterBirdies|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-crackle"></a>crackle|1|[hobby rocket blastoff](https://freesound.org/people/reg7783/sounds/730041/)|reg7783|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-hose"></a>hose|1|[S21-27 Fire hose.wav](https://freesound.org/people/craigsmith/sounds/675571/)|craigsmith|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
|<a id="src-cascade"></a>cascade|2|[Close Waterfall 5](https://freesound.org/people/Yoyodaman234/sounds/348821/)|Yoyodaman234|[CC0 1.0](http://creativecommons.org/publicdomain/zero/1.0/)|
