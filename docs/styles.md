# スタイル追加ガイド

新しいスタイルを追加するには 3 ステップ。

## 1. クラスを作る

`src/create_music/styles/<name>.py` に、以下のインターフェースを持つクラスを作る。

```python
class MyStyle:
    default_bands = 100  # analyze() に渡すバンド数のデフォルト

    def __init__(self, W, H, fps, args):
        self.W, self.H, self.fps = W, H, fps
        self.bg = ...  # 背景（ndarray, HxWx3 uint8）

    def draw(self, f, v, b, rms):
        """フレーム f の前景を返す。
        v: ndarray(default_bands,)  各バンド強度 0..1
        b: float                    低音強度 0..1
        rms: float                  音量 0..1
        return: (fg: ndarray HxWx3 uint8, glow_gain: float)
        """
        ...
```

## 2. レジストリに登録

`src/create_music/styles/__init__.py` に 1 行追加:

```python
from .mystyle import MyStyle
STYLES["mystyle"] = MyStyle
```

## 3. 使う

```bash
python -m create_music song.wav --style mystyle --title "Hello"
```

## 共通ヘルパ

- `audio.mirror(v, n_out)`: 右半周に低→高、左半周に鏡像で円周に配置
- `audio.circ_smooth(v, sigma)`: 円周方向のガウス平滑化
- `styles.base.polar(cx, cy, radii, rot)`: 極座標から OpenCV 用の整数座標
- `styles.base.make_title_layer(...)`: タイトル文字レイヤー
- `styles.base.radial_gradient(W, H, inner, outer)`: 放射グラデ背景

## 参考：既存スタイル

- `neon.py`: シアン単色のミニマル構成
- `rainbow.py`: マスク → 色相マップ乗算で色を付ける構成
