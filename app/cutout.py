"""Remove the background from a picture, offline. The page sends a 320 x 320 RGBA picture and gets back a 320 x 320 mask.
Run by the server as its own short program: python cutout.py <model file>  (picture in on stdin, mask out on stdout)."""
import os, sys
SIZE = 320

def mask(model, rgba):
    import numpy as np, onnxruntime as ort
    o = ort.SessionOptions(); o.intra_op_num_threads = 2      # leave the rest of the processor for OBS
    s = ort.InferenceSession(model, o, providers=["CPUExecutionProvider"])
    x = np.frombuffer(rgba, np.uint8).reshape(SIZE, SIZE, 4)[:, :, :3].astype(np.float32) / 255
    x = ((x - [.485, .456, .406]) / [.229, .224, .225]).transpose(2, 0, 1)[None].astype(np.float32)
    y = s.run(None, {s.get_inputs()[0].name: x})[0][0, 0]
    y = (y - y.min()) / max(1e-6, float(y.max() - y.min()))
    return (y * 255).clip(0, 255).astype(np.uint8).tobytes()

if __name__ == "__main__":
    if os.name == "nt":
        import ctypes; ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    else: os.nice(10)
    data = sys.stdin.buffer.read()
    if len(data) != SIZE * SIZE * 4: sys.exit("wrong picture size")
    sys.stdout.buffer.write(mask(sys.argv[1], data))
