# F27 バイザーアップ用ヘルメットの参照画像 v01 の生成プロンプト

Scene 6 の [参照画像 v01](../../s06_step_a/tripo_ref_v01/) と同じく、画像生成AIで1枚ずつ作る。Tripo の image to model に渡すため、無地の灰色背景、単体、全体が見える構図にする。生成した画像は `helmet.png` としてこのフォルダに置く。

## F27 用ヘルメット

添付する画像は次の2枚。

1. [絵コンテ F27](../../../storyboard-v4/part3_frames/frame_27_visor_extreme_closeup.png)：バイザー、縁の金属リング、ボルト、首元の造形。
2. [Scene 5 Cut 01 の描画](../../s05_step_a/r100/cut01_f045.png)：Scene 5 の全身モデルのヘルメットとの整合。

```text
Create one product-style reference image of a single space helmet with its neck ring, for image-to-3D conversion. Plain uniform mid-grey studio background, no text, no border, no person visible. Three-quarter front view at eye level, the whole helmet and neck ring visible and centered with margin, square 1:1.

Match attached image 1 (an extreme close-up of this helmet) for the details: a large oval visor that is fully lowered, opaque mirror-gold with a smooth curved surface; a thick cream-white visor frame with slightly chipped paint and worn edges; a polished bronze metal ring under the visor fastened with evenly spaced cross-head screws; small cream side hinge blocks with one bolt each where the visor pivots. Below, a bronze neck ring sitting on a short section of the cream ribbed suit collar. Keep the overall shell shape and proportions consistent with the helmets in attached image 2, which belong to the same suits.

Solid closed shell, symmetric left to right, no face or head visible through the visor, no flags, no emblems or lettering, no extra lamps or cameras. Even soft studio lighting from the upper left with a single soft highlight on the visor, true material colours, crisp fine detail, photorealistic product render.
```

## 承認前の確認点

- ヘルメット：F27 の縁の構造（白い枠、ボルト留めの金属リング、側面の蝶番）が読めるか。左右対称か。Scene 5 のヘルメットと形が大きく違わないか。
- 注意：Scene 5 のスーツは白、F26・F27 の絵コンテは生成り色。ヘルメットの枠色をどちらに寄せるかは承認時に決める。
