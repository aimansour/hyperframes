import json
import sys
from pathlib import Path
import mlx.core as mx
from mlx_audio.stt import load

device = mx.gpu if mx.metal.is_available() else mx.cpu
mx.set_default_device(device)
print(f"MLX device: {device}", file=sys.stderr, flush=True)
model = load(str(Path("model").resolve()))
result = model.generate(sys.argv[1], language=sys.argv[2], transcript_mode="verbatim", word_timestamps=True)
words = [[w["word"], w["start"], w["end"]] for s in result.segments for w in s["words"]]
Path("words.json").write_text(json.dumps(words))
