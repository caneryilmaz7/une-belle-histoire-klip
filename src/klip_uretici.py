import json
import os
import subprocess
import imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


def plani_oku(yol: str) -> dict:
    if not os.path.exists(yol):
        raise FileNotFoundError(f"Plan dosyasi bulunamadi: {yol}")
    with open(yol, "r", encoding="utf-8") as f:
        return json.load(f)


def sahne_karesi_uret(
    gorsel_yolu: str,
    altyazi: str,
    boyut: tuple[int, int] = (1280, 720),
) -> Image.Image:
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

    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def klip_olustur(plan_yolu: str = "data/sarki_plani.json", fps: int = 24) -> None:
    plan = plani_oku(plan_yolu)
    gecis_suresi = float(plan.get("gecis_suresi", 1.0))
    sahneler = plan["sahneler"]

    sahne_verileri = []
    for sahne in sahneler:
        sure = float(sahne["bitis"]) - float(sahne["baslangic"])
        if sure <= 0:
            raise ValueError(f"Sahne {sahne['id']} suresi gecersiz.")
        kare = sahne_karesi_uret(sahne["gorsel"], sahne["altyazi"], (1280, 720))
        sahne_verileri.append((sure, kare))

    cikti_yolu = plan["cikti_dosyasi"]
    os.makedirs(os.path.dirname(cikti_yolu), exist_ok=True)
    sessiz_video = cikti_yolu.replace(".mp4", "_sessiz.mp4")

    writer = imageio.get_writer(sessiz_video, fps=fps, codec="libx264")
    try:
        for idx, (sure, kare) in enumerate(sahne_verileri):
            kare_sayisi = max(1, int(round(sure * fps)))
            onceki_kare = sahne_verileri[idx - 1][1] if idx > 0 else None
            gecis_kare_sayisi = (
                int(round(gecis_suresi * fps))
                if (onceki_kare is not None and gecis_suresi > 0)
                else 0
            )

            for f_idx in range(kare_sayisi):
                if f_idx < gecis_kare_sayisi and onceki_kare is not None:
                    alpha = (f_idx + 1) / float(gecis_kare_sayisi + 1)
                    kare_karisimi = Image.blend(onceki_kare, kare, alpha)
                    writer.append_data(np.array(kare_karisimi))
                else:
                    writer.append_data(np.array(kare))
    finally:
        writer.close()

    toplam_sure = sum(sure for sure, _ in sahne_verileri)
    ses_yolu = plan["ses_dosyasi"]

    if os.path.exists(ses_yolu):
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        komut = [
            ffmpeg_exe,
            "-y",
            "-i",
            sessiz_video,
            "-i",
            ses_yolu,
            "-t",
            str(toplam_sure),
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            cikti_yolu,
        ]
        subprocess.run(komut, check=True)
        if os.path.exists(sessiz_video):
            os.remove(sessiz_video)
    else:
        if os.path.exists(cikti_yolu):
            os.remove(cikti_yolu)
        os.rename(sessiz_video, cikti_yolu)


if __name__ == "__main__":
    klip_olustur()