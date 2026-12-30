"""
Joins rendered 3D frames, the text layer and the soundtrack into H.264 files.

    python assemble.py --frames FRAMES --text TEXT/en --lang en --out out            # full film + five series cuts
    python assemble.py ... --only film
"""
import argparse, os, re, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
N = dict(s01=96, s02=96, s03=96, s04=120, s05=72, s06=144, s07=72, s08=72, s09=120, s10=72, s11=96, s12=144, s13=144, s14=84)
CUTS = {"film": list(N), "series1_edge-ai": ["s03", "s04", "s05", "s14"], "series2_connectivity": ["s06", "s07", "s08", "s14"], "series3_cabinet": ["s09", "s10", "s11", "s14"],
        "series4_expansion": ["s12", "s14"], "series5_remote-management": ["s13", "s14"]}
VF = ("[0:v]scale=1920:1080:flags=lanczos,unsharp=5:5:0.55:5:5:0,format=gbrp[a];[1:v]format=gbrap[t];[a][t]overlay=format=gbrp,noise=alls=2:allf=t,"
      "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709[v]")

def loudness(wav, target=-16.0, tp=-1.5):
    """Constant gain to the target loudness, limited to the true-peak ceiling."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", "ebur128=framelog=quiet", "-f", "null", "-"], capture_output=True, text=True).stderr
    return f"volume={target - float(re.findall(r'I:\s+(-?[\d.]+) LUFS', r)[-1]):.2f}dB,alimiter=limit={10 ** (tp / 20):.4f}:level=false:attack=3:release=60"

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--frames", required=True); ap.add_argument("--text", required=True); ap.add_argument("--lang", default="en"); ap.add_argument("--out", required=True)
    ap.add_argument("--only", default=""); ap.add_argument("--crf", default="18"); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    for name, shots in CUTS.items():
        if a.only and name not in a.only.split(","): continue
        with tempfile.TemporaryDirectory() as d:
            i = 0
            for s in shots:
                for f in range(N[s]):
                    src = [os.path.abspath(os.path.join(a.frames, s, f"f_{f:04d}.png")), os.path.abspath(os.path.join(a.text, s, f"t_{f:04d}.png"))]
                    for q, p in zip("ft", src):
                        if not os.path.exists(p): sys.exit(f"missing {p}")
                        os.symlink(p, os.path.join(d, f"{q}{i:05d}.png"))
                    i += 1
            wav = os.path.join(d, "m.wav"); subprocess.run([sys.executable, os.path.join(HERE, "music.py"), wav, *shots], check=True, stdout=subprocess.DEVNULL)
            out = os.path.join(a.out, f"ARK-1252_{name}_{a.lang}.mp4")
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", "24", "-i", f"{d}/f%05d.png", "-framerate", "24", "-i", f"{d}/t%05d.png", "-i", wav, "-filter_complex", VF, "-map", "[v]", "-map", "2:a", "-af", loudness(wav),
                            "-c:v", "libx264", "-preset", "slow", "-crf", a.crf, "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", f"{i / 24:.4f}", "-movflags", "+faststart", out], check=True)
            print(out, f"{i / 24:.2f}s {os.path.getsize(out) / 1e6:.1f} MB", flush=True)
if __name__ == "__main__": main()
