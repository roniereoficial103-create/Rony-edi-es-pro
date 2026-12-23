"""Speech recognition and conservative edit planning."""
from .media import inspect
from .cuts import plan, remap

def analyze(source, model_name="small", device="cpu", compute_type="int8"):
    from faster_whisper import WhisperModel
    duration = inspect(source)["duration"]
    model = WhisperModel(model_name, device=device, compute_type=compute_type)
    segments, info = model.transcribe(str(source), language="pt",
        word_timestamps=True, vad_filter=True, beam_size=5)
    words = []
    for segment in segments:
        for word in segment.words or []:
            start=max(0.0,float(word.start))
            end=min(duration,float(word.end))
            if end>start:
                words.append({"text":word.word,"start":start,"end":end,
                              "probability":float(word.probability)})
    cuts=plan(words,duration)
    return {"language":info.language,"duration":duration,"words":words,
            "cuts":cuts,"edited_words":remap(words,cuts),
            "review_required":True}
