"""スタイルレジストリ。新しいスタイルはここに登録する"""
from .neon import NeonStyle
from .rainbow import RainbowStyle

STYLES = {
    "neon": NeonStyle,
    "rainbow": RainbowStyle,
}
