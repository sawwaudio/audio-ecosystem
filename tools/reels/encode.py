"""動画の書き出しの設定を1か所にまとめる（2026-12-03 オーナー「動画の質上げる」）。

- V_FINAL：投稿する完成品。x264 preset slow・CRF 16（従来は medium・CRF 18〜22、上限 10M）。上限 16Mbps。
  YouTube・Instagram は受け取った動画をもう一度圧縮するので、元の画質が高いほど劣化が目立たない。
  - 色の情報（BT.709・TV レンジ）を明記する。書かないと、アプリによっては色が薄く・暗く見える。
  - キーフレームは2秒ごと（30fps で g=60）。avc1 タグと faststart を付ける。
- A_FINAL：AAC 320kbps・48kHz（従来は 192kbps）。
- V_INTER：あとでもう一度書き出す中間ファイル。CRF 12 でほぼ劣化なし（世代を重ねても崩れない）。
- UPSCALE：低い解像度で描いた映像を 1080×1920 に広げる時は lanczos（従来は bicubic）。
"""
V_FINAL = ['-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-profile:v', 'high', '-level:v', '4.2', '-pix_fmt', 'yuv420p',
           '-g', '60', '-bf', '2', '-maxrate', '16M', '-bufsize', '32M',
           '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv', '-tag:v', 'avc1', '-movflags', '+faststart']
A_FINAL = ['-c:a', 'aac', '-b:a', '320k', '-ar', '48000']
V_INTER = ['-c:v', 'libx264', '-preset', 'fast', '-crf', '12', '-pix_fmt', 'yuv420p']
UPSCALE = 'lanczos'
