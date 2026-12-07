"""make_video.py - render the Astral Age pilot video + keyframes sheet."""
import argparse
import math
import os
import subprocess
import sys
import wave

import numpy as np
from PIL import Image

from shots import render_shot

W, H = 720, 1280
FPS = 24
DUR = 60
SHOT_FRAMES = 180
SEED = 20261207


def midi_to_hz(m):
    return 440.0 * (2.0 ** ((m - 69) / 12.0))


def synth_audio(path, dur=60):
    sample_rate = 44100
    total_samples = int(sample_rate * dur)
    chords = [
        ([45, 52, 55, 59, 62], 15.0),
        ([41, 48, 52, 55, 59], 15.0),
        ([48, 55, 59, 62, 65], 15.0),
        ([43, 50, 53, 55, 59], 15.0),
    ]
    np.random.seed(SEED)
    t = np.linspace(0, dur, total_samples, endpoint=False)
    stereo = np.zeros((total_samples, 2), dtype=np.float32)
    current_time = 0.0
    for i, (notes, length) in enumerate(chords):
        start_s = int(current_time * sample_rate)
        end_s = int((current_time + length) * sample_rate)
        seg_samples = end_s - start_s
        t_seg = np.linspace(0, length, seg_samples, endpoint=False)
        seg_audio = np.zeros((seg_samples, 2), dtype=np.float32)
        for note in notes:
            hz = midi_to_hz(note)
            wave_f = np.sin(2 * np.pi * hz * t_seg)
            wave_o = 0.5 * np.sin(2 * np.pi * (hz * 2) * t_seg)
            wave_h = 0.25 * np.sin(2 * np.pi * (hz * 1.5) * t_seg)
            partial = wave_f + wave_o + wave_h
            pan = np.sin(note) * 0.3
            seg_audio[:, 0] += partial * (1.0 - pan)
            seg_audio[:, 1] += partial * (1.0 + pan)
        env = np.ones(seg_samples, dtype=np.float32)
        att_samples = int(2.5 * sample_rate)
        rel_samples = int(2.5 * sample_rate)
        if att_samples > 0 and att_samples < seg_samples:
            env[:att_samples] = np.linspace(0, 1, att_samples)
        if rel_samples > 0 and rel_samples < seg_samples:
            env[-rel_samples:] = np.linspace(1, 0, rel_samples)
        seg_audio[:, 0] *= env * 0.15
        seg_audio[:, 1] *= env * 0.15
        cross_s = int(0.5 * sample_rate)
        if i > 0 and cross_s < seg_samples:
            fade_in = np.linspace(0, 1, cross_s)
            seg_audio[:cross_s, 0] *= fade_in
            seg_audio[:cross_s, 1] *= fade_in
        stereo[start_s:end_s] += seg_audio[:end_s - start_s]
        current_time += length
    tremolo = 0.8 + 0.2 * np.sin(2 * np.pi * 0.08 * t)
    stereo[:, 0] *= tremolo
    stereo[:, 1] *= tremolo
    arp_notes = [57, 60, 62, 64, 67, 69, 72, 74]
    np.random.seed(SEED + 1)
    step = 0.5
    for cur_t in np.arange(0, dur, step):
        note = np.random.choice(arp_notes)
        hz = midi_to_hz(note)
        start_s = int(cur_t * sample_rate)
        pluck_len = int(sample_rate * 1.5)
        if start_s + pluck_len > total_samples:
            pluck_len = total_samples - start_s
        if pluck_len <= 0:
            continue
        t_pluck = np.linspace(0, pluck_len / sample_rate, pluck_len, endpoint=False)
        pluck_env = np.exp(-4.0 * t_pluck)
        pluck_wave = np.sin(2 * np.pi * hz * t_pluck) * pluck_env * 0.08
        pan = np.random.uniform(-0.5, 0.5)
        stereo[start_s:start_s + pluck_len, 0] += pluck_wave * (1.0 - pan)
        stereo[start_s:start_s + pluck_len, 1] += pluck_wave * (1.0 + pan)
    noise = np.random.uniform(-1, 1, total_samples)
    kernel = np.ones(3) / 3.0
    wind = np.convolve(noise, kernel, mode="same") * 0.03
    stereo[:, 0] += wind
    stereo[:, 1] += wind
    peak = np.max(np.abs(stereo))
    if peak > 0:
        stereo = stereo / peak * 0.89
    int_audio = (stereo * 32767).astype(np.int16)
    with wave.open(path, "w") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(int_audio.tobytes())


def render_video(palette_key, out_mp4, lowres=False, max_frames=None):
    audio_path = "audio.wav"
    synth_audio(audio_path, DUR)
    width = 360 if lowres else W
    height = 640 if lowres else H
    total_frames = max_frames if max_frames else DUR * FPS
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-s", "%dx%d" % (width, height),
        "-r", str(FPS),
        "-i", "-",
        "-i", audio_path,
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "20",
        "-preset", "medium",
        "-c:a", "aac",
        "-b:a", "128k",
        "-shortest",
        "-movflags", "+faststart",
        out_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    for idx in range(total_frames):
        shot = idx // SHOT_FRAMES + 1
        if shot > 8:
            shot = 8
        t01 = (idx % SHOT_FRAMES) / float(SHOT_FRAMES - 1)
        img = render_shot(shot, t01, palette_key)
        if lowres:
            img = img.resize((width, height), Image.BILINEAR)
        proc.stdin.write(img.tobytes())
        if idx > 0 and idx % SHOT_FRAMES == 0:
            print("Shot %d finished" % (shot - 1), flush=True)
    print("Shot 8 finished", flush=True)
    try:
        proc.stdin.close()
    except (BrokenPipeError, ValueError):
        pass
    err = proc.stderr.read()
    proc.wait()
    if proc.returncode != 0:
        sys.stderr.write(err.decode("utf-8", "replace")[-2000:])
        raise SystemExit("ffmpeg failed")
    if os.path.exists(audio_path):
        os.remove(audio_path)


def make_keyframes(video_mp4, out_jpg):
    vid_dir = os.path.dirname(os.path.abspath(video_mp4)) or "."
    res = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                          "format=duration", "-of", "csv=p=0", video_mp4],
                         stdout=subprocess.PIPE, text=True)
    dur = float(res.stdout.strip())
    for i in range(8):
        t = (i + 0.5) * dur / 8.0
        still_path = os.path.join(vid_dir, "still-%d.png" % i)
        subprocess.run([
            "ffmpeg", "-y", "-ss", str(t), "-i", video_mp4, "-frames:v", "1",
            "-vf", "scale=248:441:force_original_aspect_ratio=decrease,"
                   "pad=248:441:(ow-iw)/2:(oh-ih)/2:black",
            still_path,
        ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    q_val = 3
    tile_cmd = (["ffmpeg", "-y", "-i",
                 os.path.join(vid_dir, "still-%d.png"),
                 "-vf", "tile=4x2:padding=4:color=black",
                 "-frames:v", "1", "-q:v", str(q_val), out_jpg])
    subprocess.run(tile_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    if os.path.exists(out_jpg) and os.path.getsize(out_jpg) > 1048576:
        tile_cmd[-2] = "8"
        subprocess.run(tile_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(8):
        sp = os.path.join(vid_dir, "still-%d.png" % i)
        if os.path.exists(sp):
            os.remove(sp)
    if os.path.exists(out_jpg):
        print("Sheet size: %d bytes" % os.path.getsize(out_jpg))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--palette", choices=["A", "B", "C"], default="A")
    parser.add_argument("--still", type=int, default=None)
    parser.add_argument("--out", default="video.mp4")
    parser.add_argument("--lowres", action="store_true")
    parser.add_argument("--frames", type=int, default=None)
    args = parser.parse_args()
    if args.still is not None:
        img = render_shot(args.still, 0.5, args.palette)
        img.save(args.out)
        print("still: %s" % args.out)
        return
    render_video(args.palette, args.out, lowres=args.lowres,
                 max_frames=args.frames)
    print("video: %s" % args.out)
    kf_path = os.path.join(os.path.dirname(os.path.abspath(args.out)) or ".",
                           "keyframes.jpg")
    make_keyframes(args.out, kf_path)
    print("keyframes: %s" % kf_path)


if __name__ == "__main__":
    main()
