import json
import os
import numpy as np

# NumPy 2.x uyumlulugu icin moviepy 0.2.x icindeki np.fromstring cagrisini yonlendir
_orijinal_fromstring = np.fromstring


def _frombuffer_uyumlu(s, dtype=float, count=-1, sep="", like=None):
    if sep == "" and isinstance(s, (bytes, bytearray, memoryview)):
        return np.frombuffer(s, dtype=dtype, count=count)
    return _orijinal_fromstring(s, dtype=dtype, count=count, sep=sep)


np.fromstring = _frombuffer_uyumlu

from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import (
    AudioFileClip,
    ImageClip,
    concatenate_videoclips,
)
import moviepy.video.io.ffmpeg_writer as ffmpeg_writer_mod

# MoviePy 0.2.x icinde ffmpeg_write_video'ya fps None gelirse 24 olarak zorla
_orijinal_write_video = ffmpeg_writer_mod.ffmpeg_write_video


def _fps_guvenli_write_video(
    clip,
    filename,
    fps=24,
    codec="libx264",
    bitrate=None,
    preset="medium",
    logfile=False,
    threads=None,
    ffmpeg_params=None,
    write_logfile=False,
    audiofile=None,
    verbose=True,
    progress_bar=True,
):
    if fps is None:
        fps = getattr(clip, "fps", None) or 24
    return _orijinal_write_video(
        clip,
        filename,
        fps=fps,
        codec=codec,
        bitrate=bitrate,
        preset=preset,
        logfile=logfile,
        threads=threads,
        ffmpeg_params=ffmpeg_params,
        write_logfile=write_logfile,
        audiofile=audiofile,
        verbose=verbose,
        progress_bar=progress_bar,
    )


ffmpeg_writer_mod.ffmpeg_write_video = _fps_guvenli_write_video


def plani_oku(yol: str) -> dict:
    if not os.path.exists(yol):
        raise FileNotFoundError(f"Plan dosyasi bulunamadi: {yol}")
    with open(yol, "r", encoding="utf-8") as f:
        return json.load(f)


def altyazi_ve_sahne_dizisi_uret(
    gorsel_yolu: str,
    altyazi: str,
    boyut: tuple[int, int] = (1280, 720),
) -> np.ndarray:
    genislik, yukseklik = boyut

    if os.path.exists(gorsel_yolu):
        img = Image.open(gorsel_yolu).convert("RGB").resize((genislik, yukseklik))
    else:
        img = Image.new("RGB", (genislik, yukseklik), (22, 27, 42))

    overlay = Image.new("RGBA", (genislik, yukseklik), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    bant_yuksekligi = 100
    bant_ust = yukseklik - bant_yuksekligi - 30
    bant_alt = yukseklik - 30
    draw.rectangle(
        [(60, bant_ust), (genislik - 60, bant_alt)],
        fill=(0, 0, 0, 165),
    )

    try:
        font = ImageFont.truetype("arial.ttf", 34)
    except OSError:
        font = ImageFont.load_default()

    bbox = draw.textbbox((0, 0), altyazi, font=font)
    metin_genisligi = bbox[2] - bbox[0]
    metin_yuksekligi = bbox[3] - bbox[1]
    metin_x = (genislik - metin_genisligi) // 2
    metin_y = bant_ust + (bant_yuksekligi - metin_yuksekligi) // 2

    draw.text((metin_x, metin_y), altyazi, fill=(255, 255, 255, 255), font=font)

    img_rgba = img.convert("RGBA")
    birlesik = Image.alpha_composite(img_rgba, overlay).convert("RGB")
    return np.array(birlesik)


def klip_olustur(plan_yolu: str = "data/sarki_plani.json") -> None:
    plan = plani_oku(plan_yolu)
    gecis_suresi = float(plan.get("gecis_suresi", 1.0))
    klipler = []

    for index, sahne in enumerate(plan["sahneler"]):
        sure = float(sahne["bitis"]) - float(sahne["baslangic"])
        if sure <= 0:
            raise ValueError(f"Sahne {sahne['id']} suresi gecersiz.")

        kare_dizisi = altyazi_ve_sahne_dizisi_uret(
            gorsel_yolu=sahne["gorsel"],
            altyazi=sahne["altyazi"],
            boyut=(1280, 720),
        )

        klip = ImageClip(kare_dizisi).set_duration(sure).set_fps(24)
        if index > 0 and gecis_suresi > 0:
            klip = klip.crossfadein(gecis_suresi)

        klipler.append(klip)

    padding = -gecis_suresi if len(klipler) > 1 else 0.0
    final_video = concatenate_videoclips(klipler, method="compose", padding=padding)
    final_video.fps = 24

    ses_yolu = plan["ses_dosyasi"]
    if os.path.exists(ses_yolu):
        ses = AudioFileClip(ses_yolu).subclip(0, final_video.duration)
        ses.fps = 44100
        final_video = final_video.set_audio(ses)
        final_video.fps = 24

    cikti_yolu = plan["cikti_dosyasi"]
    os.makedirs(os.path.dirname(cikti_yolu), exist_ok=True)
    final_video.write_videofile(cikti_yolu, fps=24, codec="libx264", audio_codec="aac")


if __name__ == "__main__":
    klip_olustur()