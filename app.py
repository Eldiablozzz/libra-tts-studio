import os
import sys


def _initial_model_dir() -> str:
    """Resolve default model directory from env var, model_dir.txt, or local ./models folder."""
    env_val = os.environ.get("LIBRA_MODEL_DIR", "").strip()
    if env_val:
        return os.path.abspath(env_val)
    cfg_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model_dir.txt")
    if os.path.exists(cfg_file):
        try:
            with open(cfg_file, "r", encoding="utf-8") as f:
                saved = f.read().strip()
                if saved:
                    return os.path.abspath(saved)
        except OSError:
            pass
    return os.path.abspath("models")


DEFAULT_MODEL_DIR = _initial_model_dir()


def apply_model_cache_env(model_dir: str) -> str:
    resolved = os.path.abspath(os.path.expanduser((model_dir or "").strip() or DEFAULT_MODEL_DIR))
    os.makedirs(resolved, exist_ok=True)
    os.environ["HF_HOME"] = resolved
    os.environ["HF_HUB_CACHE"] = os.path.join(resolved, "hub")
    os.environ["HUGGINGFACE_HUB_CACHE"] = os.path.join(resolved, "hub")
    os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
    return resolved


apply_model_cache_env(DEFAULT_MODEL_DIR)

import inspect
import re
import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from typing import Any, List, Optional, Tuple

import gradio as gr
import numpy as np
from scipy.io import wavfile

from libra_tts import LibraTTS

try:
    from libra_tts import Sampling
except ImportError:
    try:
        from libra_tts.sampling import Sampling
    except ImportError:
        Sampling = None


VOICES = ["nina", "sofia", "aliya", "maya", "omar", "jon", "bob", "sam"]
STYLES = [
    "normal",
    "warm",
    "cheerful",
    "excited",
    "sad",
    "frightened",
    "calm",
    "serious",
    "wry",
    "tender",
    "whispering",
    "dramatic",
    "documentary",
]
PACES = ["normal", "slow", "fast"]
LANGS = [
    "auto", "en", "hi", "pa", "bn", "ur", "ja", "zh", "ko",
    "de", "fr", "es", "it", "pt", "ru", "ar", "id",
]

VALID_STYLES = set(STYLES)
VALID_VOICES = set(VOICES)
VALID_PACES = set(PACES)
VALID_LANGS = set(LANGS)

SAMPLE_SCRIPT = """[voice=nina style=warm]
High up in the branches of Whispering Oak lived a curious little squirrel named Pip. Every autumn morning, Pip loved collecting the brightest fallen leaves for his cozy nest.

[pause=0.45]
[voice=nina style=normal]
One misty Tuesday, while digging beneath a mossy root, Pip's paws struck something cold, round, and humming softly. He brushed away the dirt and gasped.

[pause=0.3]
[voice=sofia style=excited]
"A pocket watch! And look—the hands are spinning backward!"

[pause=0.4]
[voice=nina style=normal]
Before Pip could take another breath, a thick cloud of silver mist curled out of the watch, and the autumn wind suddenly froze in mid-air. Not a single leaf moved. Pip scurried down the trunk to find Barnaby the Badger, who was sweeping his porch.

[pause=0.35]
[voice=bob style=serious pace=slow]
"Hold right there, young Pip! Why has the wind stopped blowing? And what is that ticking racket in your paws?"

[pause=0.4]
[voice=nina style=frightened]
Pip trembled slightly and held out the silver watch.

[pause=0.25]
[voice=sofia style=frightened]
"I didn't mean to break the morning, Barnaby! I just pressed the little button on top!"

[pause=0.45]
[voice=nina style=calm]
Barnaby adjusted his spectacles and examined the glowing dial. Just then, Luna the Barn Owl glided silently down onto the fence post.

[pause=0.3]
[voice=maya style=warm pace=slow]
"Do not worry, little ones. That is the Old Forest Timekeeper. It has not broken the day—it has simply paused it so we can notice the quiet magic we usually rush past."

[pause=0.4]
[voice=nina style=normal]
Pip looked around. Because the wind was still, he could hear a tiny brook bubbling beneath the stones and see morning dewdrops sparkling like diamonds on every spiderweb.

[pause=0.3]
[voice=sofia style=cheerful]
"Everything looks like a painting! How do we start the wind again, Luna?"

[pause=0.35]
[voice=maya style=tender]
"Simply close the golden lid and say thank you to the morning."

[pause=0.45]
[voice=nina style=dramatic]
Pip gently snapped the lid shut. At once, a warm breeze swept through the valley, golden leaves danced down from the canopy, and the forest burst back into cheerful song.

[pause=0.35]
[voice=bob style=cheerful]
"Well, I'll be! A wonderful piece of clockwork after all. Come inside, both of you—I have fresh acorn scones cooling on the sill."

[pause=0.5]
[voice=nina style=tender pace=slow]
And from that day on, whenever the forest felt too busy, Pip knew that a little quiet wonder was always waiting right beneath his paws."""


@dataclass
class Segment:
    kind: str  # "speech" or "pause"
    text: str = ""
    voice: str = "nina"
    style: str = "normal"
    pace: str = "normal"
    lang: str = "auto"
    pause_sec: float = 0.0
    note: str = ""


_TTS_INSTANCE: Optional[LibraTTS] = None
_SYNTH_PARAMS: set = set()
_LOADED_MODEL_DIR: Optional[str] = None


def get_tts(model_dir: str) -> Tuple[LibraTTS, set, str]:
    global _TTS_INSTANCE, _SYNTH_PARAMS, _LOADED_MODEL_DIR

    resolved_dir = apply_model_cache_env(model_dir)

    # Patch huggingface_hub constants in case huggingface_hub was already imported
    try:
        import huggingface_hub.constants as hf_const
        hf_const.HF_HOME = resolved_dir
        hf_const.HF_HUB_CACHE = os.path.join(resolved_dir, "hub")
    except Exception:
        pass

    if _TTS_INSTANCE is None or _LOADED_MODEL_DIR != resolved_dir:
        _TTS_INSTANCE = None
        init_params = set(inspect.signature(LibraTTS.__init__).parameters.keys())
        init_kwargs = {}
        if "cache_dir" in init_params:
            init_kwargs["cache_dir"] = os.path.join(resolved_dir, "hub")
        elif "model_dir" in init_params:
            init_kwargs["model_dir"] = resolved_dir

        _TTS_INSTANCE = LibraTTS(**init_kwargs)
        _SYNTH_PARAMS = set(inspect.signature(_TTS_INSTANCE.synthesize).parameters.keys())
        _LOADED_MODEL_DIR = resolved_dir

    return _TTS_INSTANCE, _SYNTH_PARAMS, resolved_dir


def preload_model_ui(model_dir: str) -> str:
    try:
        _, _, resolved = get_tts(model_dir)
        return f"Model ready in: `{resolved}`"
    except Exception as exc:
        raise gr.Error(f"Failed to load model in '{model_dir}': {exc}")


def sanitize_filename(raw_name: str) -> str:
    name = (raw_name or "").strip()
    if name.lower().endswith(".wav"):
        name = name[:-4]
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    name = re.sub(r"\s+", "_", name)
    name = re.sub(r"_+", "_", name).strip("._")
    return name or "libra_tts_output"


def build_output_path(save_dir: str, project_name: str, overwrite_existing: bool) -> str:
    target_dir = os.path.expanduser((save_dir or "").strip() or "outputs")
    os.makedirs(target_dir, exist_ok=True)

    stem = sanitize_filename(project_name)
    if overwrite_existing:
        filename = f"{stem}.wav"
    else:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{stem}_{stamp}.wav"

    return os.path.abspath(os.path.join(target_dir, filename))


def parse_tag_content(
    tag_inner: str,
    state: dict,
    default_voice: str,
    default_lang: str,
) -> Tuple[bool, Optional[Segment]]:
    tokens = tag_inner.strip().split()
    if not tokens:
        return False, None

    parsed_updates = {}
    pause_val = None

    for tok in tokens:
        low = tok.lower()
        if "=" in low:
            k, v = low.split("=", 1)
            k, v = k.strip(), v.strip()
            if k == "voice" and v in VALID_VOICES:
                parsed_updates["voice"] = v
            elif k == "style" and v in VALID_STYLES:
                parsed_updates["style"] = v
            elif k == "pace" and v in VALID_PACES:
                parsed_updates["pace"] = v
            elif k == "lang" and v in VALID_LANGS:
                parsed_updates["lang"] = v
            elif k == "pause":
                try:
                    pause_val = max(0.0, float(v))
                except ValueError:
                    return False, None
            else:
                return False, None
        else:
            if low == "normal":
                parsed_updates["style"] = "normal"
                parsed_updates["pace"] = "normal"
            elif low in VALID_STYLES:
                parsed_updates["style"] = low
            elif low in VALID_VOICES:
                parsed_updates["voice"] = low
            elif low in VALID_PACES:
                parsed_updates["pace"] = low
            elif low == "reset":
                parsed_updates["voice"] = default_voice
                parsed_updates["style"] = "normal"
                parsed_updates["pace"] = "normal"
                parsed_updates["lang"] = default_lang
            else:
                return False, None

    for k, v in parsed_updates.items():
        state[k] = v

    if pause_val is not None:
        return True, Segment(kind="pause", pause_sec=pause_val)

    return True, None


def parse_script(
    script: str,
    default_voice: str,
    default_style: str,
    default_pace: str,
    default_lang: str,
) -> List[Segment]:
    state = {
        "voice": default_voice,
        "style": default_style,
        "pace": default_pace,
        "lang": default_lang,
    }

    parts = re.split(r"(\[[^\]]+\])", script or "")
    segments: List[Segment] = []

    for part in parts:
        if not part:
            continue

        if part.startswith("[") and part.endswith("]"):
            inner = part[1:-1]
            recognized, pause_seg = parse_tag_content(
                inner, state, default_voice, default_lang
            )
            if recognized:
                if pause_seg is not None:
                    segments.append(pause_seg)
                continue

        text = re.sub(r"\s+", " ", part).strip()
        if not text:
            continue

        effective_style = state["style"]
        effective_pace = state["pace"]
        note = ""

        # Libra-TTS raises ValueError if pace is passed while style is None
        if effective_pace != "normal" and effective_style == "normal":
            effective_style = "calm"
            note = "pace requires a style -> auto-set style='calm'"

        segments.append(
            Segment(
                kind="speech",
                text=text,
                voice=state["voice"],
                style=effective_style,
                pace=effective_pace,
                lang=state["lang"],
                note=note,
            )
        )

    return segments


def preview_script(script, voice, style, pace, lang):
    segments = parse_script(script, voice, style, pace, lang)
    rows = []
    idx = 1
    for seg in segments:
        if seg.kind == "pause":
            rows.append([idx, "PAUSE", "-", "-", "-", f"{seg.pause_sec:.2f}s silence"])
        else:
            style_display = seg.style + (f" ({seg.note})" if seg.note else "")
            rows.append([idx, seg.voice, style_display, seg.pace, seg.lang, seg.text])
        idx += 1
    return rows


def extract_audio_array(tts: LibraTTS, result: Any, default_sr: int = 24000) -> Tuple[np.ndarray, int]:
    if isinstance(result, tuple) and len(result) == 2:
        arr, sr = result
        return np.asarray(arr, dtype=np.float32).squeeze(), int(sr)

    if isinstance(result, np.ndarray):
        return result.astype(np.float32).squeeze(), default_sr

    if hasattr(result, "audio"):
        sr = int(getattr(result, "sample_rate", default_sr))
        return np.asarray(result.audio, dtype=np.float32).squeeze(), sr

    if hasattr(result, "detach") and hasattr(result, "cpu"):
        return result.detach().cpu().float().numpy().squeeze(), default_sr

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        tts.save(tmp_path, result)
        sr, data = wavfile.read(tmp_path)
        if np.issubdtype(data.dtype, np.integer):
            max_val = np.iinfo(data.dtype).max
            audio = data.astype(np.float32) / float(max_val)
        else:
            audio = data.astype(np.float32)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        return audio, int(sr)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def trim_and_fade(
    audio: np.ndarray,
    sr: int,
    trim_silence: bool = True,
    threshold_db: float = -42.0,
    keep_pad_ms: float = 35.0,
    fade_ms: float = 10.0,
) -> np.ndarray:
    if audio.size == 0:
        return audio

    if trim_silence:
        thresh = 10.0 ** (threshold_db / 20.0)
        above = np.where(np.abs(audio) > thresh)[0]
        if above.size > 0:
            pad = int(sr * (keep_pad_ms / 1000.0))
            start = max(0, int(above[0]) - pad)
            end = min(audio.size, int(above[-1]) + pad)
            audio = audio[start:end].copy()

    fade_len = min(int(sr * (fade_ms / 1000.0)), audio.size // 4)
    if fade_len > 1:
        ramp = np.linspace(0.0, 1.0, fade_len, dtype=np.float32)
        audio[:fade_len] *= ramp
        audio[-fade_len:] *= ramp[::-1]

    return audio


def synthesize_script(
    script: str,
    default_voice: str,
    default_style: str,
    default_pace: str,
    default_lang: str,
    segment_gap: float,
    internal_gap: float,
    seed: int,
    lock_seed: bool,
    temperature: float,
    trim_silence: bool,
    model_dir: str,
    save_dir: str,
    project_name: str,
    overwrite_existing: bool,
    progress=gr.Progress(),
):
    segments = parse_script(script, default_voice, default_style, default_pace, default_lang)
    if not segments:
        raise gr.Error("Enter some text to synthesize.")

    try:
        out_path = build_output_path(save_dir, project_name, overwrite_existing)
    except OSError as exc:
        raise gr.Error(f"Could not create save directory '{save_dir}': {exc}")

    try:
        tts, synth_params, resolved_model_dir = get_tts(model_dir)
    except Exception as exc:
        raise gr.Error(f"Failed to load Libra-TTS from '{model_dir}': {exc}")

    chunks: List[np.ndarray] = []
    sample_rate = 24000
    t0 = time.perf_counter()

    speech_segs = [s for s in segments if s.kind == "speech"]
    total_speech = max(1, len(speech_segs))
    speech_done = 0

    for idx, seg in enumerate(segments):
        if seg.kind == "pause":
            n_samples = int(sample_rate * seg.pause_sec)
            if n_samples > 0:
                chunks.append(np.zeros(n_samples, dtype=np.float32))
            continue

        progress(
            speech_done / total_speech,
            desc=f"Synthesizing line {speech_done + 1}/{total_speech} ({seg.voice} | {seg.style})",
        )

        kwargs = {"voice": seg.voice}
        if seg.lang and seg.lang != "auto" and "lang" in synth_params:
            kwargs["lang"] = seg.lang
        if seg.style != "normal" and "style" in synth_params:
            kwargs["style"] = seg.style
        if seg.pace != "normal" and "pace" in synth_params:
            kwargs["pace"] = seg.pace
        if "gap" in synth_params:
            kwargs["gap"] = float(internal_gap)
        if "seed" in synth_params and seed >= 0:
            kwargs["seed"] = int(seed if lock_seed else seed + speech_done)
        if "sampling" in synth_params and Sampling is not None:
            try:
                kwargs["sampling"] = Sampling(temperature=float(temperature))
            except Exception:
                pass

        raw_out = tts.synthesize(seg.text, **kwargs)
        audio, sample_rate = extract_audio_array(tts, raw_out, default_sr=sample_rate)
        audio = trim_and_fade(audio, sample_rate, trim_silence=trim_silence)
        chunks.append(audio)

        next_is_pause = (idx + 1 < len(segments)) and (segments[idx + 1].kind == "pause")
        if idx + 1 < len(segments) and not next_is_pause and segment_gap > 0:
            chunks.append(np.zeros(int(sample_rate * segment_gap), dtype=np.float32))

        speech_done += 1

    full_audio = np.concatenate(chunks) if chunks else np.zeros(1, dtype=np.float32)
    peak = float(np.max(np.abs(full_audio))) if full_audio.size else 1.0
    if peak > 0.99:
        full_audio = full_audio * (0.99 / peak)

    pcm16 = np.clip(full_audio * 32767.0, -32768, 32767).astype(np.int16)
    wavfile.write(out_path, sample_rate, pcm16)

    elapsed = time.perf_counter() - t0
    duration = full_audio.size / float(sample_rate)
    rtf = duration / max(elapsed, 1e-6)
    status = (
        f"Generated **{duration:.2f}s** of 24 kHz audio across **{total_speech}** segment(s) "
        f"in **{elapsed:.2f}s** ({rtf:.1f}x real-time).\n\n"
        f"**Saved WAV:** `{out_path}`\n\n"
        f"**Model Cache:** `{resolved_model_dir}`"
    )

    table = preview_script(script, default_voice, default_style, default_pace, default_lang)
    return out_path, status, table


def append_tag(script: str, tag: str) -> str:
    script = script or ""
    spacer = "\n\n" if script and not script.endswith("\n") else ""
    return f"{script}{spacer}{tag}\n"


with gr.Blocks(title="Libra-TTS Multi-Emotion Studio") as demo:
    gr.Markdown(
        "# Libra-TTS Multi-Emotion Studio\n"
        "Switch emotions, pace, language, or speakers mid-script using inline tags like "
        "`[excited]`, `[whispering pace=slow]`, `[voice=bob style=serious]`, `[pause=0.5]`, and `[normal]`."
    )

    with gr.Row():
        with gr.Column(scale=3):
            script_box = gr.Textbox(
                label="Dialogue / Narration Script",
                value=SAMPLE_SCRIPT,
                lines=16,
                placeholder="Write your script with [style] tags...",
            )

            gr.Markdown("**Quick-Insert Style & Beat Tags** (appends to script):")
            with gr.Row():
                for tag_btn in [
                    "[normal]", "[warm]", "[cheerful]", "[excited]", "[sad]",
                    "[frightened]", "[calm]", "[serious]",
                ]:
                    b = gr.Button(tag_btn, size="sm")
                    b.click(fn=append_tag, inputs=[script_box, gr.State(tag_btn)], outputs=script_box)
            with gr.Row():
                for tag_btn in [
                    "[wry]", "[tender]", "[whispering]", "[dramatic]",
                    "[documentary]", "[voice=nina style=normal]", "[whispering pace=slow]", "[pause=0.5]",
                ]:
                    b = gr.Button(tag_btn, size="sm")
                    b.click(fn=append_tag, inputs=[script_box, gr.State(tag_btn)], outputs=script_box)

        with gr.Column(scale=2):
            gr.Markdown("### Storage Paths (Custom Drive / Folder)")
            with gr.Row():
                model_dir_tb = gr.Textbox(
                    label="Model Cache Directory",
                    value=DEFAULT_MODEL_DIR,
                    placeholder="e.g. C:\\LibraTTS_Models or D:\\AI_Models\\Libra-TTS",
                    scale=3,
                )
                load_model_btn = gr.Button("Load / Verify Model", size="sm", scale=1)
            with gr.Row():
                save_dir_tb = gr.Textbox(
                    label="Audio Save Directory",
                    value="outputs",
                    placeholder="e.g. outputs or D:\\Audio\\Stories",
                )
                project_name_tb = gr.Textbox(
                    label="Project / File Name",
                    value="pip_pocket_watch",
                    placeholder="e.g. episode_01",
                )
            overwrite_cb = gr.Checkbox(
                value=False,
                label="Overwrite existing WAV file (uncheck to append timestamp)",
            )

            gr.Markdown("### Default Settings (used before any tag)")
            with gr.Row():
                voice_dd = gr.Dropdown(VOICES, value="nina", label="Default Voice")
                lang_dd = gr.Dropdown(LANGS, value="auto", label="Default Language")
            with gr.Row():
                style_dd = gr.Dropdown(STYLES, value="normal", label="Default Style")
                pace_dd = gr.Dropdown(PACES, value="normal", label="Default Pace")

            gr.Markdown("### Stitching & Sampling")
            with gr.Row():
                seg_gap = gr.Slider(0.0, 1.5, value=0.18, step=0.02, label="Gap Between Tagged Blocks (s)")
                int_gap = gr.Slider(0.0, 1.0, value=0.25, step=0.05, label="Intra-Block Sentence Gap (s)")
            with gr.Row():
                seed_num = gr.Number(value=42, precision=0, label="Seed (-1 = random)")
                lock_seed_cb = gr.Checkbox(value=True, label="Lock Seed Across Blocks")
            with gr.Row():
                temp_sl = gr.Slider(0.1, 1.5, value=0.7, step=0.05, label="Temperature")
                trim_cb = gr.Checkbox(value=True, label="Trim Trailing Clip Silence")

            with gr.Row():
                preview_btn = gr.Button("Preview Parsed Segments", variant="secondary")
                gen_btn = gr.Button("Generate Full Audio", variant="primary")

    audio_out = gr.Audio(label="Stitched Output (24 kHz WAV)", type="filepath")
    status_md = gr.Markdown("")

    parsed_table = gr.Dataframe(
        headers=["#", "Voice", "Style", "Pace", "Lang", "Text / Action"],
        datatype=["number", "str", "str", "str", "str", "str"],
        label="Parsed Execution Plan",
        interactive=False,
    )

    load_model_btn.click(
        fn=preload_model_ui,
        inputs=[model_dir_tb],
        outputs=status_md,
    )
    preview_btn.click(
        fn=preview_script,
        inputs=[script_box, voice_dd, style_dd, pace_dd, lang_dd],
        outputs=parsed_table,
    )
    gen_btn.click(
        fn=synthesize_script,
        inputs=[
            script_box, voice_dd, style_dd, pace_dd, lang_dd,
            seg_gap, int_gap, seed_num, lock_seed_cb, temp_sl, trim_cb,
            model_dir_tb, save_dir_tb, project_name_tb, overwrite_cb,
        ],
        outputs=[audio_out, status_md, parsed_table],
    )
    demo.load(
        fn=preview_script,
        inputs=[script_box, voice_dd, style_dd, pace_dd, lang_dd],
        outputs=parsed_table,
    )

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860, inbrowser=True)